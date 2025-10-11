#!/usr/bin/env python3
"""
Script to generate realistic Patta records for tribal areas in MP, Tripura, Odisha, Telangana
"""

import asyncio
import json
import random
from datetime import datetime, date, timedelta
from decimal import Decimal
from typing import List, Dict, Any
import uuid
import sys
import os

# Add the app directory to the path
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

from app.db.database import get_supabase_admin_client
from app.models.schemas import (
    LandType, LandClassification, TenureType, PattaStatus, ValidationStatus
)

# Tribal areas data with realistic coordinates and details
TRIBAL_AREAS = {
    "Madhya Pradesh": {
        "districts": {
            "Bastar": {
                "center": [19.1136, 81.9597],
                "villages": [
                    {"name": "Kondagaon", "lat": 19.5918, "lng": 81.6615},
                    {"name": "Narayanpur", "lat": 19.6745, "lng": 81.3422},
                    {"name": "Kanker", "lat": 20.2711, "lng": 81.4914},
                    {"name": "Dantewada", "lat": 18.8932, "lng": 81.3556},
                    {"name": "Bijapur", "lat": 18.6339, "lng": 80.7342},
                    {"name": "Sukma", "lat": 18.3846, "lng": 81.6712},
                    {"name": "Jagdalpur", "lat": 19.0816, "lng": 82.0345},
                    {"name": "Antagarh", "lat": 18.8276, "lng": 81.7834},
                    {"name": "Baderajpur", "lat": 19.2845, "lng": 81.8932},
                    {"name": "Chitrakote", "lat": 19.1823, "lng": 82.1456}
                ]
            },
            "Dindori": {
                "center": [22.9446, 81.0784],
                "villages": [
                    {"name": "Amarkantak", "lat": 22.6725, "lng": 81.7583},
                    {"name": "Samnapur", "lat": 22.8934, "lng": 81.3456},
                    {"name": "Karanjia", "lat": 22.7645, "lng": 81.2134},
                    {"name": "Bajag", "lat": 22.9876, "lng": 80.9234},
                    {"name": "Shahpura", "lat": 23.0234, "lng": 81.4567}
                ]
            },
            "Mandla": {
                "center": [22.5993, 80.3711],
                "villages": [
                    {"name": "Kanha", "lat": 22.3346, "lng": 80.6112},
                    {"name": "Ghughri", "lat": 22.7834, "lng": 80.2456},
                    {"name": "Niwas", "lat": 22.5612, "lng": 80.7891},
                    {"name": "Bharatpur", "lat": 22.4567, "lng": 80.1234},
                    {"name": "Bichhiya", "lat": 22.6789, "lng": 80.8901}
                ]
            }
        }
    },
    "Tripura": {
        "districts": {
            "Dhalai": {
                "center": [23.8572, 91.9070],
                "villages": [
                    {"name": "Kamalpur", "lat": 24.1823, "lng": 91.8345},
                    {"name": "Longtharai", "lat": 23.7456, "lng": 91.9876},
                    {"name": "Gandacherra", "lat": 23.9234, "lng": 91.7654},
                    {"name": "Dumburnagar", "lat": 23.8012, "lng": 92.0123},
                    {"name": "Kulai", "lat": 23.6789, "lng": 91.8456}
                ]
            },
            "Khowai": {
                "center": [24.0697, 91.5983],
                "villages": [
                    {"name": "Khowai", "lat": 24.0697, "lng": 91.5983},
                    {"name": "Tulashikhar", "lat": 24.1456, "lng": 91.6234},
                    {"name": "Padmabil", "lat": 23.9876, "lng": 91.5345},
                    {"name": "Lakshmipur", "lat": 24.0123, "lng": 91.6789},
                    {"name": "Teliamura", "lat": 23.9234, "lng": 91.4567}
                ]
            },
            "Gomati": {
                "center": [23.5251, 91.4026],
                "villages": [
                    {"name": "Udaipur", "lat": 23.5332, "lng": 91.4897},
                    {"name": "Kakraban", "lat": 23.6123, "lng": 91.3456},
                    {"name": "Silachhari", "lat": 23.4567, "lng": 91.4789},
                    {"name": "Matabari", "lat": 23.5789, "lng": 91.5234},
                    {"name": "Rajnagar", "lat": 23.4234, "lng": 91.3789}
                ]
            }
        }
    },
    "Odisha": {
        "districts": {
            "Mayurbhanj": {
                "center": [21.9288, 86.7379],
                "villages": [
                    {"name": "Similipal", "lat": 21.7234, "lng": 86.8456},
                    {"name": "Jenabil", "lat": 21.9876, "lng": 86.6789},
                    {"name": "Thakurmunda", "lat": 21.8567, "lng": 86.9123},
                    {"name": "Rairangpur", "lat": 22.0456, "lng": 86.5678},
                    {"name": "Bijatala", "lat": 21.7891, "lng": 86.7234},
                    {"name": "Kusumi", "lat": 21.9234, "lng": 86.8901},
                    {"name": "Bangriposi", "lat": 21.8123, "lng": 86.5345},
                    {"name": "Karanjia", "lat": 21.9567, "lng": 86.7890}
                ]
            },
            "Koraput": {
                "center": [18.8111, 82.7106],
                "villages": [
                    {"name": "Jeypore", "lat": 18.8560, "lng": 82.5693},
                    {"name": "Kotpad", "lat": 18.7234, "lng": 82.8456},
                    {"name": "Nabarangpur", "lat": 19.2266, "lng": 82.5439},
                    {"name": "Umerkote", "lat": 19.6567, "lng": 82.2089},
                    {"name": "Malkangiri", "lat": 18.3484, "lng": 81.9589},
                    {"name": "Chitrakonda", "lat": 18.2567, "lng": 82.1234},
                    {"name": "Borigumma", "lat": 18.9234, "lng": 82.7891}
                ]
            },
            "Keonjhar": {
                "center": [21.6297, 85.5805],
                "villages": [
                    {"name": "Anandapur", "lat": 21.2123, "lng": 86.1234},
                    {"name": "Harichandanpur", "lat": 21.7456, "lng": 85.4567},
                    {"name": "Patna", "lat": 21.5678, "lng": 85.8901},
                    {"name": "Champua", "lat": 21.9234, "lng": 85.6789},
                    {"name": "Ghatgaon", "lat": 21.4567, "lng": 85.7234}
                ]
            }
        }
    },
    "Telangana": {
        "districts": {
            "Adilabad": {
                "center": [19.6719, 78.5364],
                "villages": [
                    {"name": "Utnoor", "lat": 19.4567, "lng": 78.8901},
                    {"name": "Indravelli", "lat": 19.2234, "lng": 78.7456},
                    {"name": "Kerameri", "lat": 19.5678, "lng": 78.6123},
                    {"name": "Jainoor", "lat": 19.7890, "lng": 78.4567},
                    {"name": "Sirpur", "lat": 19.3456, "lng": 78.9234},
                    {"name": "Koutala", "lat": 19.6234, "lng": 78.7891},
                    {"name": "Boath", "lat": 19.8123, "lng": 78.5678}
                ]
            },
            "Khammam": {
                "center": [17.2473, 80.1514],
                "villages": [
                    {"name": "Bhadrachalam", "lat": 17.6688, "lng": 80.8931},
                    {"name": "Burgampahad", "lat": 17.3456, "lng": 80.2345},
                    {"name": "Charla", "lat": 17.5678, "lng": 80.7891},
                    {"name": "Kusumanchi", "lat": 17.1234, "lng": 80.5678},
                    {"name": "Dummugudem", "lat": 17.7890, "lng": 80.9234}
                ]
            },
            "Kumuram Bheem": {
                "center": [19.3370, 79.0195],
                "villages": [
                    {"name": "Asifabad", "lat": 19.3585, "lng": 79.2846},
                    {"name": "Rebbena", "lat": 19.4567, "lng": 79.1234},
                    {"name": "Kagaznagar", "lat": 19.3234, "lng": 79.4567},
                    {"name": "Penchikalpet", "lat": 19.2890, "lng": 79.0123},
                    {"name": "Wankdi", "lat": 19.5123, "lng": 79.3456}
                ]
            }
        }
    }
}

