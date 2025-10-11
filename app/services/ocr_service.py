import io
import base64
import logging
import re
import cv2
import numpy as np
import pytesseract
from PIL import Image, ImageEnhance, ImageFilter
from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime
from decimal import Decimal
from fuzzywuzzy import fuzz, process
import json

from app.models.schemas import (
    OCRLanguage, OCRProcessingMode, OCRProcessResponse, 
    PattaRecordCreate, LandType, LandClassification, TenureType
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class OCRService:
    """
    Service for processing patta documents using Tesseract OCR with multi-language support.
    Includes image preprocessing, text extraction, and structured data parsing.
    """
    
    def __init__(self):
        self.supported_languages = {
            OCRLanguage.ENGLISH: "eng",
            OCRLanguage.HINDI: "hin",
            OCRLanguage.TELUGU: "tel",
            OCRLanguage.TAMIL: "tam",
            OCRLanguage.KANNADA: "kan",
            OCRLanguage.MALAYALAM: "mal",
            OCRLanguage.GUJARATI: "guj",
            OCRLanguage.MARATHI: "mar",
            OCRLanguage.BENGALI: "ben",
            OCRLanguage.PUNJABI: "pan",
            OCRLanguage.ORIYA: "ori",
            OCRLanguage.ASSAMESE: "asm"
        }
        
        # Field patterns for different Indian languages
        self.field_patterns = {
            "document_number": [
                r"(?:document|doc|patta)\s*(?:no|number|num)\.?\s*:?\s*([A-Z0-9\-\/]+)",
                r"(?:पट्टा|दस्तावेज)\s*(?:संख्या|नं)\.?\s*:?\s*([A-Z0-9\-\/]+)",
                r"(?:పట్టా|డాక్యుమెంట్)\s*(?:సంఖ్య|నంబర్)\.?\s*:?\s*([A-Z0-9\-\/]+)"
            ],
            "survey_number": [
                r"(?:survey|sv|s\.v)\s*(?:no|number|num)\.?\s*:?\s*([0-9\/\-A-Z]+)",
                r"(?:सर्वे|सव्र्वे)\s*(?:संख्या|नं)\.?\s*:?\s*([0-9\/\-A-Z]+)",
                r"(?:సర్వే|సర్వే)\s*(?:సంఖ్య|నంబర్)\.?\s*:?\s*([0-9\/\-A-Z]+)"
            ],
            "village_name": [
                r"(?:village|vil|gram)\.?\s*:?\s*([A-Za-z\s]+)(?:\n|\.)",
                r"(?:गांव|ग्राम)\.?\s*:?\s*([A-Za-z\s]+)(?:\n|\.)",
                r"(?:గ్రామం|విలేజ్)\.?\s*:?\s*([A-Za-z\s]+)(?:\n|\.)"
            ],
            "owner_name": [
                r"(?:owner|holder|name)\.?\s*:?\s*([A-Za-z\s\.]+)(?:\n|\.)",
                r"(?:मालिक|धारक|नाम)\.?\s*:?\s*([A-Za-z\s\.]+)(?:\n|\.)",
                r"(?:యజమాని|పేరు|హోల్డర్)\.?\s*:?\s*([A-Za-z\s\.]+)(?:\n|\.)"
            ],
            "total_area": [
                r"(?:total|area|extent)\.?\s*:?\s*([0-9\.,]+)\s*(?:acres?|hectares?|ha)",
                r"(?:कुल|क्षेत्र|एकड़)\.?\s*:?\s*([0-9\.,]+)\s*(?:एकड़|हेक्टेयर)",
                r"(?:మొత్తం|వైశాల్యం|ఏకరాలు)\.?\s*:?\s*([0-9\.,]+)\s*(?:ఏకరాలు|హెక్టార్లు)"
            ]
        }
        
        # Known field mappings for fuzzy matching
        self.known_fields = {
            "districts": ["Hyderabad", "Bangalore", "Chennai", "Mumbai", "Delhi", "Pune", "Kolkata"],
            "talukas": ["Medak", "Ranga Reddy", "Sangareddy", "Vikarabad", "Yadadri"],
            "land_types": ["Agricultural", "Non-Agricultural", "Forest", "Residential", "Commercial"],
            "tenure_types": ["Ownership", "Lease", "Rights", "Occupancy", "Joint"]
        }
    
    def preprocess_image(self, image: Image.Image, enhance: bool = True) -> Tuple[Image.Image, List[str]]:
        """
        Preprocess image for better OCR accuracy.
        """
        applied_operations = []
        
        try:
            # Convert to RGB if needed
            if image.mode != 'RGB':
                image = image.convert('RGB')
                applied_operations.append("converted_to_rgb")
            
            # Convert PIL image to OpenCV format
            cv_image = cv2.cvtColor(np.array(image), cv2.COLOR_RGB2BGR)
            
            if enhance:
                # Noise reduction
                cv_image = cv2.medianBlur(cv_image, 3)
                applied_operations.append("noise_reduction")
                
                # Convert to grayscale
                gray = cv2.cvtColor(cv_image, cv2.COLOR_BGR2GRAY)
                applied_operations.append("grayscale_conversion")
                
                # Apply adaptive thresholding
                binary = cv2.adaptiveThreshold(
                    gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 11, 2
                )
                applied_operations.append("adaptive_thresholding")
                
                # Morphological operations to clean up
                kernel = np.ones((1, 1), np.uint8)
                processed = cv2.morphologyEx(binary, cv2.MORPH_CLOSE, kernel)
                applied_operations.append("morphological_operations")
                
                # Convert back to PIL
                result_image = Image.fromarray(processed)
            else:
                result_image = image
            
            # Enhance contrast and sharpness
            if enhance:
                enhancer = ImageEnhance.Contrast(result_image)
                result_image = enhancer.enhance(1.2)
                applied_operations.append("contrast_enhancement")
                
                enhancer = ImageEnhance.Sharpness(result_image)
                result_image = enhancer.enhance(1.1)
                applied_operations.append("sharpness_enhancement")
            
            return result_image, applied_operations
            
        except Exception as e:
            logger.error(f"Error in image preprocessing: {str(e)}")
            return image, ["preprocessing_failed"]
    
    def extract_text_with_confidence(self, image: Image.Image, language: str, mode: OCRProcessingMode) -> Tuple[str, float, Dict[str, Any]]:
        """
        Extract text using Tesseract with confidence scores.
        """
        try:
            # Configure Tesseract based on processing mode
            config = self._get_tesseract_config(mode)
            
            # Extract text with detailed information
            data = pytesseract.image_to_data(
                image, 
                lang=language, 
                config=config,
                output_type=pytesseract.Output.DICT
            )
            
            # Extract plain text
            text = pytesseract.image_to_string(
                image, 
                lang=language, 
                config=config
            )
            
            # Calculate overall confidence
            confidences = [int(conf) for conf in data['conf'] if int(conf) > 0]
            overall_confidence = sum(confidences) / len(confidences) if confidences else 0
            
            # Create bounding boxes data
            bounding_boxes = self._create_bounding_boxes(data)
            
            return text, overall_confidence, bounding_boxes
            
        except Exception as e:
            logger.error(f"Error in text extraction: {str(e)}")
            return "", 0.0, {}
    
    def _get_tesseract_config(self, mode: OCRProcessingMode) -> str:
        """
        Get Tesseract configuration based on processing mode.
        """
        if mode == OCRProcessingMode.DOCUMENT:
            return '--psm 6 -c tessedit_char_whitelist=0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz।.:/-()[]{}'
        elif mode == OCRProcessingMode.HANDWRITTEN:
            return '--psm 8 --oem 3'
        else:  # MIXED
            return '--psm 4 --oem 3'
    
    def _create_bounding_boxes(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Create bounding box information from Tesseract data.
        """
        boxes = []
        n_boxes = len(data['level'])
        
        for i in range(n_boxes):
            if int(data['conf'][i]) > 30:  # Only include confident detections
                box = {
                    'text': data['text'][i],
                    'confidence': int(data['conf'][i]),
                    'left': int(data['left'][i]),
                    'top': int(data['top'][i]),
                    'width': int(data['width'][i]),
                    'height': int(data['height'][i]),
                    'level': int(data['level'][i])
                }
                boxes.append(box)
        
        return {'boxes': boxes, 'total_boxes': len(boxes)}
    
    def parse_structured_data(self, text: str, language: OCRLanguage) -> Dict[str, Any]:
        """
        Parse structured data from extracted text using pattern matching and NLP.
        """
        structured_data = {}
        confidence_scores = {}
        
        # Clean and normalize text
        cleaned_text = self._clean_text(text)
        
        # Extract fields using patterns
        for field, patterns in self.field_patterns.items():
            best_match = None
            best_confidence = 0
            
            for pattern in patterns:
                matches = re.finditer(pattern, cleaned_text, re.IGNORECASE | re.MULTILINE)
                for match in matches:
                    if match.group(1):
                        confidence = self._calculate_pattern_confidence(match.group(1), field)
                        if confidence > best_confidence:
                            best_match = match.group(1).strip()
                            best_confidence = confidence
            
            if best_match:
                structured_data[field] = self._normalize_field_value(best_match, field)
                confidence_scores[field] = best_confidence
        
        # Post-process and validate extracted data
        structured_data = self._post_process_data(structured_data)
        
        return {
            'extracted_fields': structured_data,
            'confidence_scores': confidence_scores,
            'total_fields_found': len(structured_data),
            'processing_metadata': {
                'text_length': len(cleaned_text),
                'language': language.value,
                'extraction_timestamp': datetime.now().isoformat()
            }
        }
    
    def _clean_text(self, text: str) -> str:
        """
        Clean and normalize extracted text.
        """
        # Remove extra whitespace
        text = re.sub(r'\s+', ' ', text)
        # Remove special characters that might interfere
        text = re.sub(r'[|_=]+', ' ', text)
        # Normalize line endings
        text = text.replace('\r\n', '\n').replace('\r', '\n')
        return text.strip()
    
    def _calculate_pattern_confidence(self, value: str, field: str) -> float:
        """
        Calculate confidence score for a pattern match.
        """
        base_confidence = 0.7
        
        # Adjust confidence based on field type and value characteristics
        if field == "document_number" and re.match(r'^[A-Z0-9\-\/]+$', value):
            return base_confidence + 0.2
        elif field == "survey_number" and re.match(r'^[0-9\/\-]+$', value):
            return base_confidence + 0.15
        elif field == "total_area" and re.match(r'^[0-9\.,]+$', value):
            return base_confidence + 0.1
        
        return base_confidence
    
    def _normalize_field_value(self, value: str, field: str) -> Any:
        """
        Normalize field values based on their type.
        """
        if field == "total_area":
            # Extract numeric value and convert to decimal
            numeric_match = re.search(r'([0-9\.,]+)', value)
            if numeric_match:
                try:
                    return float(numeric_match.group(1).replace(',', ''))
                except ValueError:
                    return value
        
        # Capitalize names and places
        if field in ["owner_name", "village_name", "district", "taluka"]:
            return ' '.join(word.capitalize() for word in value.split())
        
        return value.strip()
    
    def _post_process_data(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Post-process extracted data for better accuracy.
        """
        # Fuzzy match known values
        if 'village_name' in data:
            # This could be enhanced with a database of known villages
            pass
        
        # Validate and correct data types
        if 'total_area' in data:
            try:
                data['total_area_acres'] = float(data['total_area'])
                data['total_area_hectares'] = data['total_area_acres'] * 0.404686  # Convert acres to hectares
            except (ValueError, TypeError):
                pass
        
        return data
    
    def create_patta_record_from_ocr(self, structured_data: Dict[str, Any], ocr_metadata: Dict[str, Any]) -> PattaRecordCreate:
        """
        Create a PattaRecordCreate object from OCR extracted data.
        """
        extracted_fields = structured_data.get('extracted_fields', {})
        
        # Map extracted fields to PattaRecordCreate
        patta_data = {
            'document_number': extracted_fields.get('document_number'),
            'survey_number': extracted_fields.get('survey_number'),
            'village_name': extracted_fields.get('village_name'),
            'owner_name': extracted_fields.get('owner_name'),
            'total_area_acres': extracted_fields.get('total_area_acres'),
            'total_area_hectares': extracted_fields.get('total_area_hectares'),
            
            # OCR metadata
            'ocr_text': ocr_metadata.get('raw_text', ''),
            'ocr_language': ocr_metadata.get('language', 'eng'),
            'ocr_confidence': Decimal(str(ocr_metadata.get('confidence', 0))),
            'extraction_metadata': structured_data,
            
            # Set default status
            'status': 'extracted',
            'validation_status': 'pending'
        }
        
        # Remove None values
        patta_data = {k: v for k, v in patta_data.items() if v is not None}
        
        return PattaRecordCreate(**patta_data)
    
    async def process_document(self, image_data: str, language: OCRLanguage, 
                             processing_mode: OCRProcessingMode, enhance_image: bool = True) -> OCRProcessResponse:
        """
        Main method to process a patta document.
        """
        start_time = datetime.now()
        errors = []
        
        try:
            # Decode base64 image
            image_bytes = base64.b64decode(image_data)
            image = Image.open(io.BytesIO(image_bytes))
            
            # Preprocess image
            processed_image, preprocessing_steps = self.preprocess_image(image, enhance_image)
            
            # Extract text with confidence
            tesseract_lang = self.supported_languages.get(language, "eng")
            raw_text, confidence, bounding_boxes = self.extract_text_with_confidence(
                processed_image, tesseract_lang, processing_mode
            )
            
            # Parse structured data
            structured_data = self.parse_structured_data(raw_text, language)
            
            # Calculate processing time
            processing_time = (datetime.now() - start_time).total_seconds()
            
            # Generate suggestions for corrections
            suggestions = self._generate_correction_suggestions(structured_data)
            
            return OCRProcessResponse(
                extracted_text=raw_text,
                structured_data=structured_data,
                confidence_score=confidence,
                processing_time=processing_time,
                bounding_boxes=bounding_boxes,
                suggested_corrections=suggestions
            )
            
        except Exception as e:
            logger.error(f"Error processing document: {str(e)}")
            errors.append(str(e))
            
            return OCRProcessResponse(
                extracted_text="",
                structured_data={'errors': errors},
                confidence_score=0.0,
                processing_time=(datetime.now() - start_time).total_seconds(),
                bounding_boxes={},
                suggested_corrections={}
            )
    
    def _generate_correction_suggestions(self, structured_data: Dict[str, Any]) -> Dict[str, str]:
        """
        Generate suggestions for correcting extracted data.
        """
        suggestions = {}
        extracted_fields = structured_data.get('extracted_fields', {})
        
        # Suggest corrections for known fields using fuzzy matching
        for field, value in extracted_fields.items():
            if field == 'village_name' and value:
                # This could be enhanced with a proper database lookup
                if len(value) < 3 or not value.replace(' ', '').isalpha():
                    suggestions[field] = "Please verify village name spelling"
            
            elif field == 'owner_name' and value:
                if len(value) < 2 or any(char.isdigit() for char in value):
                    suggestions[field] = "Please verify owner name"
        
        return suggestions

# Create singleton instance
ocr_service = OCRService()