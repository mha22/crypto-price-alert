from fastapi import APIRouter

from app.api import health, prices

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(prices.router, prefix="/api/v1")
