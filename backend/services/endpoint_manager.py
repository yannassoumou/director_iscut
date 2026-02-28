"""
Endpoint CRUD operations: list, create, update, delete endpoints; persist to YAML.
"""

from typing import Any

from config.loader import load_endpoints, save_endpoints


def list_endpoints() -> list[dict[str, Any]]:
    """Return all configured endpoints (flat list with source)."""
    return load_endpoints()


def get_endpoint_by_id(endpoint_id: str) -> dict[str, Any] | None:
    """Return a single endpoint by id, or None."""
    for ep in load_endpoints():
        if ep.get("id") == endpoint_id:
            return ep
    return None


def _group_by_source(endpoints: list[dict[str, Any]]) -> dict[str, list[dict[str, Any]]]:
    """Group endpoints by source for saving."""
    out: dict[str, list[dict[str, Any]]] = {}
    for ep in endpoints:
        source = ep.get("source", "openai")
        out.setdefault(source, []).append(ep)
    return out


def create_endpoint(
    endpoint_id: str,
    url: str,
    capabilities: list[str],
    modalities: list[str],
    source: str = "openai",
    model_name: str | None = None,
    tags: list[str] | None = None,
    ui_url: str | None = None,
) -> dict[str, Any]:
    """Add a new endpoint. Raises ValueError if id already exists."""
    endpoints = load_endpoints()
    if any(ep.get("id") == endpoint_id for ep in endpoints):
        raise ValueError(f"Endpoint id already exists: {endpoint_id}")
    new_ep: dict[str, Any] = {
        "id": endpoint_id,
        "url": url.rstrip("/"),
        "capabilities": capabilities,
        "modalities": modalities or ["text"],
        "source": source,
    }
    if model_name:
        new_ep["model_name"] = model_name
    if tags:
        new_ep["tags"] = tags
    if ui_url:
        new_ep["ui_url"] = ui_url.rstrip("/")
    endpoints.append(new_ep)
    save_endpoints(_group_by_source(endpoints))
    return new_ep


def update_endpoint(
    endpoint_id: str,
    url: str | None = None,
    capabilities: list[str] | None = None,
    modalities: list[str] | None = None,
    source: str | None = None,
    model_name: str | None = None,
    tags: list[str] | None = None,
    ui_url: str | None = None,
) -> dict[str, Any] | None:
    """Update an existing endpoint by id. Returns updated endpoint or None if not found."""
    endpoints = load_endpoints()
    for ep in endpoints:
        if ep.get("id") != endpoint_id:
            continue
        if url is not None:
            ep["url"] = url.rstrip("/")
        if capabilities is not None:
            ep["capabilities"] = capabilities
        if modalities is not None:
            ep["modalities"] = modalities or ["text"]
        if source is not None:
            ep["source"] = source
        # Allow clearing model_name by passing empty string
        if model_name is not None:
            ep["model_name"] = model_name or None
        # Allow clearing tags by passing empty list
        if tags is not None:
            ep["tags"] = tags
        if ui_url is not None:
            ep["ui_url"] = ui_url.rstrip("/") if ui_url else None
        save_endpoints(_group_by_source(endpoints))
        return ep
    return None


def delete_endpoint(endpoint_id: str) -> bool:
    """Remove an endpoint by id. Returns True if removed, False if not found."""
    endpoints = load_endpoints()
    new_list = [ep for ep in endpoints if ep.get("id") != endpoint_id]
    if len(new_list) == len(endpoints):
        return False
    save_endpoints(_group_by_source(new_list))
    return True
