# main.py
import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from typing import List

from models.optimizer import GeneticOptimizer
from utils.geo_utils import filter_candidates_by_water
from utils.data_loader import load_weight_map, load_water_polygons

app = FastAPI(title="充电桩选址优化 API", version="2.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_credentials=True, allow_methods=["*"], allow_headers=["*"])

static_dir = os.path.join(os.path.dirname(__file__), "static")
app.mount("/static", StaticFiles(directory=static_dir), name="static")

WEIGHT_MAP = load_weight_map()

class DemandPointInput(BaseModel):
    lat: float
    lng: float
    category: str

class CandidateInput(BaseModel):
    id: int
    lat: float
    lng: float

class OptimizeRequest(BaseModel):
    city_name: str = "武汉"
    demand_points: List[DemandPointInput]
    candidates: List[CandidateInput]
    budget: float
    cost_per_station: float
    max_stations: int
    radius_km: float

class OptimizeResponse(BaseModel):
    selected_stations: List[int]
    coverage: float
    total_cost: float
    convergence: List[float]

@app.get("/health")
async def health():
    return {"status": "ok"}

@app.post("/api/optimize", response_model=OptimizeResponse)
async def optimize(request: OptimizeRequest):
    demand_points_with_weight = []
    for p in request.demand_points:
        demand = WEIGHT_MAP.get(p.category.lower(), WEIGHT_MAP.get("other", 3))
        demand_points_with_weight.append({"lat": p.lat, "lng": p.lng, "demand": demand})

    water_polygons = load_water_polygons(request.city_name)
    candidates_raw = [{"id": c.id, "lat": c.lat, "lng": c.lng} for c in request.candidates]
    valid_candidates = filter_candidates_by_water(candidates_raw, water_polygons)

    if not valid_candidates:
        return OptimizeResponse(selected_stations=[], coverage=0.0, total_cost=0.0, convergence=[])

    optimizer = GeneticOptimizer(
        demand_points=demand_points_with_weight,
        candidates=valid_candidates,
        budget=request.budget,
        cost_per_station=request.cost_per_station,
        max_stations=request.max_stations,
        radius_km=request.radius_km
    )
    best_solution, coverage, convergence = optimizer.run()
    selected_ids = [valid_candidates[idx]["id"] for idx in best_solution]
    total_cost = len(best_solution) * request.cost_per_station

    return OptimizeResponse(
        selected_stations=selected_ids,
        coverage=coverage,
        total_cost=total_cost,
        convergence=convergence
    )

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)