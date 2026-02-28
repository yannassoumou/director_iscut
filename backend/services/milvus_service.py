"""
Milvus vector database service.

Wraps pymilvus operations: connect, collection management, and vector insertion.
All public functions are synchronous; call them from async routes using
`asyncio.to_thread` or `run_in_executor` if needed.
"""

import logging
from typing import Any

logger = logging.getLogger(__name__)

_PYMILVUS_AVAILABLE = False
try:
    from pymilvus import (
        MilvusClient,
        DataType,
    )
    _PYMILVUS_AVAILABLE = True
except ImportError:
    logger.warning("pymilvus not installed — Milvus features will be unavailable")


def _require_pymilvus() -> None:
    if not _PYMILVUS_AVAILABLE:
        raise RuntimeError(
            "pymilvus is not installed. Run: pip install pymilvus>=2.4.0"
        )


def get_client(host: str, port: int) -> Any:
    """Return a connected MilvusClient instance."""
    _require_pymilvus()
    uri = f"http://{host}:{port}"
    return MilvusClient(uri=uri)


def test_connection(host: str, port: int) -> dict:
    """
    Test connectivity to Milvus.
    Returns {"ok": True} on success or {"ok": False, "error": "..."} on failure.
    """
    try:
        client = get_client(host, port)
        client.list_collections()
        return {"ok": True}
    except Exception as exc:
        return {"ok": False, "error": str(exc)}


def list_collections(host: str, port: int) -> list[str]:
    """Return all collection names from the connected Milvus instance."""
    client = get_client(host, port)
    return client.list_collections()


def ensure_collection(client: Any, collection_name: str, dimension: int) -> None:
    """
    Create the collection if it does not already exist.

    Schema:
    - id        : INT64 auto-id primary key
    - vector    : FLOAT_VECTOR of `dimension` dims
    - text      : VARCHAR (raw chunk text, max 65 535 chars)
    - source    : VARCHAR (original file path, max 1024 chars)
    - chunk_idx : INT64 (chunk index within the source file)
    """
    _require_pymilvus()
    existing = client.list_collections()
    if collection_name in existing:
        return

    schema = client.create_schema(auto_id=True, enable_dynamic_field=True)
    schema.add_field("id", DataType.INT64, is_primary=True)
    schema.add_field("vector", DataType.FLOAT_VECTOR, dim=dimension)
    schema.add_field("text", DataType.VARCHAR, max_length=65535)
    schema.add_field("source", DataType.VARCHAR, max_length=1024)
    schema.add_field("chunk_idx", DataType.INT64)

    index_params = client.prepare_index_params()
    index_params.add_index(
        field_name="vector",
        index_type="HNSW",
        metric_type="COSINE",
        params={"M": 16, "efConstruction": 200},
    )

    client.create_collection(
        collection_name=collection_name,
        schema=schema,
        index_params=index_params,
    )
    logger.info("Created Milvus collection '%s' (dim=%d)", collection_name, dimension)


def insert_vectors(
    host: str,
    port: int,
    collection_name: str,
    vectors: list[list[float]],
    texts: list[str],
    sources: list[str],
    chunk_indices: list[int],
    dimension: int,
) -> int:
    """
    Insert a batch of vectors with metadata into the collection.

    Returns the number of inserted rows.
    """
    if not vectors:
        return 0

    client = get_client(host, port)
    ensure_collection(client, collection_name, dimension)

    rows = [
        {
            "vector": vec,
            "text": txt,
            "source": src,
            "chunk_idx": idx,
        }
        for vec, txt, src, idx in zip(vectors, texts, sources, chunk_indices)
    ]

    result = client.insert(collection_name=collection_name, data=rows)
    inserted = result.get("insert_count", len(rows))
    logger.info(
        "Inserted %d vectors into collection '%s'", inserted, collection_name
    )
    return inserted
