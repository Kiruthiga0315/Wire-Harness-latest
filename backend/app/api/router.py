from fastapi import APIRouter

from app.api.routes import checkpoints, engineering, evidence, health, images, models

api_router = APIRouter(prefix="/api")
api_router.include_router(health.router)
api_router.include_router(images.router)
api_router.include_router(engineering.router)
api_router.include_router(checkpoints.router)
api_router.include_router(evidence.router)
api_router.include_router(models.router)
