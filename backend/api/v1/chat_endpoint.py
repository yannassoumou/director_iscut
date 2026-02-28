"""
Unified chat/completion endpoint: routes to the appropriate LLM by modality.
"""

from fastapi import APIRouter, HTTPException
import httpx

from models.request_models import ChatRequest
from models.response_models import ChatResponse
from services.llm_router import resolve_endpoint
from services.modality_handler import normalize_modality, validate_modality
from utils.model_resolver import resolve_model_name

router = APIRouter()

OPENAI_CHAT_PATH = "/v1/chat/completions"
DEFAULT_TIMEOUT = 60.0


def _build_message_content(request: ChatRequest) -> "str | list":
    """
    Build the OpenAI message content field.
    - Text-only: returns a plain string.
    - Image or video present: returns a list of content parts in OpenAI vision format.
    """
    parts: list = []
    if request.image_b64:
        mime = request.image_mime or "image/jpeg"
        parts.append({
            "type": "image_url",
            "image_url": {"url": f"data:{mime};base64,{request.image_b64}"},
        })
    if request.video_b64:
        # vLLM / some providers accept video as an image_url with video MIME
        mime = request.video_mime or "video/mp4"
        parts.append({
            "type": "image_url",
            "image_url": {"url": f"data:{mime};base64,{request.video_b64}"},
        })
    if request.message:
        parts.append({"type": "text", "text": request.message})

    if not parts:
        return ""
    if len(parts) == 1 and parts[0].get("type") == "text":
        return parts[0]["text"]
    return parts


@router.post("", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """
    Unified chat/completion endpoint that routes to the appropriate LLM.

    - Selects endpoint by requested modality (or endpoint_id).
    - Supports text; image/video/combined require an endpoint that supports them.
    - Returns generated response and model_used.
    """
    modality = normalize_modality(request.modality)
    if not validate_modality(modality):
        raise HTTPException(status_code=400, detail="Invalid modality")

    endpoint = resolve_endpoint(
        task="chat",
        modality=modality,
        endpoint_id=request.endpoint_id,
    )
    if not endpoint:
        raise HTTPException(
            status_code=503,
            detail="No endpoint available for chat with this modality",
        )

    url = endpoint.get("url", "").rstrip("/")
    target = f"{url}{OPENAI_CHAT_PATH}"
    model = await resolve_model_name(endpoint)
    payload = {
        "model": model,
        "messages": [{"role": "user", "content": _build_message_content(request)}],
        "stream": False,
    }

    try:
        async with httpx.AsyncClient(timeout=DEFAULT_TIMEOUT) as client:
            resp = await client.post(target, json=payload)
            resp.raise_for_status()
            data = resp.json()
    except httpx.HTTPStatusError as e:
        raise HTTPException(
            status_code=e.response.status_code,
            detail=e.response.text or "Chat endpoint error",
        )
    except Exception as e:
        raise HTTPException(status_code=503, detail=f"Endpoint unavailable: {e}")

    choices = data.get("choices") or []
    content = ""
    if choices and isinstance(choices[0], dict):
        msg = choices[0].get("message") or {}
        content = msg.get("content") or ""
    return ChatResponse(
        response=content,
        model_used=endpoint.get("id", "unknown"),
        modality=modality,
    )
