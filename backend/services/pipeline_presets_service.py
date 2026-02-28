"""
CRUD service for named pipeline presets.

Presets are persisted as a JSON file at:
  backend/config/pipeline_presets.json
"""

import json
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Optional

from models.ingest_models import (
    PipelinePreset,
    PipelinePresetConfig,
    SavePresetRequest,
    UpdatePresetRequest,
)

_PRESETS_FILE = Path(__file__).parent.parent / "config" / "pipeline_presets.json"


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _load() -> List[PipelinePreset]:
    if not _PRESETS_FILE.exists():
        return []
    try:
        raw = json.loads(_PRESETS_FILE.read_text(encoding="utf-8"))
        return [PipelinePreset.model_validate(p) for p in raw]
    except Exception:
        return []


def _save(presets: List[PipelinePreset]) -> None:
    _PRESETS_FILE.parent.mkdir(parents=True, exist_ok=True)
    _PRESETS_FILE.write_text(
        json.dumps([p.model_dump() for p in presets], indent=2, ensure_ascii=False),
        encoding="utf-8",
    )


def list_presets() -> List[PipelinePreset]:
    """Return all saved presets, newest first."""
    presets = _load()
    return sorted(presets, key=lambda p: p.updated_at, reverse=True)


def get_preset(preset_id: str) -> Optional[PipelinePreset]:
    return next((p for p in _load() if p.id == preset_id), None)


def create_preset(request: SavePresetRequest) -> PipelinePreset:
    """Create and persist a new preset."""
    now = _now()
    preset = PipelinePreset(
        id=str(uuid.uuid4()),
        name=request.name.strip(),
        config=request.config,
        created_at=now,
        updated_at=now,
    )
    presets = _load()
    presets.append(preset)
    _save(presets)
    return preset


def update_preset(preset_id: str, request: UpdatePresetRequest) -> Optional[PipelinePreset]:
    """Update name and/or config of an existing preset."""
    presets = _load()
    for i, p in enumerate(presets):
        if p.id == preset_id:
            updated = p.model_copy(
                update={
                    **({"name": request.name.strip()} if request.name is not None else {}),
                    **({"config": request.config} if request.config is not None else {}),
                    "updated_at": _now(),
                }
            )
            presets[i] = updated
            _save(presets)
            return updated
    return None


def delete_preset(preset_id: str) -> bool:
    """Delete a preset by ID. Returns True if deleted, False if not found."""
    presets = _load()
    filtered = [p for p in presets if p.id != preset_id]
    if len(filtered) == len(presets):
        return False
    _save(filtered)
    return True