# Common tribal names for different states
TRIBAL_NAMES = {
    "Madhya Pradesh": {
        "first_names": [
            "Ramesh", "Suresh", "Mukesh", "Ganesh", "Mahesh", "Dinesh", "Naresh", "Rajesh",
            "Sita", "Gita", "Rita", "Anita", "Sunita", "Mamta", "Savita", "Geeta",
            "Lakhan", "Mohan", "Sohan", "Rohan", "Kishan", "Bishan", "Hari", "Shyam",
            "Kamla", "Pushpa", "Shanti", "Parvati", "Saraswati", "Laxmi", "Durga", "Kali"
        ],
        "surnames": [
            "Markam", "Netam", "Mandavi", "Korram", "Uikey", "Tekam", "Karma", "Gond",
            "Baiga", "Kol", "Bharia", "Sahariya", "Korku", "Pando", "Kawar", "Bhil"
        ]
    },
    "Tripura": {
        "first_names": [
            "Bijoy", "Ajoy", "Sujoy", "Nirmal", "Kamal", "Bimal", "Vimal", "Amal",
            "Rina", "Mina", "Gina", "Tina", "Hina", "Kiran", "Purnima", "Pratima",
            "Ratan", "Ketan", "Chetan", "Milan", "Nayan", "Gagan", "Kiran", "Tarun"
        ],
        "surnames": [
            "Tripura", "Reang", "Jamatia", "Chakma", "Halam", "Mog", "Lushai", "Kuki",
            "Debbarma", "Noatia", "Koloi", "Murasing", "Uchai", "Rupini", "Molsom"
        ]
    },
    "Odisha": {
        "first_names": [
            "Bishnu", "Krishna", "Jagannath", "Balaram", "Subash", "Prakash", "Akash", "Bikash",
            "Sabitri", "Basanti", "Kalyani", "Padmini", "Kamala", "Radha", "Gouri", "Anjali",
            "Rabi", "Kabi", "Gopi", "Topi", "Muni", "Bapi", "Tutu", "Butu"
        ],
        "surnames": [
            "Santal", "Oraon", "Munda", "Ho", "Kharia", "Bhuyan", "Kondh", "Paraja",
            "Gadaba", "Bonda", "Juang", "Saora", "Kisan", "Gond", "Kolha", "Mahali"
        ]
    },
    "Telangana": {
        "first_names": [
            "Venkatesh", "Rajesh", "Suresh", "Ramesh", "Mahesh", "Ganesh", "Naresh", "Dinesh",
            "Lakshmi", "Padma", "Kamala", "Sarada", "Sita", "Gita", "Radha", "Rukmini",
            "Ravi", "Shiva", "Krishna", "Rama", "Anjaiah", "Mallaiah", "Yellaiah", "Pentaiah"
        ],
        "surnames": [
            "Gond", "Koya", "Yerukula", "Yanadi", "Lambada", "Chenchu", "Thottinaidu", "Bagata",
            "Khond", "Pardhan", "Thakur", "Kolam", "Andh", "Bhil", "Gadaba", "Mukha"
        ]
    }
}

