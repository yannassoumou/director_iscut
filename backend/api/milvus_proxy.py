"""
Transparent reverse proxy for the Milvus management UI (e.g. Attu).

Two proxy surfaces:
  /milvus-proxy/{path}   – HTML/JS/CSS assets for the embedded iframe
  /api/v1/{path}         – catch-all for any /api/v1/* path that FastAPI's
                           own router does not handle (Attu backend calls)

Register this router AFTER the main api_router so FastAPI matches the
real application routes first; only truly unknown paths fall through here.
"""

import re
from typing import Optional

import httpx
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import Response

from services.endpoint_manager import list_endpoints

router = APIRouter()

_PREFIX = "/milvus-proxy"

_STRIP_RESPONSE_HEADERS = {
    "x-frame-options",
    "content-security-policy",
    "content-security-policy-report-only",
    "cross-origin-opener-policy",
    "cross-origin-embedder-policy",
    "origin-agent-cluster",
    "transfer-encoding",
    "content-encoding",
    "content-length",
    "connection",
    "keep-alive",
}

_STRIP_REQUEST_HEADERS = {
    "host",
    "connection",
    "keep-alive",
    "transfer-encoding",
    "accept-encoding",
}


def _get_milvus_ui_url() -> str:
    for ep in list_endpoints():
        if "milvus" in (ep.get("tags") or []) and ep.get("ui_url"):
            return ep["ui_url"].rstrip("/")
    raise HTTPException(
        status_code=404,
        detail="No Milvus endpoint with a ui_url configured. "
               "Set ui_url on an endpoint tagged 'milvus'.",
    )


def _rewrite_html(body: bytes) -> bytes:
    """Inject <base> tag so all relative URLs in Attu resolve through the proxy."""
    base_tag = f'<base href="{_PREFIX}/">'.encode()
    head_match = re.search(rb"<head[^>]*>", body, re.IGNORECASE)
    if head_match:
        pos = head_match.end()
        return body[:pos] + base_tag + body[pos:]
    return body


async def _proxy_request(request: Request, upstream_url: str) -> Response:
    forward_headers = {
        k: v
        for k, v in request.headers.items()
        if k.lower() not in _STRIP_REQUEST_HEADERS
    }
    forward_headers["host"] = upstream_url.split("//")[-1].split("/")[0]

    body = await request.body()

    async with httpx.AsyncClient(follow_redirects=True, timeout=30.0) as client:
        upstream_resp = await client.request(
            method=request.method,
            url=upstream_url,
            headers=forward_headers,
            content=body if body else None,
        )

    resp_headers: dict[str, str] = {}
    for k, v in upstream_resp.headers.items():
        if k.lower() not in _STRIP_RESPONSE_HEADERS:
            resp_headers[k] = v

    content_type = upstream_resp.headers.get("content-type", "")
    content = upstream_resp.content

    if "html" in content_type.lower():
        content = _rewrite_html(content)

    return Response(
        content=content,
        status_code=upstream_resp.status_code,
        headers=resp_headers,
        media_type=content_type.split(";")[0].strip() or None,
    )


# ── UI proxy (/milvus-proxy/*) ────────────────────────────────────────────────

@router.api_route(
    "/milvus-proxy",
    methods=["GET", "POST", "PUT", "DELETE", "PATCH", "HEAD", "OPTIONS"],
    include_in_schema=False,
)
@router.api_route(
    "/milvus-proxy/{path:path}",
    methods=["GET", "POST", "PUT", "DELETE", "PATCH", "HEAD", "OPTIONS"],
    include_in_schema=False,
)
async def milvus_ui_proxy(request: Request, path: Optional[str] = ""):
    """Proxy the Milvus management UI assets (HTML / JS / CSS)."""
    upstream_base = _get_milvus_ui_url()
    upstream_url = f"{upstream_base}/{path}" if path else f"{upstream_base}/"
    if request.url.query:
        upstream_url += f"?{request.url.query}"
    return await _proxy_request(request, upstream_url)


# ── API catch-all (/api/v1/*) ─────────────────────────────────────────────────
# Attu's JS makes XHR calls to many absolute paths (/api/v1/users,
# /api/v1/databases, /api/v1/collections, /api/v1/milvus/*, …).
# This router is registered AFTER api_router, so FastAPI matches our real
# endpoints first; only paths that have no match fall through to here and
# are forwarded to the Attu backend.

@router.api_route(
    "/api/v1/{path:path}",
    methods=["GET", "POST", "PUT", "DELETE", "PATCH", "HEAD", "OPTIONS"],
    include_in_schema=False,
)
async def attu_api_catchall(request: Request, path: str):
    """Forward any unrecognised /api/v1/* request to the Attu backend."""
    upstream_base = _get_milvus_ui_url()
    upstream_url = f"{upstream_base}/api/v1/{path}"
    if request.url.query:
        upstream_url += f"?{request.url.query}"
    return await _proxy_request(request, upstream_url)
