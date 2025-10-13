#!/usr/bin/env python3
"""
Extract specific Indian states from the Indian_States.txt GeoJSON file
and create a clean GeoJSON file for use in the application.
"""

import json
import sys
from pathlib import Path

# States we need (map display name to file name)
REQUIRED_STATES = {
    "Madhya Pradesh": "Madhya Pradesh",
    "Orissa": "Odisha",  # Orissa is the old name for Odisha
    "Andhra Pradesh": "Andhra Pradesh",  # Will use this for Telangana approximation
    "Tripura": "Tripura"
}

def extract_states():
    """Extract required states from the Indian_States.txt file."""
    
    # Try both possible locations for the source file
    possible_sources = [
        Path(__file__).parent.parent / "data" / "indian_states_full.geojson",
        Path(__file__).parent.parent.parent / "Indian_States.txt"
    ]
    
    source_file = None
    for possible_file in possible_sources:
        if possible_file.exists():
            source_file = possible_file
            break
    
    if not source_file:
        print(f"Error: Indian states GeoJSON not found in any of these locations:")
        for pf in possible_sources:
            print(f"  - {pf}")
        sys.exit(1)
    
    print(f"Reading from: {source_file}")
    
    with open(source_file, 'r') as f:
        data = json.load(f)
    
    # Extract only the required states
    required_features = []
    found_states = set()
    
    for feature in data['features']:
        state_name = feature['properties'].get('NAME_1', '')
        
        if state_name in REQUIRED_STATES:
            # Update the display name if needed
            display_name = REQUIRED_STATES[state_name]
            feature['properties']['display_name'] = display_name
            feature['properties']['original_name'] = state_name
            
            required_features.append(feature)
            found_states.add(state_name)
            print(f"✓ Found: {state_name} (will display as: {display_name})")
    
    # Check if we found all required states
    missing = set(REQUIRED_STATES.keys()) - found_states
    if missing:
        print(f"\n⚠️  Warning: Could not find states: {missing}")
    
    # Create the output GeoJSON
    output_geojson = {
        "type": "FeatureCollection",
        "features": required_features
    }
    
    # Save to backend data directory
    output_dir = Path(__file__).parent.parent / "data"
    output_dir.mkdir(exist_ok=True)
    
    output_file = output_dir / "tribal_states.geojson"
    
    with open(output_file, 'w') as f:
        json.dump(output_geojson, f, indent=2)
    
    print(f"\n✅ Successfully created: {output_file}")
    print(f"   Extracted {len(required_features)} states")
    
    return output_file

if __name__ == "__main__":
    extract_states()