# Land types and classifications common in tribal areas
LAND_DETAILS = {
    "land_types": [
        LandType.AGRICULTURAL, LandType.FOREST, LandType.RESIDENTIAL, LandType.OTHER
    ],
    "land_classifications": [
        LandClassification.DRY, LandClassification.WET, LandClassification.GARDEN, 
        LandClassification.ORCHARD, LandClassification.FALLOW, LandClassification.WASTELAND
    ],
    "tenure_types": [
        TenureType.OWNERSHIP, TenureType.RIGHTS, TenureType.OCCUPANCY, TenureType.JOINT
    ]
}

def generate_coordinates_polygon(center_lat: float, center_lng: float, area_hectares: float) -> Dict[str, Any]:
    """Generate a realistic polygon around a center point for given area"""
    # Approximate degrees per hectare (very rough calculation)
    # 1 hectare ≈ 0.01 km² ≈ 0.003 degrees (varies by latitude)
    
    size_factor = (area_hectares / 10) ** 0.5  # Scale factor
    lat_offset = size_factor * 0.002  # ~0.2 km
    lng_offset = size_factor * 0.003  # ~0.3 km
    
    # Create a roughly rectangular polygon with some variation
    variation = 0.0005
    
    polygon_coords = [
        [center_lng - lng_offset + random.uniform(-variation, variation), 
         center_lat - lat_offset + random.uniform(-variation, variation)],
        [center_lng + lng_offset + random.uniform(-variation, variation), 
         center_lat - lat_offset + random.uniform(-variation, variation)],
        [center_lng + lng_offset + random.uniform(-variation, variation), 
         center_lat + lat_offset + random.uniform(-variation, variation)],
        [center_lng - lng_offset + random.uniform(-variation, variation), 
         center_lat + lat_offset + random.uniform(-variation, variation)],
        [center_lng - lng_offset + random.uniform(-variation, variation), 
         center_lat - lat_offset + random.uniform(-variation, variation)]  # Close the polygon
    ]
    
    return {
        "polygon": {
            "type": "Polygon",
            "coordinates": [polygon_coords]
        },
        "bounds": {
            "min_lat": center_lat - lat_offset,
            "max_lat": center_lat + lat_offset,
            "min_lng": center_lng - lng_offset,
            "max_lng": center_lng + lng_offset
        },
        "center": {
            "lat": center_lat,
            "lng": center_lng
        }
    }

