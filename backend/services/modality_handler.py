"""
Multi-modal processing: normalize modality and validate inputs for text/image/video/combined.
"""

from typing import Any

SUPPORTED_MODALITIES = ("text", "image", "video", "combined")


def normalize_modality(modality: str | None) -> str:
    """Return a normalized modality string; default to 'text'."""
    if not modality or not modality.strip():
        return "text"
    return modality.strip().lower()


def validate_modality(modality: str) -> bool:
    """Return True if modality is supported."""
    return normalize_modality(modality) in SUPPORTED_MODALITIES


def detect_modality_from_input(payload: dict[str, Any]) -> str:
    """
    Infer modality from request payload (e.g. has image/video keys).
    Returns one of: text, image, video, combined.
    """
    has_text = bool(
        payload.get("message") or payload.get("texts") or payload.get("query")
    )
    has_image = "image" in payload or "images" in payload
    has_video = "video" in payload or "videos" in payload
    if has_image and has_video:
        return "combined"
    if has_image:
        return "image" if not has_text else "combined"
    if has_video:
        return "video" if not has_text else "combined"
    return "text"
