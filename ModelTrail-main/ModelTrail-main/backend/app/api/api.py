from fastapi import APIRouter
from backend.app.api.endpoints import health, datasets, experiments, dashboard, models

api_router = APIRouter()
api_router.include_router(health.router, tags=["health"])
api_router.include_router(datasets.router, prefix="/datasets", tags=["datasets"])
api_router.include_router(experiments.router, prefix="/experiments", tags=["experiments"])
api_router.include_router(dashboard.router, prefix="/dashboard", tags=["dashboard"])
api_router.include_router(models.router, prefix="/models", tags=["models"])