def generate_patta_record(state: str, district: str, village_data: Dict) -> Dict[str, Any]:
    """Generate a single realistic patta record"""
    
    # Generate area (between 0.5 to 10 hectares for tribal lands)
    total_area_hectares = round(random.uniform(0.5, 10.0), 2)
    total_area_acres = round(total_area_hectares * 2.47105, 2)
    cultivable_ratio = random.uniform(0.6, 0.9)
    cultivable_area_acres = round(total_area_acres * cultivable_ratio, 2)
    non_cultivable_area_acres = round(total_area_acres - cultivable_area_acres, 2)
    
    # Generate owner details
    names_data = TRIBAL_NAMES[state]
    first_name = random.choice(names_data["first_names"])
    surname = random.choice(names_data["surnames"])
    owner_name = f"{first_name} {surname}"
    
    # Father's name
    father_first = random.choice(names_data["first_names"])
    father_name = f"{father_first} {surname}"
    
    # Generate coordinates around village center
    village_lat = village_data["lat"] + random.uniform(-0.02, 0.02)  # ~2km radius
    village_lng = village_data["lng"] + random.uniform(-0.02, 0.02)
    
    coordinates = generate_coordinates_polygon(village_lat, village_lng, total_area_hectares)
    
    # Generate document numbers
    survey_number = f"{random.randint(100, 999)}/{random.randint(1, 20)}"
    document_number = f"PATTA/{state[:2].upper()}/{datetime.now().year}/{random.randint(1000, 9999)}"
    revenue_survey_number = f"RS/{random.randint(1, 999)}"
    khata_number = f"KH/{random.randint(100, 999)}"
    
    # Generate dates
    registration_date = datetime.now().date() - timedelta(days=random.randint(365, 3650))
    document_date = registration_date - timedelta(days=random.randint(1, 180))
    
    # Generate occupation and caste
    occupations = ["Farmer", "Forest Worker", "Artisan", "Laborer", "Small Business"]
    castes = ["ST", "SC", "OBC"]  # Tribal categories
    
    # Status distribution (most should be approved for existing records)
    status_weights = [
        (PattaStatus.APPROVED, 0.6),
        (PattaStatus.VALIDATED, 0.2),
        (PattaStatus.PENDING, 0.15),
        (PattaStatus.PROCESSING, 0.05)
    ]
    status = random.choices([s[0] for s in status_weights], [s[1] for s in status_weights])[0]
    
    validation_status = ValidationStatus.VALIDATED if status in [PattaStatus.APPROVED, PattaStatus.VALIDATED] else ValidationStatus.PENDING
    
    record = {
        "id": str(uuid.uuid4()),
        "document_number": document_number,
        "survey_number": survey_number,
        "sub_division": f"Sub-Div {random.randint(1, 5)}",
        "village_name": village_data["name"],
        "taluka": f"Taluka {village_data['name']}",
        "district": district,
        "state": state,
        
        "land_type": random.choice(LAND_DETAILS["land_types"]).value,
        "land_classification": random.choice(LAND_DETAILS["land_classifications"]).value,
        "total_area_acres": total_area_acres,
        "total_area_hectares": total_area_hectares,
        "cultivable_area_acres": cultivable_area_acres,
        "non_cultivable_area_acres": non_cultivable_area_acres,
        
        "owner_name": owner_name,
        "father_name": father_name,
        "owner_address": f"Village {village_data['name']}, {district}, {state}",
        "owner_caste": random.choice(castes),
        "owner_occupation": random.choice(occupations),
        
        "coordinates": coordinates,
        
        "tenure_type": random.choice(LAND_DETAILS["tenure_types"]).value,
        "tenure_period": "Permanent" if status == PattaStatus.APPROVED else "Provisional",
        "rights_description": "Forest Rights under FRA 2006",
        "restrictions": "As per Forest Rights Act guidelines",
        
        "revenue_survey_number": revenue_survey_number,
        "khata_number": khata_number,
        "khatauni_number": f"KU/{random.randint(1, 999)}",
        "assessment_number": f"ASS/{random.randint(1000, 9999)}",
        "annual_revenue": round(random.uniform(500, 5000), 2),
        
        "document_date": document_date.isoformat(),
        "registration_date": registration_date.isoformat(),
        "last_updated_date": (registration_date + timedelta(days=random.randint(1, 30))).isoformat(),
        "remarks": f"Tribal land under FRA - {status.value.title()}",
        "tags": ["tribal", "fra", state.lower(), district.lower()],
        
        "status": status.value,
        "validation_status": validation_status.value,
        "validation_notes": "Verified with local records" if validation_status == ValidationStatus.VALIDATED else None,
        "manually_corrected_fields": [],
        
        "created_at": (registration_date + timedelta(days=1)).isoformat(),
        "updated_at": (registration_date + timedelta(days=random.randint(1, 60))).isoformat()
    }
    
    return record

