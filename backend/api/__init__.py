from fastapi import APIRouter

from .v1 import router as v1_router

api_router = APIRouter(prefix="/api", tags=["api"])
api_router.include_router(v1_router, prefix="/v1", tags=["v1"])

__all__ = ["api_router"]
