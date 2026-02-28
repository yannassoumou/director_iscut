"""
Core routing logic: select endpoint and forward requests to the appropriate LLM.
"""

from typing import Any

from config.loader import load_endpoints
from utils.routing import capability_for_task, get_endpoint_for_modality


def get_endpoints() -> list[dict[str, Any]]:
    """Return current list of configured endpoints."""
    return load_endpoints()


def resolve_endpoint(
    task: str,
    modality: str = "text",
    endpoint_id: str | None = None,
) -> dict[str, Any] | None:
    """
    Resolve which endpoint to use for the given task and modality.
    task: one of "chat", "embedding", "rerank"
    """
    endpoints = load_endpoints()
    capabilities = capability_for_task(task)
    return get_endpoint_for_modality(
        endpoints,
        modality=modality,
        capabilities=capabilities,
        endpoint_id=endpoint_id,
    )
