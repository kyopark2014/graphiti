from __future__ import annotations

import hashlib
import re
from datetime import datetime, timezone
from typing import Any

from lib.tasks_db import Turn

# Graphiti: group_id must match ^[a-zA-Z0-9_-]+$
_GROUP_ID_RE = re.compile(r"^[a-zA-Z0-9_-]+$")


def sanitize_group_id(raw: str | None, *, fallback: str = "tasks") -> str:
    """Make a safe Graphiti group_id from user_id / custom value."""
    if not raw:
        return fallback
    if _GROUP_ID_RE.match(raw) and len(raw) <= 48:
        return raw
    # emails / JWTs → stable short token
    digest = hashlib.sha1(raw.encode("utf-8")).hexdigest()[:12]
    prefix = re.sub(r"[^a-zA-Z0-9_-]+", "_", raw.split("@")[0])[:20].strip("_")
    return f"{prefix}_{digest}" if prefix else f"user_{digest}"


def _clip(text: str, max_chars: int) -> str:
    text = (text or "").strip()
    if len(text) <= max_chars:
        return text
    return text[: max_chars - 1] + "…"


def turn_to_episode_body(
    turn: Turn,
    *,
    prompt_max: int = 2000,
    reply_max: int = 3000,
) -> dict[str, Any]:
    """Structured JSON episode for Graphiti (better extraction than free text)."""
    task = turn.task
    body: dict[str, Any] = {
        "user_id": task.user_id,
        "task_id": task.id,
        "task_title": task.title,
        "model_name": task.model_name,
        "skills_configured": task.skills,
        "mcp_servers": task.mcp_servers,
        "user_message": _clip(turn.user.content, prompt_max),
        "assistant_reply": _clip(
            turn.assistant.content if turn.assistant else "", reply_max
        ),
        "tools_used": turn.tool_names,
        "has_images": bool(turn.user.images),
        "message_ids": {
            "user": turn.user.id,
            "assistant": turn.assistant.id if turn.assistant else None,
        },
    }
    return body


def turn_reference_time(turn: Turn) -> datetime:
    raw = (
        (turn.assistant.created_at if turn.assistant else None)
        or turn.user.created_at
        or turn.task.updated_at
    )
    if not raw:
        return datetime.now(timezone.utc)
    try:
        # ISO from task_store; tolerate trailing Z
        dt = datetime.fromisoformat(raw.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt
    except ValueError:
        return datetime.now(timezone.utc)


def episode_name(turn: Turn, index: int) -> str:
    title = re.sub(r"[^a-zA-Z0-9_-]+", "_", turn.task.title or "task")[:40]
    user = sanitize_group_id(turn.task.user_id)
    return f"turn-{index:04d}-{user}-{title}-{turn.user.id[:8]}"
