"""
Persistent file library endpoints.

Any file type is accepted and stored permanently in `media_library/` so files
survive server restarts and can be reused across sessions.

Routes:
  POST   /api/v1/media/upload          Upload file(s) to the library
  GET    /api/v1/media/list            List all files
  GET    /api/v1/media/{file_id}/raw   Serve raw file content
  GET    /api/v1/media/{file_id}/b64   Return base64 string + mime type
  GET    /api/v1/media/{file_id}/path  Return absolute on-disk path (for server-side use)
  DELETE /api/v1/media/{file_id}       Remove a file from the library
"""

import base64
import json
import logging
import shutil
import uuid
from datetime import datetime, timezone
from pathlib import Path

from fastapi import APIRouter, File, HTTPException, UploadFile
from fastapi.responses import FileResponse

logger = logging.getLogger(__name__)

router = APIRouter()

MEDIA_DIR = Path(__file__).resolve().parent.parent.parent.parent / "media_library"
INDEX_FILE = MEDIA_DIR / "index.json"


def _detect_category(mime: str) -> str:
    """Map a MIME type to a display category: image | video | document | other."""
    if mime.startswith("image/"):
        return "image"
    if mime.startswith("video/"):
        return "video"
    if mime.startswith("text/") or mime in (
        "application/pdf",
        "application/msword",
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        "application/vnd.ms-excel",
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        "application/vnd.ms-powerpoint",
        "application/vnd.openxmlformats-officedocument.presentationml.presentation",
        "application/json",
        "application/xml",
        "application/x-yaml",
    ):
        return "document"
    return "other"


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _ensure_dir() -> None:
    MEDIA_DIR.mkdir(parents=True, exist_ok=True)


def _load_index() -> dict:
    _ensure_dir()
    if INDEX_FILE.exists():
        try:
            return json.loads(INDEX_FILE.read_text(encoding="utf-8"))
        except Exception:
            return {}
    return {}


def _save_index(index: dict) -> None:
    _ensure_dir()
    INDEX_FILE.write_text(json.dumps(index, indent=2, ensure_ascii=False), encoding="utf-8")


# ---------------------------------------------------------------------------
# Upload
# ---------------------------------------------------------------------------

@router.post("/upload")
async def upload_media(files: list[UploadFile] = File(...)) -> dict:
    """
    Upload one or more files of any type to the persistent library.
    Returns metadata for each stored file.
    """
    index = _load_index()
    uploaded = []

    for upload in files:
        mime = upload.content_type or "application/octet-stream"
        file_id = str(uuid.uuid4())
        original_name = upload.filename or "unnamed"
        suffix = Path(original_name).suffix or ""
        stored_name = f"{file_id}{suffix}"
        dest = MEDIA_DIR / stored_name

        _ensure_dir()
        with open(dest, "wb") as fh:
            shutil.copyfileobj(upload.file, fh)

        entry = {
            "id": file_id,
            "name": original_name,
            "stored_name": stored_name,
            "mime": mime,
            "size": dest.stat().st_size,
            "uploaded_at": datetime.now(timezone.utc).isoformat(),
            "file_category": _detect_category(mime),
        }
        index[file_id] = entry
        uploaded.append(entry)

    _save_index(index)
    return {"uploaded": uploaded, "total": len(uploaded)}


# ---------------------------------------------------------------------------
# List
# ---------------------------------------------------------------------------

@router.get("/list")
async def list_media() -> dict:
    """Return all files in the library, newest first."""
    index = _load_index()
    # Back-fill file_category for legacy entries that only had media_type
    updated = False
    for entry in index.values():
        if "file_category" not in entry:
            entry["file_category"] = entry.get("media_type", _detect_category(entry.get("mime", "")))
            updated = True
    if updated:
        _save_index(index)

    files = sorted(
        index.values(),
        key=lambda x: x.get("uploaded_at", ""),
        reverse=True,
    )
    return {"files": files, "total": len(files)}


# ---------------------------------------------------------------------------
# Serve raw (used as <img src="..."> or download link)
# ---------------------------------------------------------------------------

@router.get("/{file_id}/raw")
async def get_media_raw(file_id: str) -> FileResponse:
    """Serve the raw file so the browser can display or download it."""
    index = _load_index()
    entry = index.get(file_id)
    if not entry:
        raise HTTPException(status_code=404, detail="File not found")

    file_path = MEDIA_DIR / entry["stored_name"]
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="File content missing from disk")

    return FileResponse(
        path=str(file_path),
        media_type=entry["mime"],
        filename=entry["name"],
    )


# ---------------------------------------------------------------------------
# Base64 (used when selecting a file for chat/embedding requests)
# ---------------------------------------------------------------------------

@router.get("/{file_id}/b64")
async def get_media_b64(file_id: str) -> dict:
    """Return the file content as a base64 string along with its MIME type."""
    index = _load_index()
    entry = index.get(file_id)
    if not entry:
        raise HTTPException(status_code=404, detail="File not found")

    file_path = MEDIA_DIR / entry["stored_name"]
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="File content missing from disk")

    b64 = base64.b64encode(file_path.read_bytes()).decode("utf-8")
    return {
        "id": file_id,
        "name": entry["name"],
        "mime": entry["mime"],
        "file_category": entry.get("file_category", _detect_category(entry["mime"])),
        "b64": b64,
    }


# ---------------------------------------------------------------------------
# On-disk path (used by server-side pipeline when reusing library files)
# ---------------------------------------------------------------------------

@router.get("/{file_id}/path")
async def get_media_path(file_id: str) -> dict:
    """Return the absolute on-disk path of a library file (for server-side pipeline use)."""
    index = _load_index()
    entry = index.get(file_id)
    if not entry:
        raise HTTPException(status_code=404, detail="File not found")

    file_path = MEDIA_DIR / entry["stored_name"]
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="File content missing from disk")

    return {
        "id": file_id,
        "name": entry["name"],
        "path": str(file_path),
    }


# ---------------------------------------------------------------------------
# Delete
# ---------------------------------------------------------------------------

@router.delete("/{file_id}")
async def delete_media(file_id: str) -> dict:
    """Permanently remove a file from the library."""
    index = _load_index()
    entry = index.get(file_id)
    if not entry:
        raise HTTPException(status_code=404, detail="File not found")

    file_path = MEDIA_DIR / entry["stored_name"]
    if file_path.exists():
        file_path.unlink()

    del index[file_id]
    _save_index(index)
    return {"deleted": file_id}
