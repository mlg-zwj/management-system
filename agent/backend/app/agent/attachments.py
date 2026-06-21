"""会话附件路径解析工具。"""

from __future__ import annotations

from pathlib import Path
from typing import Any


def resolve_attachment_path(
    snapshot: Any,
    attachment: Any,
    *,
    workspace_root: str | Path,
) -> Path | None:
    raw_path = _attachment_value(attachment, "relative_path")
    file_id = _attachment_value(attachment, "file_id")
    if not raw_path and file_id:
        raw_path = path_from_uploaded_files(snapshot, str(file_id))
    if not raw_path:
        return None

    for candidate in path_candidates(str(raw_path), workspace_root=workspace_root):
        if candidate.exists() and candidate.is_file():
            return candidate
    return None


def path_from_uploaded_files(snapshot: Any, file_id: str) -> str | None:
    uploaded_files = _snapshot_state(snapshot).get("uploaded_files")
    if not isinstance(uploaded_files, list):
        return None
    for item in uploaded_files:
        if not isinstance(item, dict) or item.get("file_id") != file_id:
            continue
        path = item.get("effective_relative_path") or item.get("relative_path")
        return str(path) if path else None
    return None


def path_candidates(raw_path: str, *, workspace_root: str | Path) -> list[Path]:
    path = Path(raw_path)
    if path.is_absolute():
        return [path]
    return [
        path,
        Path.cwd() / path,
        Path(workspace_root) / path,
    ]


def _attachment_value(attachment: Any, key: str) -> Any:
    if isinstance(attachment, dict):
        return attachment.get(key)
    return getattr(attachment, key, None)


def _snapshot_state(snapshot: Any) -> dict[str, Any]:
    state = getattr(snapshot, "state", {})
    return state if isinstance(state, dict) else {}