async def insert_patta_records(records: List[Dict[str, Any]]):
    """Insert patta records into Supabase"""
    client = get_supabase_admin_client()
    
    # Insert in batches of 100
    batch_size = 100
    for i in range(0, len(records), batch_size):
        batch = records[i:i + batch_size]
        try:
            result = client.table('patta_records').insert(batch).execute()
            print(f"Inserted batch {i//batch_size + 1}: {len(batch)} records")
        except Exception as e:
            print(f"Error inserting batch {i//batch_size + 1}: {e}")
            # Try inserting one by one to identify problematic records
            for j, record in enumerate(batch):
                try:
                    client.table('patta_records').insert(record).execute()
                    print(f"  Successfully inserted record {i + j + 1}")
                except Exception as e2:
                    print(f"  Failed to insert record {i + j + 1}: {e2}")
                    print(f"  Problematic record: {record['document_number']}")

async def main():
    """Main function to generate and insert patta data"""
    print("Starting Patta data generation...")
    
    all_records = []
    records_per_village = 8  # Average number of records per village
    
    for state, state_data in TRIBAL_AREAS.items():
        print(f"\nGenerating records for {state}...")
        
        for district, district_data in state_data["districts"].items():
            print(f"  District: {district}")
            
            for village in district_data["villages"]:
                village_records = random.randint(5, records_per_village + 3)  # 5-11 records per village
                
                for _ in range(village_records):
                    record = generate_patta_record(state, district, village)
                    all_records.append(record)
                
                print(f"    Village {village['name']}: {village_records} records")
    
    print(f"\nGenerated {len(all_records)} total records")
    print("Inserting into database...")
    
    await insert_patta_records(all_records)
    
    print("\nData generation completed!")
    print(f"Summary:")
    print(f"  Total records: {len(all_records)}")
    
    # Print summary by state
    for state in TRIBAL_AREAS.keys():
        state_records = [r for r in all_records if r['state'] == state]
        print(f"  {state}: {len(state_records)} records")

if __name__ == "__main__":
    asyncio.run(main())