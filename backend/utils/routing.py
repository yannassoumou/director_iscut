"""
Routing utilities: select LLM endpoint by modality and capability.
"""

from typing import Any


def get_endpoint_for_modality(
    endpoints: list[dict[str, Any]],
    modality: str,
    capabilities: list[str],
    endpoint_id: str | None = None,
) -> dict[str, Any] | None:
    """
    Find an endpoint that supports the requested modality and at least one capability.

    - If endpoint_id is given, that endpoint is used if it supports the modality and capability.
    - Otherwise, the first endpoint that supports modality and capability is returned.

    Returns None if no suitable endpoint is found.
    """
    norm_modality = (modality or "text").strip().lower()
    if norm_modality == "combined":
        norm_modality = "text"  # treat combined as text for routing; handler may refine

    for ep in endpoints:
        ep_caps = ep.get("capabilities") or []
        ep_mods = [m.strip().lower() for m in (ep.get("modalities") or ["text"])]
        if norm_modality not in ep_mods:
            continue
        if not any(c in ep_caps for c in capabilities):
            continue
        if endpoint_id is not None and ep.get("id") != endpoint_id:
            continue
        return ep
    return None


def capability_for_task(task: str) -> list[str]:
    """Map API task to required capability names."""
    task_map = {
        "chat": ["chat"],
        "embedding": ["embedding"],
        "rerank": ["reranking"],
    }
    return task_map.get(task, [])
