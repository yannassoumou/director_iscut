"""
Pydantic schemas for the document ingestion / RAG pipeline.
"""

from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class MilvusConfig(BaseModel):
    """Connection details for a Milvus vector database."""

    host: str = Field(default="localhost", description="Milvus server hostname or IP")
    port: int = Field(default=19530, description="Milvus server port")
    collection: str = Field(..., description="Target collection name (created if absent)")
    dimension: Optional[int] = Field(
        default=None,
        description="Embedding dimension; auto-detected from first batch if omitted",
    )


class ScanPathRequest(BaseModel):
    """Request to scan a server-side directory recursively."""

    path: str = Field(..., description="Absolute path on the server to scan")


class ScannedFile(BaseModel):
    """Metadata for a single discovered file."""

    path: str
    name: str
    extension: str
    size_bytes: int


class ScanPathResponse(BaseModel):
    files: List[ScannedFile]
    total: int


class ChunkConfig(BaseModel):
    """Text chunking parameters."""

    chunk_size: int = Field(default=512, ge=64, le=8192, description="Characters per chunk")
    overlap: int = Field(default=64, ge=0, le=1024, description="Overlap between chunks")


class IngestRunRequest(BaseModel):
    """
    Full pipeline run request.

    Exactly one source must be provided:
    - `server_path` — scan a server-side directory
    - `file_names`  — previously uploaded temp-session files
    - `library_file_ids` — files already stored in the persistent media library
    """

    server_path: Optional[str] = Field(
        default=None,
        description="Absolute server-side directory to ingest recursively",
    )
    file_names: Optional[List[str]] = Field(
        default=None,
        description="List of previously uploaded file names (from /ingest/upload)",
    )
    library_file_ids: Optional[List[str]] = Field(
        default=None,
        description="IDs of files in the persistent media library to ingest",
    )
    embedding_endpoint_id: str = Field(
        ..., description="ID of the embedding endpoint to use"
    )
    milvus_endpoint_id: Optional[str] = Field(
        default=None,
        description="ID of a registered endpoint tagged as 'milvus'. "
                    "Host/port resolved from its URL; pair with milvus_collection.",
    )
    milvus_collection: Optional[str] = Field(
        default=None,
        description="Target collection name when using milvus_endpoint_id",
    )
    milvus: Optional[MilvusConfig] = Field(
        default=None,
        description="Explicit Milvus connection config (used when milvus_endpoint_id is absent)",
    )
    chunk_config: Optional[ChunkConfig] = Field(default_factory=ChunkConfig)
    strategy: str = Field(
        default="embed_milvus",
        description=(
            "Ingestion strategy key. Must match a key in the STRATEGIES registry. "
            "Default: 'embed_milvus' (chunk → embed → Milvus insert)."
        ),
    )


class IngestProgress(BaseModel):
    """Single progress event emitted during pipeline execution."""

    stage: str = Field(
        ...,
        description="Pipeline stage: scan | extract | chunk | embed | insert | done | error",
    )
    message: str
    current: int = 0
    total: int = 0


# ---------------------------------------------------------------------------
# Pipeline presets
# ---------------------------------------------------------------------------


class PipelinePresetConfig(BaseModel):
    """Serialisable snapshot of the pipeline form state."""

    server_path: Optional[str] = None
    embedding_endpoint_id: Optional[str] = None
    milvus_endpoint_id: Optional[str] = None
    milvus_collection: Optional[str] = None
    milvus: Optional[Dict[str, Any]] = None
    chunk_config: Optional[Dict[str, Any]] = None
    strategy: Optional[str] = Field(
        default="embed_milvus",
        description="Ingestion strategy key saved with this preset.",
    )


class PipelinePreset(BaseModel):
    """A named, saved pipeline configuration."""

    id: str
    name: str
    config: PipelinePresetConfig
    created_at: str
    updated_at: str


class SavePresetRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=120)
    config: PipelinePresetConfig


class UpdatePresetRequest(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=120)
    config: Optional[PipelinePresetConfig] = None
