"""
Health checks: per-endpoint and aggregate health status.
"""

from fastapi import APIRouter

from services.endpoint_manager import list_endpoints
from utils.health_checker import check_all_endpoints

router = APIRouter()


@router.get("/endpoints")
async def health_endpoints():
    """
    Return health status for all configured LLM endpoints.
    Each entry has endpoint id and health result (healthy, status_code, error).
    """
    endpoints = list_endpoints()
    if not endpoints:
        return {"endpoints": {}, "message": "No endpoints configured"}
    status = await check_all_endpoints(endpoints)
    return {"endpoints": status, "message": "OK"}
