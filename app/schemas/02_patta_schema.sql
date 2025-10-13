-- Enable UUID extension if not already enabled
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Table for storing patta document records
CREATE TABLE IF NOT EXISTS patta_records (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    
    -- Document metadata
    document_number TEXT,
    survey_number TEXT,
    sub_division TEXT,
    village_name TEXT,
    taluka TEXT,
    district TEXT,
    state TEXT,
    
    -- Land details
    land_type TEXT, -- agricultural, non-agricultural, forest, etc.
    land_classification TEXT, -- wet, dry, garden, etc.
    total_area_acres DECIMAL(10,4),
    total_area_hectares DECIMAL(10,4),
    cultivable_area_acres DECIMAL(10,4),
    non_cultivable_area_acres DECIMAL(10,4),
    
    -- Owner details
    owner_name TEXT,
    father_name TEXT,
    owner_address TEXT,
    owner_caste TEXT,
    owner_occupation TEXT,
    
    -- Coordinates and spatial data
    coordinates JSONB, -- Store multiple coordinate points if needed
    geom GEOMETRY(POLYGON, 4326), -- PostGIS geometry for land boundaries
    
    -- Document processing metadata
    original_document_url TEXT,
    processed_image_url TEXT,
    ocr_text TEXT, -- Raw OCR extracted text
    ocr_language TEXT, -- Language used for OCR processing
    ocr_confidence DECIMAL(5,2), -- OCR confidence score
    extraction_metadata JSONB, -- Store extraction details, entities found, etc.
    
    -- Validation and status
    status TEXT NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'processing', 'extracted', 'validated', 'approved', 'rejected')),
    validation_status TEXT DEFAULT 'pending' CHECK (validation_status IN ('pending', 'manual_review', 'validated', 'corrected')),
    validation_notes TEXT,
    manually_corrected_fields TEXT[], -- Array of field names that were manually corrected
    
    -- Rights and tenure details
    tenure_type TEXT, -- ownership, lease, rights, etc.
    tenure_period TEXT,
    rights_description TEXT,
    restrictions TEXT,
    
    -- Revenue details
    revenue_survey_number TEXT,
    khata_number TEXT,
    khatauni_number TEXT,
    assessment_number TEXT,
    annual_revenue DECIMAL(10,2),
    
    -- Additional metadata
    document_date DATE,
    registration_date DATE,
    last_updated_date DATE,
    remarks TEXT,
    tags TEXT[],
    
    -- System metadata
    created_by UUID REFERENCES auth.users(id),
    updated_by UUID REFERENCES auth.users(id),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT now()
);

-- Create indexes for better query performance
CREATE INDEX IF NOT EXISTS patta_records_village_idx ON patta_records(village_name);
CREATE INDEX IF NOT EXISTS patta_records_district_idx ON patta_records(district);
CREATE INDEX IF NOT EXISTS patta_records_owner_idx ON patta_records(owner_name);
CREATE INDEX IF NOT EXISTS patta_records_survey_number_idx ON patta_records(survey_number);
CREATE INDEX IF NOT EXISTS patta_records_document_number_idx ON patta_records(document_number);
CREATE INDEX IF NOT EXISTS patta_records_status_idx ON patta_records(status);
CREATE INDEX IF NOT EXISTS patta_records_geom_idx ON patta_records USING GIST (geom);
CREATE INDEX IF NOT EXISTS patta_records_created_at_idx ON patta_records(created_at);

-- Table for storing OCR extraction history and versions
CREATE TABLE IF NOT EXISTS patta_ocr_extractions (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    patta_record_id UUID NOT NULL REFERENCES patta_records(id) ON DELETE CASCADE,
    
    -- OCR processing details
    ocr_engine TEXT NOT NULL, -- tesseract, google_vision, etc.
    language_code TEXT NOT NULL, -- eng, hin, tel, tam, etc.
    processing_mode TEXT, -- document, handwritten, mixed
    
    -- Raw extraction data
    raw_text TEXT,
    structured_data JSONB, -- Extracted entities and their confidence scores
    bounding_boxes JSONB, -- Text bounding boxes for UI display
    confidence_scores JSONB, -- Per-field confidence scores
    
    -- Processing metadata
    processing_time_seconds DECIMAL(8,2),
    image_preprocessing_applied TEXT[],
    errors_encountered TEXT[],
    
    -- Version control
    version_number INTEGER NOT NULL DEFAULT 1,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now()
);

