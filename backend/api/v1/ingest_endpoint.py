"""
Document ingestion / RAG pipeline endpoints.

Routes:
  POST   /api/v1/ingest/upload            Upload files (multipart)
  POST   /api/v1/ingest/scan-path         Scan a server-side directory
  POST   /api/v1/ingest/run               Execute the full pipeline (SSE stream)
  GET    /api/v1/ingest/milvus/status     Test Milvus connection
  GET    /api/v1/ingest/milvus/collections  List Milvus collections
"""

import asyncio
import json
import logging
import os
import shutil
import tempfile
import uuid
from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, File, Form, HTTPException, Query, UploadFile
from fastapi.responses import StreamingResponse

from urllib.parse import urlparse

from models.ingest_models import (
    ChunkConfig,
    IngestProgress,
    IngestRunRequest,
    MilvusConfig,
    PipelinePreset,
    SavePresetRequest,
    ScanPathRequest,
    ScanPathResponse,
    ScannedFile,
    UpdatePresetRequest,
)
from services import ingestion_service, milvus_service, pipeline_presets_service
from services.endpoint_manager import get_endpoint_by_id
from services.ingest_strategies import STRATEGIES

logger = logging.getLogger(__name__)

router = APIRouter()

# Temporary storage for uploaded files — keyed by session token
_UPLOAD_SESSIONS: dict[str, str] = {}  # token -> tmp_dir path


def _resolve_milvus_config(request: IngestRunRequest) -> MilvusConfig:
    """
    Build a MilvusConfig from the request.

    Priority:
    1. milvus_endpoint_id — look up the registered endpoint, parse host/port
       from its URL, and use milvus_collection as the collection name.
    2. milvus — use the explicit config block directly.
    """
    if request.milvus_endpoint_id:
        ep = get_endpoint_by_id(request.milvus_endpoint_id)
        if not ep:
            raise HTTPException(
                status_code=404,
                detail=f"Milvus endpoint not found: {request.milvus_endpoint_id}",
            )
        parsed = urlparse(ep.get("url", ""))
        host = parsed.hostname or "localhost"
        port = parsed.port or 19530
        collection = request.milvus_collection or (
            request.milvus.collection if request.milvus else ""
        )
        if not collection:
            raise HTTPException(
                status_code=400,
                detail="milvus_collection is required when using milvus_endpoint_id",
            )
        return MilvusConfig(host=host, port=port, collection=collection)

    if request.milvus:
        return request.milvus

    raise HTTPException(
        status_code=400,
        detail="Provide either milvus_endpoint_id + milvus_collection, or a milvus config block",
    )


# ---------------------------------------------------------------------------
# File upload
# ---------------------------------------------------------------------------

@router.post("/upload")
async def upload_files(files: list[UploadFile] = File(...)) -> dict:
    """
    Accept multipart file uploads and store them in a temporary directory.

    Returns a session token used later when calling /run.
    The temporary directory is cleaned up after the pipeline run.
    """
    token = str(uuid.uuid4())
    tmp_dir = tempfile.mkdtemp(prefix="ingest_")
    _UPLOAD_SESSIONS[token] = tmp_dir

    for upload in files:
        # filename may contain the full webkitRelativePath (e.g. "project/src/main.py").
        # Sanitize each path component individually to prevent path-traversal attacks,
        # then reconstruct the relative path so directory structure is preserved.
        raw_name = upload.filename or "unnamed"
        parts = Path(raw_name.replace("\\", "/")).parts
        safe_parts = [p for p in parts if p not in ("", ".", "..")]
        rel_path = Path(*safe_parts) if safe_parts else Path("unnamed")
        dest = Path(tmp_dir) / rel_path
        dest.parent.mkdir(parents=True, exist_ok=True)
        with open(dest, "wb") as fh:
            shutil.copyfileobj(upload.file, fh)

    scanned = ingestion_service.scan_directory(tmp_dir)
    return {
        "token": token,
        "files": [f.model_dump() for f in scanned],
        "total": len(scanned),
    }


# ---------------------------------------------------------------------------
# Server-side path scan
# ---------------------------------------------------------------------------

