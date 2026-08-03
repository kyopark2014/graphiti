from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
# graphiti/data/tasks.db (sibling of graphiti_with_neo4j/)
DEFAULT_DB = ROOT.parent / "data" / "tasks.db"
# Documents/src/agentic-work/application/config.json (LiteLLM gateway)
APP_CONFIG_PATH = ROOT.parent.parent / "agentic-work" / "application" / "config.json"

# Matches application/llm_gateway_models.py → "OpenAI GPT 5.5"
DEFAULT_LLM_MODEL = "gpt-5.5"
# litellm-guide/install/models.py → DEFAULT_BEDROCK_EMBEDDING_MODELS
DEFAULT_EMBEDDING_MODEL = "titan-embed-v2"


def load_env() -> None:
    load_dotenv(ROOT / ".env")


def load_app_config() -> dict[str, Any]:
    """Load agentic-work application/config.json (same source as the FastAPI app)."""
    path = Path(os.getenv("APP_CONFIG_PATH", str(APP_CONFIG_PATH))).expanduser()
    if not path.is_absolute():
        path = (ROOT / path).resolve()
    if not path.is_file():
        return {}
    with path.open(encoding="utf-8") as f:
        return json.load(f)


def neo4j_settings() -> dict[str, str]:
    load_env()
    return {
        "uri": os.getenv("NEO4J_URI", "bolt://localhost:7687"),
        "user": os.getenv("NEO4J_USER", "neo4j"),
        "password": os.getenv("NEO4J_PASSWORD", "password"),
    }


def tasks_db_path() -> Path:
    load_env()
    raw = os.getenv("TASKS_DB_PATH", str(DEFAULT_DB))
    path = Path(raw).expanduser()
    if not path.is_absolute():
        path = (ROOT / path).resolve()
    return path


def llm_gateway_settings() -> dict[str, str]:
    """
    LiteLLM gateway settings.

    Priority: env (.env) → agentic-work application/config.json
    (llm_gateway_url / llm_gateway_key). Same keys as the FastAPI app.
    """
    load_env()
    cfg = load_app_config()

    url = (os.getenv("LLM_GATEWAY_URL") or cfg.get("llm_gateway_url") or "").strip().rstrip("/")
    key = (os.getenv("LLM_GATEWAY_KEY") or cfg.get("llm_gateway_key") or "").strip()
    model = (os.getenv("GRAPHITI_LLM_MODEL") or DEFAULT_LLM_MODEL).strip()
    small_model = (os.getenv("GRAPHITI_SMALL_MODEL") or model).strip()
    embedding_model = (
        os.getenv("GRAPHITI_EMBEDDING_MODEL") or DEFAULT_EMBEDDING_MODEL
    ).strip()
    embedding_dim = int(os.getenv("GRAPHITI_EMBEDDING_DIM", "1024"))

    if not url or not key:
        raise SystemExit(
            "LiteLLM gateway is not configured.\n"
            "Set LLM_GATEWAY_URL / LLM_GATEWAY_KEY in .env, or ensure "
            f"{APP_CONFIG_PATH} has llm_gateway_url and llm_gateway_key "
            "(same as application LLM Gateway)."
        )

    return {
        "url": url,
        "key": key,
        "base_url": f"{url}/v1",
        "model": model,
        "small_model": small_model,
        "embedding_model": embedding_model,
        "embedding_dim": str(embedding_dim),
    }
