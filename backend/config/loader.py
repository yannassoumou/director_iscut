"""
YAML config loader for LLM endpoints.
Loads llm_endpoints.yaml and exposes a flat list of endpoints with source type.
"""

import os
from pathlib import Path
from typing import Any

import yaml

# Default path relative to this file
DEFAULT_CONFIG_PATH = Path(__file__).parent / "llm_endpoints.yaml"
SUPPORTED_MODALITIES = ("text", "image", "video", "combined")
SUPPORTED_CAPABILITIES = ("chat", "embedding", "reranking")


def _get_config_path() -> Path:
    """Resolve config file path from env or default."""
    env_path = os.environ.get("LLM_ENDPOINTS_FILE")
    if env_path:
        return Path(env_path)
    return DEFAULT_CONFIG_PATH


def load_endpoints() -> list[dict[str, Any]]:
    """
    Load LLM endpoints from YAML and return a flat list.
    Each endpoint dict has: id, url, capabilities, modalities, source (vllm|llama_cpp|openai).
    """
    path = _get_config_path()
    if not path.exists():
        return []

    with open(path, encoding="utf-8") as f:
        raw = yaml.safe_load(f) or {}

    result: list[dict[str, Any]] = []
    for source, entries in raw.items():
        if not isinstance(entries, list):
            continue
        for item in entries:
            if not isinstance(item, dict):
                continue
            ep = dict(item)
            ep.setdefault("capabilities", [])
            ep.setdefault("modalities", ["text"])
            ep.setdefault("model_name", None)
            ep.setdefault("tags", [])
            ep["source"] = source
            result.append(ep)
    return result


def save_endpoints(endpoints_by_source: dict[str, list[dict[str, Any]]]) -> None:
    """
    Save endpoints back to YAML, grouped by source.
    endpoints_by_source: e.g. {"vllm": [...], "llama_cpp": [...], "openai": [...]}
    """
    path = _get_config_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    # Strip internal 'source' key and skip None model_name from each endpoint when writing
    to_write: dict[str, list[dict[str, Any]]] = {}
    for source, entries in endpoints_by_source.items():
        to_write[source] = []
        for ep in entries:
            out = {
                k: v for k, v in ep.items()
                if k != "source"
                and not (k == "model_name" and v is None)
                and not (k == "tags" and not v)
            }
            to_write[source].append(out)
    with open(path, "w", encoding="utf-8") as f:
        yaml.safe_dump(to_write, f, default_flow_style=False, sort_keys=False)
