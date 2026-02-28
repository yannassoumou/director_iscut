"""
Endpoint management API: list, create, update, delete LLM endpoints (persisted to YAML).
"""

from fastapi import APIRouter, HTTPException

from models.request_models import EndpointCreate, EndpointUpdate
from services.endpoint_manager import (
    create_endpoint,
    delete_endpoint,
    get_endpoint_by_id,
    list_endpoints,
    update_endpoint,
)

router = APIRouter()


@router.get("")
async def get_endpoints_list():
    """List all configured LLM endpoints."""
    return {"endpoints": list_endpoints()}


@router.get("/{endpoint_id}")
async def get_endpoint(endpoint_id: str):
    """Get a single endpoint by id."""
    ep = get_endpoint_by_id(endpoint_id)
    if not ep:
        raise HTTPException(status_code=404, detail="Endpoint not found")
    return ep


@router.post("")
async def create_endpoint_route(body: EndpointCreate):
    """Create a new LLM endpoint."""
    try:
        ep = create_endpoint(
            endpoint_id=body.id,
            url=body.url,
            capabilities=body.capabilities,
            modalities=body.modalities or ["text"],
            source=body.source or "openai",
            model_name=body.model_name or None,
            tags=body.tags or [],
            ui_url=body.ui_url or None,
        )
        return ep
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.put("/{endpoint_id}")
async def update_endpoint_route(endpoint_id: str, body: EndpointUpdate):
    """Update an existing endpoint."""
    ep = update_endpoint(
        endpoint_id=endpoint_id,
        url=body.url,
        capabilities=body.capabilities,
        modalities=body.modalities,
        source=body.source,
        model_name=body.model_name,
        tags=body.tags,
        ui_url=body.ui_url,
    )
    if not ep:
        raise HTTPException(status_code=404, detail="Endpoint not found")
    return ep


@router.delete("/{endpoint_id}")
async def delete_endpoint_route(endpoint_id: str):
    """Delete an endpoint by id."""
    if not delete_endpoint(endpoint_id):
        raise HTTPException(status_code=404, detail="Endpoint not found")
    return {"message": "deleted"}
