# utils/data_loader.py
import json
import os
import time
import requests
import shapely.geometry
from typing import List

def load_weight_map() -> dict:
    default_map = {
        "residential": 8, "commercial": 6, "office": 7,
        "transport": 9, "education": 5, "healthcare": 5,
        "fuel": 10, "parking": 10, "other": 3
    }
    weight_file = os.path.join(os.path.dirname(__file__), "..", "static", "weight_map.json")
    if os.path.exists(weight_file):
        with open(weight_file, "r", encoding="utf-8") as f:
            return json.load(f)
    return default_map

def fetch_water_data_from_osm(city_name: str) -> dict:
    query = f"""
    [out:json];
    area[name="{city_name}"]["admin_level"="5"](if: t["name:zh"] == "{city_name}");
    way["natural"="water"](area);
    (._;>;);
    out geom;
    """
    response = requests.post("https://overpass-api.de/api/interpreter", data={"data": query}, timeout=60)
    response.raise_for_status()
    osm_data = response.json()
    return _convert_osm_to_geojson(osm_data)

def _convert_osm_to_geojson(osm_data: dict) -> dict:
    features = []
    for elem in osm_data.get("elements", []):
        if elem.get("type") == "way" and "geometry" in elem:
            coords = [[pt["lon"], pt["lat"]] for pt in elem["geometry"]]
            if coords and coords[0] != coords[-1]:
                coords.append(coords[0])
            features.append({
                "type": "Feature",
                "properties": elem.get("tags", {}),
                "geometry": {"type": "Polygon", "coordinates": [coords]}
            })
    return {"type": "FeatureCollection", "features": features}

_WATER_CACHE = {}

def load_water_polygons(city_name: str) -> List[shapely.geometry.Polygon]:
    if city_name in _WATER_CACHE:
        return _WATER_CACHE[city_name]
    
    cache_dir = os.path.join(os.path.dirname(__file__), "..", "static", "water_data")
    os.makedirs(cache_dir, exist_ok=True)
    
    # 处理中文文件名问题：简单映射或使用拼音
    # 这里做一个简单映射，以后可扩展
    city_map = {"武汉": "wuhan", "北京": "beijing", "上海": "shanghai"}
    safe_name = city_map.get(city_name, city_name.lower().replace(" ", "_"))
    # 确保只含ASCII字符
    safe_name = "".join(c for c in safe_name if c.isalnum() or c == '_')
    if not safe_name:
        safe_name = "unknown"
    
    cache_file = os.path.join(cache_dir, f"{safe_name}_water.geojson")