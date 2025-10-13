#!/usr/bin/env python3
"""
Simplify GeoJSON polygons by reducing the number of coordinate points
while maintaining the overall shape. This is necessary because the full-detail
polygons are too large to send to Supabase in a single request.
"""

import json
from pathlib import Path

def simplify_coordinates(coords, tolerance=0.1):
    """
    Simplify a coordinate array using Douglas-Peucker algorithm (basic implementation).
    
    Args:
        coords: List of [lon, lat] coordinate pairs
        tolerance: Simplification tolerance (larger = more simplification)
    
    Returns:
        Simplified list of coordinates
    """
    if len(coords) <= 2:
        return coords
    
    # Keep every Nth point for simple decimation (quick and dirty simplification)
    # For production, use a proper library like shapely
    step = max(1, len(coords) // 50)  # Target ~50 points max
    
    simplified = []
    for i in range(0, len(coords), step):
        simplified.append(coords[i])
    
    # Always include the last point
    if simplified[-1] != coords[-1]:
        simplified.append(coords[-1])
    
    return simplified

def simplify_geometry(geometry):
    """Simplify a GeoJSON geometry."""
    if geometry['type'] == 'Polygon':
        # Simplify each ring in the polygon
        simplified_coords = []
        for ring in geometry['coordinates']:
            simplified_ring = simplify_coordinates(ring)
            simplified_coords.append(simplified_ring)
        
        return {
            'type': 'Polygon',
            'coordinates': simplified_coords
        }
    
    elif geometry['type'] == 'MultiPolygon':
        # Simplify each polygon in the multipolygon
        simplified_coords = []
        for polygon in geometry['coordinates']:
            simplified_polygon = []
            for ring in polygon:
                simplified_ring = simplify_coordinates(ring)
                simplified_polygon.append(simplified_ring)
            simplified_coords.append(simplified_polygon)
        
        return {
            'type': 'MultiPolygon',
            'coordinates': simplified_coords
        }
    
    return geometry

def simplify_geojson_file():
    """Simplify the tribal states GeoJSON file."""
    
    input_file = Path(__file__).parent.parent / "data" / "tribal_states.geojson"
    output_file = Path(__file__).parent.parent / "data" / "tribal_states_simplified.geojson"
    
    if not input_file.exists():
        print(f"Error: {input_file} not found! Run extract_states.py first.")
        return
    
    print(f"Reading: {input_file}")
    
    with open(input_file, 'r') as f:
        data = json.load(f)
    
    print(f"Original features: {len(data['features'])}")
    
    # Simplify each feature's geometry
    for feature in data['features']:
        original_name = feature['properties'].get('original_name', '')
        geometry = feature['geometry']
        
        # Count original coordinates
        orig_count = 0
        if geometry['type'] == 'Polygon':
            for ring in geometry['coordinates']:
                orig_count += len(ring)
        elif geometry['type'] == 'MultiPolygon':
            for polygon in geometry['coordinates']:
                for ring in polygon:
                    orig_count += len(ring)
        
        # Simplify the geometry
        simplified_geometry = simplify_geometry(geometry)
        feature['geometry'] = simplified_geometry
        
        # Count simplified coordinates
        simp_count = 0
        if simplified_geometry['type'] == 'Polygon':
            for ring in simplified_geometry['coordinates']:
                simp_count += len(ring)
        elif simplified_geometry['type'] == 'MultiPolygon':
            for polygon in simplified_geometry['coordinates']:
                for ring in polygon:
                    simp_count += len(ring)
        
        reduction = ((orig_count - simp_count) / orig_count * 100) if orig_count > 0 else 0
        print(f"  ✓ {original_name}: {orig_count} → {simp_count} points ({reduction:.1f}% reduction)")
    
    # Save simplified version
    with open(output_file, 'w') as f:
        json.dump(data, f, indent=2)
    
    print(f"\n✅ Simplified GeoJSON saved to: {output_file}")
    
    # Also update the original file
    with open(input_file, 'w') as f:
        json.dump(data, f, indent=2)
    
    print(f"✅ Original file updated: {input_file}")

if __name__ == "__main__":
    simplify_geojson_file()
