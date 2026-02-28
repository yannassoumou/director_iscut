"""
Endpoint health monitoring: check if LLM endpoints are reachable and list models.
Uses GET /v1/models (or fallback health URL) to verify the endpoint actually responds.
Successful model discovery is written into the model_resolver cache so that subsequent
API calls don't need a second probe.
"""

import asyncio
from typing import Any

import httpx

DEFAULT_TIMEOUT = 10.0


def _models_url(base_url: str) -> str:
    """Return the OpenAI-compatible /v1/models URL for the given base URL."""
    base = base_url.rstrip("/")
    if base.endswith("/v1"):
        return f"{base}/models"
    return f"{base}/v1/models"


def _health_url_for_source(base_url: str, source: str) -> str:
    """Return the health/readiness URL for a given source type (fallback)."""
    base = base_url.rstrip("/")
    if source == "openai":
        return f"{base}/models" if base.endswith("/v1") else f"{base}/v1/models"
    if source in ("vllm", "llama_cpp"):
        return f"{base}/health"
    if source == "milvus":
        return f"{base}/healthz"
    return base


def _parse_models_response(data: dict[str, Any]) -> list[str]:
    """Extract model ids from OpenAI-style /v1/models response."""
    models: list[str] = []
    raw = data.get("data") if isinstance(data.get("data"), list) else []
    for item in raw:
        if isinstance(item, dict) and isinstance(item.get("id"), str):
            models.append(item["id"])
    return models


async def _check_milvus_health(url: str, timeout: float) -> dict[str, Any]:
    """Health check for Milvus vector database via GET /healthz."""
    health_url = f"{url.rstrip('/')}/healthz"
    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            resp = await client.get(health_url)
        healthy = resp.status_code < 400
        return {
            "healthy": healthy,
            "status_code": resp.status_code,
            "error": None if healthy else f"/healthz returned HTTP {resp.status_code}",
            "models": [],
            "check_url": health_url,
        }
    except httpx.RequestError as e:
        return {"healthy": False, "status_code": None, "error": str(e), "models": [], "check_url": health_url}
    except Exception as e:
        return {"healthy": False, "status_code": None, "error": str(e), "models": [], "check_url": health_url}


async def check_endpoint_health(
    url: str,
    source: str,
    timeout: float = DEFAULT_TIMEOUT,
) -> dict[str, Any]:
    """
    Perform a health check on an LLM endpoint.
    For Milvus endpoints, uses GET /healthz instead of /v1/models.
    For LLM endpoints, tries GET /v1/models first to verify the API responds and list
    available models; falls back to source-specific health URL if /v1/models is not supported.
    Returns dict with keys: healthy (bool), status_code (int|None), error (str|None),
    models (list[str] when available).
    """
    if source == "milvus":
        return await _check_milvus_health(url, timeout)

    models_url = _models_url(url)
    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            resp = await client.get(models_url)
    except httpx.RequestError as e:
        # Network-level failure (refused, timeout, DNS) — try source-specific /health
        # as a basic reachability probe before giving up.
        health_url = _health_url_for_source(url, source)
        if health_url == models_url:
            return {"healthy": False, "status_code": None, "error": str(e), "models": []}
        try:
            async with httpx.AsyncClient(timeout=timeout) as client:
                hr = await client.get(health_url)
                return {
                    "healthy": hr.status_code < 400,
                    "status_code": hr.status_code,
                    "error": None if hr.is_success else f"HTTP {hr.status_code}",
                    "models": [],
                    "check_url": health_url,
                }
        except Exception:
            return {"healthy": False, "status_code": None, "error": str(e), "models": []}
    except Exception as e:
        return {"healthy": False, "status_code": None, "error": str(e), "models": []}

    # Server responded — evaluate purely on that HTTP response.
    # Do NOT fall back to /health: a 4xx here means the server is reachable but
    # is not a valid LLM endpoint (e.g. the URL points at a different service).
    if resp.status_code >= 400:
        return {
            "healthy": False,
            "status_code": resp.status_code,
            "error": f"/v1/models returned HTTP {resp.status_code} — not a valid LLM endpoint",
            "models": [],
            "check_url": models_url,
        }

    data = resp.json() if resp.content else {}
    models = _parse_models_response(data) if isinstance(data, dict) else []

    # Warm the model_resolver cache so the first real API call is free
    if models:
        from utils.model_resolver import _cache_set  # local import avoids circular deps
        _cache_set(url, models[0])

    return {
        "healthy": True,
        "status_code": resp.status_code,
        "error": None,
        "models": models,
        "check_url": models_url,
    }


async def check_all_endpoints(
    endpoints: list[dict[str, Any]],
    timeout: float = DEFAULT_TIMEOUT,
) -> dict[str, dict[str, Any]]:
    """
    Check health of all endpoints concurrently.
    Returns dict mapping endpoint id -> health result.
    """
    async def one(ep: dict[str, Any]) -> tuple[str, dict[str, Any]]:
        ep_id = ep.get("id", "")
        url = ep.get("url", "")
        source = ep.get("source", "")
        result = await check_endpoint_health(url, source, timeout)
        return (ep_id, result)

    results = await asyncio.gather(*[one(ep) for ep in endpoints])
    return dict(results)
