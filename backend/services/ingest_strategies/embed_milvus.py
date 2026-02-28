"""
Embed → Milvus ingestion strategy.

Pipeline stages:
  1. Extract file contents (parallel)
  2. Chunk text / prepare images
  3. Embed in batches (parallel, shared HTTP client)
  4. Insert vectors into a Milvus collection
"""

import asyncio
import logging
from typing import AsyncGenerator

from models.ingest_models import ChunkConfig, IngestProgress, MilvusConfig, ScannedFile
from services import ingestion_service, milvus_service
from services.ingest_strategies.base import IngestStrategy

logger = logging.getLogger(__name__)

EMBED_BATCH_SIZE = 32
EMBED_CONCURRENCY = 4
LOCAL_API_BASE = "http://localhost:8000"


class EmbedMilvusStrategy(IngestStrategy):
    """Chunk → embed via a local embedding endpoint → insert into Milvus."""

    async def run(
        self,
        files: list[ScannedFile],
        config: dict,
    ) -> AsyncGenerator[IngestProgress, None]:
        """
        Config keys expected:
          embedding_endpoint_id (str)
          milvus_cfg            (MilvusConfig)
          chunk_cfg             (ChunkConfig, optional)
        """
        embedding_endpoint_id: str = config["embedding_endpoint_id"]
        milvus_cfg: MilvusConfig = config["milvus_cfg"]
        chunk_cfg: ChunkConfig = config.get("chunk_cfg") or ChunkConfig()

        total_files = len(files)

        # ------------------------------------------------------------------
        # 1. Extract content from all files — parallel via asyncio.gather
        # ------------------------------------------------------------------
        yield IngestProgress(
            stage="extract",
            message="Extracting file contents…",
            current=0,
            total=total_files,
        )

        async def _extract_one(
            file: ScannedFile,
        ) -> tuple[ScannedFile, dict | None, Exception | None]:
            try:
                content = await asyncio.to_thread(
                    ingestion_service.extract_content, file
                )
                return file, content, None
            except Exception as exc:
                return file, None, exc

        extract_results = await asyncio.gather(*[_extract_one(f) for f in files])

        all_chunks: list[dict] = []  # {text, image_b64, image_mime, source, chunk_idx}

        for idx, (file, content, err) in enumerate(extract_results, 1):
            if err:
                logger.warning("Failed to extract %s: %s", file.path, err)
                yield IngestProgress(
                    stage="extract",
                    message=f"[skip] {file.name}: {err}",
                    current=idx,
                    total=total_files,
                )
                continue

            assert content is not None
            if content["type"] == "image":
                all_chunks.append(
                    {
                        "text": "",
                        "image_b64": content["image_b64"],
                        "image_mime": content["image_mime"],
                        "source": content["path"],
                        "chunk_idx": 0,
                    }
                )
            else:
                raw_text = content.get("text", "")
                text_chunks = ingestion_service.chunk_text(
                    raw_text, chunk_cfg.chunk_size, chunk_cfg.overlap
                )
                if not text_chunks:
                    text_chunks = [""]
                for cidx, ch in enumerate(text_chunks):
                    all_chunks.append(
                        {
                            "text": ch,
                            "image_b64": None,
                            "image_mime": None,
                            "source": content["path"],
                            "chunk_idx": cidx,
                        }
                    )

            yield IngestProgress(
                stage="extract",
                message=f"Extracted {file.name}",
                current=idx,
                total=total_files,
            )

        total_chunks = len(all_chunks)
        yield IngestProgress(
            stage="chunk",
            message=f"Created {total_chunks} chunks from {total_files} files",
            current=total_chunks,
            total=total_chunks,
        )

        if not all_chunks:
            yield IngestProgress(
                stage="done", message="No content to ingest.", current=0, total=0
            )
            return

        # ------------------------------------------------------------------
        # 2. Embed chunks in batches — up to EMBED_CONCURRENCY at once.
        #    A single shared httpx.AsyncClient is reused across all batches.
        # ------------------------------------------------------------------
        import httpx

        batches = [
            all_chunks[i : i + EMBED_BATCH_SIZE]
            for i in range(0, total_chunks, EMBED_BATCH_SIZE)
        ]
        all_vectors_ordered: list[list[list[float]] | None] = [None] * len(batches)
        embedded = 0
        sem = asyncio.Semaphore(EMBED_CONCURRENCY)

        async with httpx.AsyncClient(timeout=120.0) as http_client:

            async def _embed_one_batch(
                batch_idx: int, batch: list[dict]
            ) -> tuple[int, list[list[float]]]:
                async with sem:
                    texts = [c["text"] for c in batch]
                    images = [
                        {"image_b64": c["image_b64"], "image_mime": c["image_mime"]}
                        if c["image_b64"]
                        else None
                        for c in batch
                    ]
                    vectors = await ingestion_service._embed_batch(
                        texts=texts,
                        images=images,
                        endpoint_id=embedding_endpoint_id,
                        base_url=LOCAL_API_BASE,
                        client=http_client,
                    )
                    return batch_idx, vectors

            tasks = [
                asyncio.create_task(_embed_one_batch(i, b))
                for i, b in enumerate(batches)
            ]

            for coro in asyncio.as_completed(tasks):
                try:
                    batch_idx, vectors = await coro
                except Exception as exc:
                    for t in tasks:
                        t.cancel()
                    yield IngestProgress(
                        stage="embed",
                        message=f"[error] Embedding batch failed: {exc}",
                        current=embedded,
                        total=total_chunks,
                    )
                    raise

                all_vectors_ordered[batch_idx] = vectors
                embedded += len(vectors)
                yield IngestProgress(
                    stage="embed",
                    message=f"Embedded {embedded}/{total_chunks} chunks",
                    current=embedded,
                    total=total_chunks,
                )

        all_vectors = [
            v
            for batch_vecs in all_vectors_ordered
            if batch_vecs
            for v in batch_vecs
        ]

        # ------------------------------------------------------------------
        # 3. Insert into Milvus
        # ------------------------------------------------------------------
        dimension = milvus_cfg.dimension or (len(all_vectors[0]) if all_vectors else 0)
        if dimension == 0:
            yield IngestProgress(
                stage="error",
                message="Could not determine embedding dimension.",
                current=0,
                total=0,
            )
            return

        yield IngestProgress(
            stage="insert",
            message=(
                f"Inserting {len(all_vectors)} vectors into"
                f" Milvus collection '{milvus_cfg.collection}'…"
            ),
            current=0,
            total=len(all_vectors),
        )

        try:
            inserted = await asyncio.to_thread(
                milvus_service.insert_vectors,
                milvus_cfg.host,
                milvus_cfg.port,
                milvus_cfg.collection,
                all_vectors,
                [c["text"] for c in all_chunks],
                [c["source"] for c in all_chunks],
                [c["chunk_idx"] for c in all_chunks],
                dimension,
            )
        except Exception as exc:
            yield IngestProgress(
                stage="error",
                message=f"Milvus insert failed: {exc}",
                current=0,
                total=0,
            )
            raise

        yield IngestProgress(
            stage="done",
            message=f"Done. {inserted} vectors stored in '{milvus_cfg.collection}'.",
            current=inserted,
            total=inserted,
        )
