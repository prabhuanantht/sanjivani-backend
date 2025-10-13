# Tribal States GeoJSON Data

This directory contains accurate geographical boundary data for tribal states in India used by the FRA Atlas Insights Dashboard.

## Files

- `tribal_states.geojson` - Simplified GeoJSON with accurate state boundaries (automatically updated)
- `tribal_states_simplified.geojson` - Backup of simplified data

## Source Data

The original high-resolution state boundaries were extracted from `Indian_States.txt` (root directory), which contains official administrative boundary data for all Indian states.

## States Included

1. **Madhya Pradesh** - Major tribal areas including Bastar, Dantewada, Mandla, Dindori, Jhabua, Alirajpur
2. **Odisha** (formerly Orissa) - Tribal districts including Mayurbhanj, Koraput, Rayagada, Kandhamal, Gajapati, Malkangiri
3. **Telangana** - Using Andhra Pradesh boundary data (pre-split boundaries) for districts Adilabad, Kumuram Bheem, Mancherial, Bhadradri Kothagudem, Khammam
4. **Tripura** - All major districts: West Tripura, Dhalai, Gomati, Khowai, North Tripura

## Data Processing Pipeline

1. **Extract**: `scripts/extract_states.py` - Extracts the 4 required states from the full Indian states GeoJSON
2. **Simplify**: `scripts/simplify_geojson.py` - Reduces polygon complexity from ~78,573 total points to ~3,856 points (95% reduction) while maintaining visual accuracy
3. **Generate**: `scripts/generate_insights_data.py` - Uses the simplified boundaries to populate the database

## Why Simplification?

The original high-resolution boundaries contain tens of thousands of coordinate points, which:
- Cause timeout errors when sending to Supabase
- Are unnecessarily detailed for web map display at state level
- Impact frontend performance

The simplified boundaries maintain the accurate shape of each state while being optimized for database storage and web display.

## Regenerating Data

If you need to update the boundaries or add new states:

```bash
# 1. Extract states from Indian_States.txt
python scripts/extract_states.py

# 2. Simplify the polygons
python scripts/simplify_geojson.py

# 3. Populate the database
python scripts/generate_insights_data.py
```

## Map Display

The boundaries are displayed on the Insights Dashboard map with color-coding based on FRA implementation coverage percentage:

- 🔴 Red (0-25%): Low coverage
- 🟡 Yellow (25-50%): Medium-low coverage  
- 🟢 Light Green (50-75%): Medium-high coverage
- 🟢 Dark Green (75-100%): High coverage
