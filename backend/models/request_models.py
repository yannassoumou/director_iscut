from typing import Optional, List, Union
from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    message: Optional[str] = Field(default="", description="User input message")
    modality: Optional[str] = "text"
    endpoint_id: Optional[str] = None
    stream: Optional[bool] = False
    # Base64-encoded media for multimodal inputs (data URI without the prefix, e.g. pure base64)
    image_b64: Optional[str] = Field(default=None, description="Base64-encoded image (JPEG/PNG/GIF/WEBP)")
    image_mime: Optional[str] = Field(default="image/jpeg", description="MIME type of the image")
    video_b64: Optional[str] = Field(default=None, description="Base64-encoded video frames (JPEG)")
    video_mime: Optional[str] = Field(default="video/mp4", description="MIME type of the video")


class EmbeddingInput(BaseModel):
    """A single embedding input item — text, image, or both."""
    text: Optional[str] = Field(default=None, description="Text to embed")
    image_b64: Optional[str] = Field(default=None, description="Base64-encoded image (no data URI prefix)")
    image_mime: Optional[str] = Field(default="image/jpeg", description="MIME type of the image")
    image_url: Optional[str] = Field(default=None, description="Public URL of an image (alternative to b64)")


class EmbeddingRequest(BaseModel):
    # Legacy text-only field kept for backward compatibility
    texts: List[str] = Field(default=[], description="List of plain texts to embed (text-only)")
    # Multi-modal items; when provided, takes precedence over texts
    inputs: Optional[List[EmbeddingInput]] = Field(
        default=None,
        description="Multi-modal embedding inputs (text and/or image per item)",
    )
    modality: Optional[str] = "text"
    endpoint_id: Optional[str] = None

class RerankDocument(BaseModel):
    """A single rerank document — text, image URL, base64 image, or any combination."""
    text: Optional[str] = Field(default=None, description="Document text")
    image_url: Optional[str] = Field(default=None, description="Public URL of an image")
    image_b64: Optional[str] = Field(default=None, description="Base64-encoded image (no data URI prefix)")
    image_mime: Optional[str] = Field(default="image/jpeg", description="MIME type of the image")


class RerankRequest(BaseModel):
    query: str = Field(..., description="Search query (text)")
    # Accept plain strings (text-only, legacy) or multi-modal RerankDocument objects
    documents: List[Union[str, RerankDocument]] = Field(
        ..., description="Documents to rerank — plain strings or multi-modal RerankDocument objects"
    )
    modality: Optional[str] = Field(default="text", description="text, image, or combined")
    endpoint_id: Optional[str] = None


class EndpointCreate(BaseModel):
    id: str = Field(..., description="Unique endpoint identifier")
    url: str = Field(..., description="Base URL of the LLM endpoint")
    capabilities: List[str] = Field(default=[], description="e.g. ['chat', 'embedding', 'reranking']")
    modalities: Optional[List[str]] = Field(default=["text"], description="e.g. ['text', 'image', 'video']")
    source: Optional[str] = Field(default="openai", description="vllm, llama_cpp, or openai")
    model_name: Optional[str] = Field(
        default=None,
        description="Actual model name sent in API requests (e.g. 'Qwen3-VL-Embedding-2B'). "
                    "Defaults to endpoint id when omitted.",
    )
    tags: Optional[List[str]] = Field(
        default=[],
        description="Free-form tags (e.g. ['milvus'] for a Milvus vector-store endpoint)",
    )
    ui_url: Optional[str] = Field(
        default=None,
        description="URL of an associated management UI (e.g. Attu for Milvus)",
    )


class EndpointUpdate(BaseModel):
    url: Optional[str] = None
    capabilities: Optional[List[str]] = None
    modalities: Optional[List[str]] = None
    source: Optional[str] = None
    model_name: Optional[str] = None
    tags: Optional[List[str]] = None
    ui_url: Optional[str] = None
