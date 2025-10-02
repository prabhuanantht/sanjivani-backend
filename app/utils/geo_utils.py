from typing import Dict, Any, List, Tuple
from shapely.geometry import Point, Polygon, shape
import json

def create_point_geometry(latitude: float, longitude: float) -> Dict[str, Any]:
    """
    Create a GeoJSON point geometry from latitude and longitude
    """
    return {
        "type": "Point",
        "coordinates": [longitude, latitude]
    }

def create_polygon_geometry(coordinates: List[Tuple[float, float]]) -> Dict[str, Any]:
    """
    Create a GeoJSON polygon geometry from a list of coordinate tuples (longitude, latitude)
    """
    # Ensure the polygon is closed (first and last points are the same)
    if coordinates[0] != coordinates[-1]:
        coordinates.append(coordinates[0])
        
    return {
        "type": "Polygon",
        "coordinates": [coordinates]
    }

def point_to_wkt(latitude: float, longitude: float) -> str:
    """
    Convert latitude and longitude to WKT (Well-Known Text) format for PostGIS
    """
    return f"POINT({longitude} {latitude})"

def polygon_to_wkt(coordinates: List[Tuple[float, float]]) -> str:
    """
    Convert a list of coordinate tuples to WKT polygon format for PostGIS
    """
    # Ensure the polygon is closed
    if coordinates[0] != coordinates[-1]:
        coordinates.append(coordinates[0])
        
    coord_str = ", ".join([f"{lon} {lat}" for lon, lat in coordinates])
    return f"POLYGON(({coord_str}))"

def geojson_to_wkt(geojson: Dict[str, Any]) -> str:
    """
    Convert GeoJSON to WKT format for PostGIS
    """
    geom = shape(geojson)
    return geom.wkt

def calculate_area(geojson: Dict[str, Any]) -> float:
    """
    Calculate area in square meters from a GeoJSON polygon
    """
    geom = shape(geojson)
    # Note: For more accurate calculations, you would use PostGIS functions directly
    return geom.area

def points_within_radius(center_lat: float, center_lon: float, radius_meters: float, points: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Filter points that are within a given radius of a center point
    """
    center = Point(center_lon, center_lat)
    result = []
    
    for point in points:
        coords = point.get("geometry", {}).get("coordinates", [])
        if len(coords) >= 2:
            pt = Point(coords[0], coords[1])
            # Simple distance calculation (not accurate for large distances)
            if center.distance(pt) * 111000 <= radius_meters:  # Rough conversion to meters
                result.append(point)
                
    return result