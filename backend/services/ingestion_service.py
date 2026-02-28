"""
Ingestion service: shared utilities for file scanning, content extraction,
text chunking, and embedding.

The actual pipeline logic lives in services/ingest_strategies/.
Each strategy imports the helpers from this module.
"""

import asyncio
import base64
import logging
import os
from pathlib import Path
from typing import Optional

import httpx

from models.ingest_models import (
    ScannedFile,
)

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Supported file extensions
# ---------------------------------------------------------------------------
TEXT_EXTENSIONS = {
    ".txt", ".md", ".rst", ".csv", ".json", ".xml", ".html", ".htm",
    ".yaml", ".yml", ".toml", ".ini", ".cfg", ".log",
}
CODE_EXTENSIONS = {
    ".py", ".js", ".ts", ".jsx", ".tsx", ".java", ".c", ".cpp", ".h",
    ".cs", ".go", ".rb", ".php", ".rs", ".swift", ".kt", ".sh", ".bash",
    ".sql",
}
PDF_EXTENSIONS = {".pdf"}
IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".gif", ".bmp"}

SUPPORTED_EXTENSIONS = TEXT_EXTENSIONS | CODE_EXTENSIONS | PDF_EXTENSIONS | IMAGE_EXTENSIONS


# ---------------------------------------------------------------------------
# Directory scanning
# ---------------------------------------------------------------------------

def scan_directory(root: str) -> list[ScannedFile]:
    """
    Walk *root* recursively and return metadata for every supported file.
    Skips hidden directories (starting with '.') and node_modules/__pycache__.
    """
    results: list[ScannedFile] = []
    skip_dirs = {".git", "node_modules", "__pycache__", ".venv", "venv"}

    for dirpath, dirnames, filenames in os.walk(root):
        # Prune directories in-place
        dirnames[:] = [
            d for d in dirnames
            if d not in skip_dirs and not d.startswith(".")
        ]
        for fname in filenames:
            fpath = Path(dirpath) / fname
            ext = fpath.suffix.lower()
            if ext not in SUPPORTED_EXTENSIONS:
                continue
            try:
                size = fpath.stat().st_size
            except OSError:
                continue
            results.append(
                ScannedFile(
                    path=str(fpath),
                    name=fname,
                    extension=ext,
                    size_bytes=size,
                )
            )
    return results


# ---------------------------------------------------------------------------
# Content extraction
# ---------------------------------------------------------------------------

def _extract_pdf_text(path: str) -> str:
    """Extract all text from a PDF using pypdf2."""
    try:
        from PyPDF2 import PdfReader  # type: ignore
    except ImportError:
        raise RuntimeError("pypdf2 is not installed. Run: pip install pypdf2>=3.0.0")

    reader = PdfReader(path)
    pages: list[str] = []
    for page in reader.pages:
        text = page.extract_text() or ""
        pages.append(text)
    return "\n\n".join(pages)


def _image_to_b64(path: str) -> tuple[str, str]:
    """Return (base64_data, mime_type) for an image file."""
    ext_to_mime = {
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".png": "image/png",
        ".webp": "image/webp",
        ".gif": "image/gif",
        ".bmp": "image/bmp",
    }
    ext = Path(path).suffix.lower()
    mime = ext_to_mime.get(ext, "image/jpeg")
    with open(path, "rb") as fh:
        data = base64.b64encode(fh.read()).decode("utf-8")
    return data, mime


def extract_content(file: ScannedFile) -> dict:
    """
    Return a dict describing extracted content for a file.

    For text/code/PDF files:
      {"type": "text", "text": "...", "path": "..."}

    For images:
      {"type": "image", "image_b64": "...", "image_mime": "...", "path": "..."}
    """
    ext = file.extension
    path = file.path

    if ext in IMAGE_EXTENSIONS:
        b64, mime = _image_to_b64(path)
        return {"type": "image", "image_b64": b64, "image_mime": mime, "path": path}

    if ext in PDF_EXTENSIONS:
        text = _extract_pdf_text(path)
        return {"type": "text", "text": text, "path": path}

    # Text / code
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as fh:
            text = fh.read()
    except OSError as exc:
        logger.warning("Could not read %s: %s", path, exc)
        text = ""
    return {"type": "text", "text": text, "path": path}


# ---------------------------------------------------------------------------
# Text chunking
# ---------------------------------------------------------------------------

def chunk_text(
    text: str,
    chunk_size: int = 512,
    overlap: int = 64,
) -> list[str]:
    """
    Split *text* into overlapping fixed-size chunks (by character count).
    Returns an empty list for blank text.
    """
    text = text.strip()
    if not text:
        return []

    chunks: list[str] = []
    start = 0
    step = max(1, chunk_size - overlap)
    while start < len(text):
        end = start + chunk_size
        chunks.append(text[start:end])
        start += step
    return chunks


# ---------------------------------------------------------------------------
# Embedding helper (calls the local /api/v1/embedding endpoint)
# ---------------------------------------------------------------------------

async def _embed_batch(
    texts: list[str],
    images: list[Optional[dict]],
    endpoint_id: str,
    base_url: str,
    client: Optional[httpx.AsyncClient] = None,
    timeout: float = 120.0,
) -> list[list[float]]:
    """
    Call the local embedding API with a mixed text/image batch.
    Returns a list of float vectors, one per input item.

    Pass a shared *client* to reuse the TCP connection across calls.
    If *client* is None a temporary one is created (legacy behaviour).
    """
    inputs = []
    for text, img in zip(texts, images):
        item: dict = {}
        if img:
            item["image_b64"] = img["image_b64"]
            item["image_mime"] = img.get("image_mime", "image/jpeg")
        if text:
            item["text"] = text
        inputs.append(item)

    payload: dict = {
        "endpoint_id": endpoint_id,
        "inputs": inputs,
        "modality": "image" if all(i for i in images) else "text",
    }

    async def _post(c: httpx.AsyncClient) -> list[list[float]]:
        resp = await c.post(f"{base_url}/api/v1/embedding", json=payload)
        resp.raise_for_status()
        return resp.json().get("embeddings", [])

    if client is not None:
        return await _post(client)
    async with httpx.AsyncClient(timeout=timeout) as c:
        return await _post(c)


