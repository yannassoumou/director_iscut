"""
Auto-discover the model name for an endpoint.

Resolution order:
  1. Explicit ``model_name`` stored in the endpoint config.
  2. Cached result from a previous /v1/models probe.
  3. Live GET /v1/models → first model id found → stored in cache.
  4. Fall back to the endpoint ``id`` (last resort).

Cache TTL is 5 minutes so stale entries are refreshed automatically.
"""

import asyncio
import time
from typing import Any

import httpx

_CACHE: dict[str, tuple[str, float]] = {}   # url -> (model_name, timestamp)
_CACHE_TTL = 300.0                           # seconds
_PROBE_TIMEOUT = 5.0


def _models_url(base_url: str) -> str:
    base = base_url.rstrip("/")
    return f"{base}/models" if base.endswith("/v1") else f"{base}/v1/models"


def _cache_get(url: str) -> str | None:
    entry = _CACHE.get(url)
    if entry and (time.monotonic() - entry[1]) < _CACHE_TTL:
        return entry[0]
    return None


def _cache_set(url: str, model_name: str) -> None:
    _CACHE[url] = (model_name, time.monotonic())


async def resolve_model_name(endpoint: dict[str, Any]) -> str:
    """
    Return the model name to send in API requests for this endpoint.
    Uses explicit model_name config first, then auto-discovers via /v1/models.
    """
    # 1. Explicit config wins always
    explicit = endpoint.get("model_name")
    if explicit:
        return explicit

    url = endpoint.get("url", "")
    ep_id = endpoint.get("id", "default")

    # 2. Check in-memory cache
    cached = _cache_get(url)
    if cached:
        return cached

    # 3. Probe /v1/models
    try:
        async with httpx.AsyncClient(timeout=_PROBE_TIMEOUT) as client:
            resp = await client.get(_models_url(url))
            if resp.status_code < 400:
                data = resp.json() if resp.content else {}
                models: list[str] = []
                for item in (data.get("data") or []):
                    if isinstance(item, dict) and isinstance(item.get("id"), str):
                        models.append(item["id"])
                if models:
                    _cache_set(url, models[0])
                    return models[0]
    except Exception:
        pass

    # 4. Fall back to endpoint id
    return ep_id
