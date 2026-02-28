from typing import Optional, List
from pydantic import BaseModel, Field


class ChatResponse(BaseModel):
    response: str = Field(..., description="Generated response from the model")
    model_used: str = Field(..., description="Model/endpoint identifier used")
    modality: Optional[str] = "text"


class EmbeddingResponse(BaseModel):
    embeddings: List[List[float]] = Field(..., description="List of embedding vectors")
    model_used: str = Field(..., description="Model identifier used")
    modality: Optional[str] = "text"

class RerankResponse(BaseModel):
    results: List[dict] = Field(..., description="Reranked documents with scores")
    model_used: str = Field(..., description="Model identifier used")