-- Create indexes for OCR extractions
CREATE INDEX IF NOT EXISTS patta_ocr_extractions_record_idx ON patta_ocr_extractions(patta_record_id);
CREATE INDEX IF NOT EXISTS patta_ocr_extractions_active_idx ON patta_ocr_extractions(is_active);
CREATE INDEX IF NOT EXISTS patta_ocr_extractions_language_idx ON patta_ocr_extractions(language_code);

-- Function to update the geom column from coordinates JSONB
CREATE OR REPLACE FUNCTION update_patta_geom_from_coordinates()
RETURNS TRIGGER AS $$
BEGIN
    -- If coordinates exist and contain polygon data, create geometry
    IF NEW.coordinates IS NOT NULL AND NEW.coordinates ? 'polygon' THEN
        NEW.geom = ST_SetSRID(
            ST_GeomFromGeoJSON(NEW.coordinates->>'polygon'),
            4326
        );
    ELSIF NEW.coordinates IS NOT NULL AND NEW.coordinates ? 'bounds' THEN
        -- If bounds are provided, create a rectangular polygon
        DECLARE
            bounds JSONB := NEW.coordinates->'bounds';
            min_lat DECIMAL := (bounds->>'min_lat')::DECIMAL;
            max_lat DECIMAL := (bounds->>'max_lat')::DECIMAL;
            min_lng DECIMAL := (bounds->>'min_lng')::DECIMAL;
            max_lng DECIMAL := (bounds->>'max_lng')::DECIMAL;
        BEGIN
            NEW.geom = ST_SetSRID(
                ST_MakeEnvelope(min_lng, min_lat, max_lng, max_lat),
                4326
            );
        END;
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Trigger to update geometry from coordinates
CREATE TRIGGER update_patta_geom
BEFORE INSERT OR UPDATE ON patta_records
FOR EACH ROW
EXECUTE FUNCTION update_patta_geom_from_coordinates();

-- Trigger to update updated_at timestamp
CREATE TRIGGER update_patta_records_modtime
BEFORE UPDATE ON patta_records
FOR EACH ROW
EXECUTE FUNCTION update_modified_column();

-- Function to calculate area in hectares from geometry
CREATE OR REPLACE FUNCTION calculate_area_from_geom()
RETURNS TRIGGER AS $$
BEGIN
    -- Calculate area in hectares if geometry exists
    IF NEW.geom IS NOT NULL THEN
        NEW.total_area_hectares = ST_Area(ST_Transform(NEW.geom, 3857)) / 10000.0; -- Convert m² to hectares
        NEW.total_area_acres = NEW.total_area_hectares * 2.47105; -- Convert hectares to acres
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Trigger to auto-calculate area from geometry
CREATE TRIGGER calculate_patta_area
BEFORE INSERT OR UPDATE ON patta_records
FOR EACH ROW
EXECUTE FUNCTION calculate_area_from_geom();

-- Function to get patta records by location
CREATE OR REPLACE FUNCTION get_patta_records_by_location(
    search_lat DECIMAL,
    search_lng DECIMAL,
    radius_km DECIMAL DEFAULT 5.0
)
RETURNS TABLE (
    id UUID,
    document_number TEXT,
    owner_name TEXT,
    village_name TEXT,
    total_area_hectares DECIMAL,
    distance_km DECIMAL
) AS $$
BEGIN
    RETURN QUERY
    SELECT 
        pr.id,
        pr.document_number,
        pr.owner_name,
        pr.village_name,
        pr.total_area_hectares,
        ST_Distance(
            ST_Transform(pr.geom, 3857),
            ST_Transform(ST_SetSRID(ST_MakePoint(search_lng, search_lat), 4326), 3857)
        ) / 1000.0 as distance_km
    FROM patta_records pr
    WHERE pr.geom IS NOT NULL
    AND ST_DWithin(
        ST_Transform(pr.geom, 3857),
        ST_Transform(ST_SetSRID(ST_MakePoint(search_lng, search_lat), 4326), 3857),
        radius_km * 1000
    )
    ORDER BY distance_km;
END;
$$ LANGUAGE plpgsql;