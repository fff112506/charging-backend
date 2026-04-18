# utils/geo_utils.py
import math
import shapely.geometry
from typing import List

def haversine(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    R = 6371
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    delta_phi = math.radians(lat2 - lat1)
    delta_lambda = math.radians(lng2 - lng1)
    a = math.sin(delta_phi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(delta_lambda / 2) ** 2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return R * c

def filter_candidates_by_water(candidates: List[dict], water_polygons: List[shapely.geometry.Polygon]) -> List[dict]:
    if not water_polygons:
        return candidates
    valid = []
    for c in candidates:
        point = shapely.geometry.Point(c['lng'], c['lat'])
        if not any(poly.contains(point) for poly in water_polygons):
            valid.append(c)
    return valid