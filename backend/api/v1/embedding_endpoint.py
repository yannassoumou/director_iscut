"""
Embedding endpoint: routes to the appropriate embedding model by modality.

Text-only inputs use the OpenAI-compatible /v1/embeddings endpoint.
Multimodal inputs (image + optional text) use vLLM's /pooling endpoint with
chat-messages format, which is the only path that accepts image_url content parts.
"""

import asyncio
import logging
from typing import Any

from fastapi import APIRouter, HTTPException
import httpx

logger = logging.getLogger(__name__)

from models.request_models import EmbeddingInput, EmbeddingRequest
from models.response_models import EmbeddingResponse
from services.llm_router import resolve_endpoint
from services.modality_handler import normalize_modality, validate_modality
from utils.model_resolver import resolve_model_name

router = APIRouter()

OPENAI_EMBEDDING_PATH = "/v1/embeddings"
VLLM_POOLING_PATH = "/pooling"
DEFAULT_TIMEOUT = 60.0


def _build_multimodal_message(item: EmbeddingInput) -> dict:
    """Build a single OpenAI-style user message dict for one multimodal item."""
    content: list[dict[str, Any]] = []

    if item.image_b64:
        mime = item.image_mime or "image/jpeg"
        content.append({
            "type": "image_url",
            "image_url": {"url": f"data:{mime};base64,{item.image_b64}"},
        })
    elif item.image_url:
        content.append({
            "type": "image_url",
            "image_url": {"url": item.image_url},
        })

    if item.text:
        content.append({"type": "text", "text": item.text})

    if not content:
        content.append({"type": "text", "text": ""})

    return {"role": "user", "content": content}


def _unwrap_vector(raw: Any) -> list[list[float]]:
    """
    Normalise a raw embedding value to a list of float vectors.

    Handles:
      - list[float]            → [[...]]
      - list[list[float]]      → [[...], [...], ...]  (batch)
      - str (base64 float32 LE) → [[...]]
    """
    if isinstance(raw, str):
        import base64
        import struct
        raw_bytes = base64.b64decode(raw)
        n = len(raw_bytes) // 4
        raw = list(struct.unpack(f"{n}f", raw_bytes))

    if not isinstance(raw, list) or not raw:
        return []

    if isinstance(raw[0], list):
        return raw          # already list[list[float]]
    return [raw]            # flat vector → wrap


def _pool_token_vectors(vecs: list[list[float]]) -> list[float]:
    """
    Reduce a list of per-token vectors to a single pooled embedding.

    Qwen3-VL-Embedding (and most LLM-based embedding models) use the last
    token (EOS) as the pooled representation.  When vLLM returns per-token
    hidden states instead of pre-pooled output, we replicate that strategy.
    """
    return vecs[-1]


def _extract_embeddings(data: dict) -> list[list[float]]:
    """
    Parse embedding vectors from a /v1/embeddings or /pooling response.

    vLLM uses two different keys depending on the endpoint:
      /v1/embeddings  → data[i].embedding  (list[float] or base64 str)
      /pooling        → data[i].data       (list[list[float]])

    The /pooling endpoint may return per-token hidden states for multimodal
    inputs instead of a single pooled vector.  In that case we pool with the
    last-token (EOS) strategy to obtain one vector per input item.
    """
    embeddings: list[list[float]] = []

    for item in data.get("data") or []:
        if not isinstance(item, dict):
            continue

        # /v1/embeddings style: flat vector or base64 string
        if "embedding" in item:
            vecs = _unwrap_vector(item["embedding"])
            if vecs:
                embeddings.append(_pool_token_vectors(vecs) if len(vecs) > 1 else vecs[0])

        # /pooling style: vLLM stores vectors under nested "data" key
        elif "data" in item:
            raw = item["data"]
            if not isinstance(raw, list) or not raw:
                continue
            # raw is list[list[float]] — each inner list is one token vector.
            # One item → one pooled embedding (last-token / EOS strategy).
            vecs = [v for v in raw if isinstance(v, list)]
            if vecs:
                embeddings.append(_pool_token_vectors(vecs) if len(vecs) > 1 else vecs[0])

    # Fallback: top-level "embedding" key (rare older builds)
    if not embeddings and "embedding" in data:
        vecs = _unwrap_vector(data["embedding"])
        if vecs:
            embeddings.append(_pool_token_vectors(vecs) if len(vecs) > 1 else vecs[0])

    if not embeddings:
        logger.warning("Could not extract embeddings from response: %s", data)

    return embeddings