@router.post("/scan-path", response_model=ScanPathResponse)
async def scan_path(request: ScanPathRequest) -> ScanPathResponse:
    """
    Scan a directory on the server recursively and return discovered files.
    Does NOT read file content — used for preview only.
    """
    if not os.path.isdir(request.path):
        raise HTTPException(status_code=400, detail=f"Path does not exist or is not a directory: {request.path}")

    files = await asyncio.to_thread(ingestion_service.scan_directory, request.path)
    return ScanPathResponse(files=files, total=len(files))


# ---------------------------------------------------------------------------
# Pipeline run (SSE stream)
# ---------------------------------------------------------------------------

def _library_index_path() -> Path:
    """Return the path to the media library index.json."""
    return Path(__file__).resolve().parent.parent.parent.parent / "media_library" / "index.json"


def _load_library_index() -> dict:
    idx_path = _library_index_path()
    if idx_path.exists():
        try:
            return json.loads(idx_path.read_text(encoding="utf-8"))
        except Exception:
            return {}
    return {}


async def _event_stream(request: IngestRunRequest):
    """
    Async generator that runs the ingestion pipeline and yields SSE events.
    Each event is a JSON-serialised IngestProgress.
    """
    tmp_dir = None

    # Determine file list
    if request.server_path:
        if not os.path.isdir(request.server_path):
            yield _sse_error(f"Path not found: {request.server_path}")
            return
        files = await asyncio.to_thread(
            ingestion_service.scan_directory, request.server_path
        )

    elif request.library_file_ids:
        # Resolve library files into a fresh temp directory so the pipeline
        # can scan them exactly like any other upload session.
        index = _load_library_index()
        missing = [fid for fid in request.library_file_ids if fid not in index]
        if missing:
            yield _sse_error(f"Library file(s) not found: {', '.join(missing)}")
            return

        tmp_dir = tempfile.mkdtemp(prefix="ingest_lib_")
        media_dir = _library_index_path().parent

        for file_id in request.library_file_ids:
            entry = index[file_id]
            src = media_dir / entry["stored_name"]
            if not src.exists():
                yield _sse_error(f"Library file missing from disk: {entry['name']}")
                shutil.rmtree(tmp_dir, ignore_errors=True)
                return
            dest = Path(tmp_dir) / entry["name"]
            # Avoid name collisions by prefixing with the file_id fragment
            if dest.exists():
                dest = Path(tmp_dir) / f"{file_id[:8]}_{entry['name']}"
            shutil.copy2(str(src), str(dest))

        files = await asyncio.to_thread(ingestion_service.scan_directory, tmp_dir)

    elif request.file_names:
        # Look up the first matching session (simple: check all sessions for the files)
        files = []
        for token, tdir in list(_UPLOAD_SESSIONS.items()):
            scanned = ingestion_service.scan_directory(tdir)
            if scanned:
                files = scanned
                tmp_dir = tdir
                break
        if not files:
            yield _sse_error("No uploaded files found. Please upload first.")
            return
    else:
        yield _sse_error("Provide server_path, library_file_ids, or file_names.")
        return

    # Resolve strategy
    strategy_key = request.strategy or "embed_milvus"
    strategy_cls = STRATEGIES.get(strategy_key)
    if strategy_cls is None:
        yield _sse_error(
            f"Unknown ingestion strategy '{strategy_key}'. "
            f"Available: {', '.join(STRATEGIES)}"
        )
        return

    chunk_cfg = request.chunk_config or ChunkConfig()

    # Build per-strategy config dict
    strategy_config: dict = {
        "embedding_endpoint_id": request.embedding_endpoint_id,
        "chunk_cfg": chunk_cfg,
    }

    # Resolve Milvus config for the embed_milvus strategy (and any future
    # Milvus-based strategies that need it).
    if strategy_key == "embed_milvus":
        try:
            strategy_config["milvus_cfg"] = _resolve_milvus_config(request)
        except HTTPException as exc:
            yield _sse_error(exc.detail)
            return

    try:
        async for progress in strategy_cls().run(files=files, config=strategy_config):
            yield _sse_event(progress)
    except Exception as exc:
        yield _sse_error(str(exc))
    finally:
        # Clean up uploaded tmp dir after pipeline completes
        if tmp_dir and os.path.isdir(tmp_dir):
            shutil.rmtree(tmp_dir, ignore_errors=True)
            # Remove session entries pointing to this dir
            for tok, tdir in list(_UPLOAD_SESSIONS.items()):
                if tdir == tmp_dir:
                    del _UPLOAD_SESSIONS[tok]


