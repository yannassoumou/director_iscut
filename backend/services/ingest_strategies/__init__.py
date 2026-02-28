"""
Ingestion strategy registry.

To add a new ingestion method:
  1. Create a module in this package implementing IngestStrategy
  2. Import it here and add an entry to STRATEGIES

The key used in STRATEGIES is the value the frontend sends as
IngestRunRequest.strategy (e.g. "embed_milvus").
"""

from services.ingest_strategies.base import IngestStrategy
from services.ingest_strategies.embed_milvus import EmbedMilvusStrategy

STRATEGIES: dict[str, type[IngestStrategy]] = {
    "embed_milvus": EmbedMilvusStrategy,
    # Future examples:
    # "chroma":  ChromaStrategy,
    # "qdrant":  QdrantStrategy,
}

__all__ = ["IngestStrategy", "STRATEGIES"]