async def _embed_text(
    url: str,
    model: str,
    texts: list[str],
) -> list[list[float]]:
    """
    Send plain-text inputs to /v1/embeddings.
    Accepts a list; sends as a single string when there is only one item.
    """
    target = f"{url}{OPENAI_EMBEDDING_PATH}"
    payload = {
        "model": model,
        "input": texts[0] if len(texts) == 1 else texts,
        "encoding_format": "float",
    }
    async with httpx.AsyncClient(timeout=DEFAULT_TIMEOUT) as client:
        resp = await client.post(target, json=payload)
        resp.raise_for_status()
        return _extract_embeddings(resp.json())


async def _embed_multimodal(
    url: str,
    model: str,
    items: list[EmbeddingInput],
) -> list[list[float]]:
    """
    Send multimodal inputs to vLLM's /pooling endpoint using messages format.

    vLLM's /v1/embeddings only accepts plain text in its `input` field.
    The /pooling endpoint accepts the chat-messages format that carries
    image_url content parts, making it the correct path for vision embeddings.

    All items in the batch are sent concurrently (one request per item)
    using a single shared HTTP client to avoid repeated TCP handshakes.
    """
    target = f"{url}{VLLM_POOLING_PATH}"

    async def _embed_one(client: httpx.AsyncClient, item: EmbeddingInput) -> list[list[float]]:
        payload = {
            "model": model,
            "messages": [_build_multimodal_message(item)],
            "encoding_format": "float",
        }
        resp = await client.post(target, json=payload)
        resp.raise_for_status()
        resp_data = resp.json()
        data_items = resp_data.get("data") or []
        data_summary = [
            {k: (len(v) if isinstance(v, list) else type(v).__name__)
             for k, v in di.items()}
            for di in data_items
            if isinstance(di, dict)
        ]
        logger.info(
            "Pooling response keys=%s data_items=%s",
            list(resp_data.keys()),
            data_summary,
        )
        parsed = _extract_embeddings(resp_data)
        if not parsed:
            logger.warning(
                "Empty embeddings extracted from pooling response keys=%s",
                list(resp_data.keys()),
            )
        return parsed

    async with httpx.AsyncClient(timeout=DEFAULT_TIMEOUT) as client:
        results = await asyncio.gather(*[_embed_one(client, item) for item in items])

    embeddings: list[list[float]] = []
    for r in results:
        embeddings.extend(r)
    return embeddings


@router.post("", response_model=EmbeddingResponse)
async def embedding(request: EmbeddingRequest):
    """
    Generate embeddings for the given inputs.

    - Text-only: pass `texts` (list of strings) → routed to /v1/embeddings.
    - Multi-modal: pass `inputs` (list of EmbeddingInput with image and/or text)
      → routed to /pooling with chat-messages format.
    """
    modality = normalize_modality(request.modality)
    if not validate_modality(modality):
        raise HTTPException(status_code=400, detail="Invalid modality")

    endpoint = resolve_endpoint(
        task="embedding",
        modality=modality,
        endpoint_id=request.endpoint_id,
    )
    if not endpoint:
        raise HTTPException(
            status_code=503,
            detail="No endpoint available for embedding with this modality",
        )

    url = endpoint.get("url", "").rstrip("/")
    model = await resolve_model_name(endpoint)

    has_multimodal = bool(request.inputs) and any(
        item.image_b64 or item.image_url for item in request.inputs  # type: ignore[union-attr]
    )

    try:
        if has_multimodal:
            embeddings = await _embed_multimodal(url, model, request.inputs)  # type: ignore[arg-type]
        else:
            texts: list[str] = (
                [item.text or "" for item in request.inputs]
                if request.inputs
                else request.texts
            )
            embeddings = await _embed_text(url, model, texts)
    except httpx.HTTPStatusError as e:
        raise HTTPException(
            status_code=e.response.status_code,
            detail=e.response.text or "Embedding endpoint error",
        )
    except Exception as e:
        raise HTTPException(status_code=503, detail=f"Endpoint unavailable: {e}")

    if not embeddings:
        raise HTTPException(
            status_code=502,
            detail=(
                "Embedding endpoint returned a successful response but no "
                "embedding vectors could be parsed. Check backend logs for "
                "the raw response shape."
            ),
        )

    return EmbeddingResponse(
        embeddings=embeddings,
        model_used=endpoint.get("id", "unknown"),
        modality=modality,
    )