def _sse_event(progress: IngestProgress) -> str:
    return f"data: {progress.model_dump_json()}\n\n"


def _sse_error(message: str) -> str:
    err = IngestProgress(stage="error", message=message)
    return f"data: {err.model_dump_json()}\n\n"


@router.post("/run")
async def run_pipeline(request: IngestRunRequest) -> StreamingResponse:
    """
    Execute the full ingestion pipeline and stream progress as SSE events.

    Each event: `data: <IngestProgress JSON>\\n\\n`
    """
    return StreamingResponse(
        _event_stream(request),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )


# ---------------------------------------------------------------------------
# Milvus status / collections
# ---------------------------------------------------------------------------

@router.get("/milvus/status")
async def milvus_status(
    host: str = Query(default="localhost"),
    port: int = Query(default=19530),
    endpoint_id: str = Query(default=None),
) -> dict:
    """Test connectivity to a Milvus instance. Pass endpoint_id to resolve host/port from a registered endpoint."""
    if endpoint_id:
        ep = get_endpoint_by_id(endpoint_id)
        if not ep:
            raise HTTPException(status_code=404, detail=f"Endpoint not found: {endpoint_id}")
        parsed = urlparse(ep.get("url", ""))
        host = parsed.hostname or host
        port = parsed.port or port
    result = await asyncio.to_thread(milvus_service.test_connection, host, port)
    if not result.get("ok"):
        raise HTTPException(status_code=503, detail=result.get("error", "Milvus unreachable"))
    return {"ok": True, "host": host, "port": port}


# ---------------------------------------------------------------------------
# Available strategies
# ---------------------------------------------------------------------------


@router.get("/strategies")
async def list_strategies() -> dict:
    """Return the list of registered ingestion strategy keys."""
    return {"strategies": list(STRATEGIES.keys())}


# ---------------------------------------------------------------------------
# Pipeline presets
# ---------------------------------------------------------------------------


@router.get("/presets", response_model=list[PipelinePreset])
async def list_presets() -> list[PipelinePreset]:
    """List all saved pipeline presets, newest first."""
    return pipeline_presets_service.list_presets()


@router.post("/presets", response_model=PipelinePreset, status_code=201)
async def save_preset(request: SavePresetRequest) -> PipelinePreset:
    """Save a new named pipeline preset."""
    return pipeline_presets_service.create_preset(request)


@router.put("/presets/{preset_id}", response_model=PipelinePreset)
async def update_preset(preset_id: str, request: UpdatePresetRequest) -> PipelinePreset:
    """Update the name or config of an existing preset."""
    preset = pipeline_presets_service.update_preset(preset_id, request)
    if preset is None:
        raise HTTPException(status_code=404, detail="Preset not found")
    return preset


@router.delete("/presets/{preset_id}", status_code=204)
async def delete_preset(preset_id: str) -> None:
    """Delete a saved pipeline preset."""
    deleted = pipeline_presets_service.delete_preset(preset_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Preset not found")


@router.get("/milvus/collections")
async def milvus_collections(
    host: str = Query(default="localhost"),
    port: int = Query(default=19530),
    endpoint_id: str = Query(default=None),
) -> dict:
    """List all collections in a Milvus instance. Pass endpoint_id to resolve host/port from a registered endpoint."""
    if endpoint_id:
        ep = get_endpoint_by_id(endpoint_id)
        if not ep:
            raise HTTPException(status_code=404, detail=f"Endpoint not found: {endpoint_id}")
        parsed = urlparse(ep.get("url", ""))
        host = parsed.hostname or host
        port = parsed.port or port
    try:
        cols = await asyncio.to_thread(milvus_service.list_collections, host, port)
    except Exception as exc:
        raise HTTPException(status_code=503, detail=str(exc))
    return {"collections": cols}
