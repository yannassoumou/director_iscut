"""
Reranking endpoint: routes to the appropriate reranker by modality.

Supports two backend API styles:
- vLLM pooling  → POST /v1/score   (ScoreMultiModalParam format)
- Standard APIs → POST /v1/rerank  (cross-encoder format, text-only)

Multi-modal documents (text, image_url, image_b64, or combined) are translated
into OpenAI vision-style content-part lists, matching the ScoreMultiModalParam
structure used by vLLM's offline llm.score() and its HTTP equivalent.
"""

from typing import Any, Union
from fastapi import APIRouter, HTTPException
import httpx

from models.request_models import RerankDocument, RerankRequest
from models.response_models import RerankResponse
from services.llm_router import resolve_endpoint
from services.modality_handler import normalize_modality, validate_modality
from utils.model_resolver import resolve_model_name

router = APIRouter()

SCORE_PATH = "/score"       # vLLM pooling runner (moved from /v1/score)
RERANK_PATH = "/v1/rerank"  # standard cross-encoder APIs
DEFAULT_TIMEOUT = 120.0


def _doc_to_score_param(doc: Union[str, RerankDocument]) -> Any:
    """
    Convert a document to a ScoreMultiModalParam dict (vLLM format).

    Plain strings become {"content": [{"type": "text", "text": "..."}]}.
    RerankDocument objects build content parts from whichever fields are set,
    mirroring the format_document_to_score_param helper in offline scripts.
    """
    if isinstance(doc, str):
        return {"content": [{"type": "text", "text": doc}]}

    content: list[dict[str, Any]] = []

    if doc.text:
        content.append({"type": "text", "text": doc.text})

    if doc.image_url:
        content.append({"type": "image_url", "image_url": {"url": doc.image_url}})
    elif doc.image_b64:
        mime = doc.image_mime or "image/jpeg"
        url = f"data:{mime};base64,{doc.image_b64}"
        content.append({"type": "image_url", "image_url": {"url": url}})

    if not content:
        content.append({"type": "text", "text": ""})

    return {"content": content}


def _doc_to_text(doc: Union[str, RerankDocument]) -> str:
    """Extract text representation for standard (text-only) rerank APIs."""
    if isinstance(doc, str):
        return doc
    return doc.text or ""


def _is_multimodal(documents: list[Union[str, RerankDocument]]) -> bool:
    """Return True if any document carries image content."""
    for doc in documents:
        if isinstance(doc, RerankDocument) and (doc.image_url or doc.image_b64):
            return True
    return False


@router.post("", response_model=RerankResponse)
async def rerank(request: RerankRequest):
    """
    Rerank documents by relevance to the query.

    - For vLLM endpoints: uses POST /v1/score with ScoreMultiModalParam format,
      supporting text, image_url, image_b64, or combined documents.
    - For other endpoints: falls back to POST /v1/rerank with text-only documents.
    - Modality is auto-detected from document content when not specified.
    """
    has_images = _is_multimodal(request.documents)
    raw_modality = request.modality or ("combined" if has_images else "text")
    modality = normalize_modality(raw_modality)
    if not validate_modality(modality):
        raise HTTPException(status_code=400, detail="Invalid modality")

    endpoint = resolve_endpoint(
        task="rerank",
        modality=modality,
        endpoint_id=request.endpoint_id,
    )
    if not endpoint:
        raise HTTPException(
            status_code=503,
            detail="No endpoint available for reranking with this modality",
        )

    source = endpoint.get("source", "openai")
    url = endpoint.get("url", "").rstrip("/")
    model = await resolve_model_name(endpoint)

    if source == "vllm":
        results = await _score_vllm(url, model, request.query, request.documents)
    else:
        results = await _rerank_standard(url, model, request.query, request.documents)

    return RerankResponse(results=results, model_used=endpoint.get("id", "unknown"))


async def _score_vllm(
    base_url: str,
    model: str,
    query: str,
    documents: list[Union[str, RerankDocument]],
) -> list[dict[str, Any]]:
    """
    Call vLLM's /score endpoint with plain-string documents.
    vLLM does not support the multimodal content-dict format for scoring.
    """
    target = f"{base_url}{SCORE_PATH}"
    text_2 = [_doc_to_text(doc) for doc in documents]
    payload = {"model": model, "text_1": query, "text_2": text_2}

    try:
        async with httpx.AsyncClient(timeout=DEFAULT_TIMEOUT) as client:
            resp = await client.post(target, json=payload)
            resp.raise_for_status()
            data = resp.json()
    except httpx.HTTPStatusError as e:
        raise HTTPException(
            status_code=e.response.status_code,
            detail=e.response.text or "vLLM score endpoint error",
        )
    except Exception as e:
        raise HTTPException(status_code=503, detail=f"vLLM endpoint unavailable: {e}")

    # vLLM /v1/score returns {"data": [{"score": float, ...}, ...]}
    raw = data.get("data") or []
    results: list[dict[str, Any]] = []
    for i, item in enumerate(raw):
        score = item.get("score", 0.0) if isinstance(item, dict) else 0.0
        doc = documents[i] if i < len(documents) else None
        doc_repr = doc if isinstance(doc, str) else (doc.model_dump() if doc else "")
        results.append({"document": doc_repr, "score": score})
    return results


async def _rerank_standard(
    base_url: str,
    model: str,
    query: str,
    documents: list[Union[str, RerankDocument]],
) -> list[dict[str, Any]]:
    """
    Call a standard cross-encoder /v1/rerank endpoint (text-only).
    Multi-modal documents are silently reduced to their text field.
    """
    target = f"{base_url}{RERANK_PATH}"
    text_docs = [_doc_to_text(doc) for doc in documents]
    payload = {"query": query, "documents": text_docs, "model": model}

    try:
        async with httpx.AsyncClient(timeout=DEFAULT_TIMEOUT) as client:
            resp = await client.post(target, json=payload)
            resp.raise_for_status()
            data = resp.json()
    except httpx.HTTPStatusError as e:
        raise HTTPException(
            status_code=e.response.status_code,
            detail=e.response.text or "Rerank endpoint error",
        )
    except Exception as e:
        raise HTTPException(status_code=503, detail=f"Endpoint unavailable: {e}")

    raw = data.get("results") or data.get("data") or []
    results: list[dict[str, Any]] = []
    for i, item in enumerate(raw):
        if isinstance(item, dict):
            score = item.get("score") or item.get("relevance_score") or 0.0
            doc = item.get("document") or item.get("text")
            if doc is None and i < len(documents):
                doc = documents[i] if isinstance(documents[i], str) else documents[i].model_dump()
            results.append({"document": doc, "score": score})
        else:
            fallback = documents[i] if i < len(documents) else ""
            results.append({"document": fallback if isinstance(fallback, str) else fallback.model_dump(), "score": 0.0})
    return results
