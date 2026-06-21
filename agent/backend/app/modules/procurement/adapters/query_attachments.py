"""采购查询附件识别与解析。"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from pathlib import Path
from typing import Any, TypeVar

from backend.app.modules.procurement.adapters.query_intent_utils import (
    attachment_value,
    snapshot_state,
)

PROCUREMENT_FILE_EXTENSIONS = {".xls", ".xlsx", ".csv"}
_AttachmentT = TypeVar("_AttachmentT")


def has_procurement_file(attachments: Sequence[Any], snapshot: Any) -> bool:
    if any(is_procurement_attachment(attachment) for attachment in attachments):
        return True
    latest_file = snapshot_state(snapshot).get("latest_file")
    if isinstance(latest_file, dict):
        filename = str(
            latest_file.get("original_filename")
            or latest_file.get("stored_filename")
            or ""
        )
        return Path(filename).suffix.lower() in PROCUREMENT_FILE_EXTENSIONS
    return False


def is_procurement_attachment(attachment: Any) -> bool:
    candidates = [
        attachment_value(attachment, "original_filename"),
        attachment_value(attachment, "relative_path"),
    ]
    return any(
        Path(candidate).suffix.lower() in PROCUREMENT_FILE_EXTENSIONS
        for candidate in candidates
        if candidate
    )


def resolve_procurement_attachment(
    snapshot: Any,
    attachments: Sequence[_AttachmentT],
    *,
    resolve_attachment_path: Callable[[Any, _AttachmentT], Path | None],
    attachment_factory: Callable[..., _AttachmentT],
) -> tuple[_AttachmentT, Path]:
    for attachment in attachments:
        resolved = resolve_attachment_path(snapshot, attachment)
        if resolved and resolved.suffix.lower() in PROCUREMENT_FILE_EXTENSIONS:
            return attachment, resolved

    latest_file = snapshot_state(snapshot).get("latest_file")
    if isinstance(latest_file, dict):
        fallback = attachment_factory(
            file_id=str(latest_file.get("file_id")) if latest_file.get("file_id") else None,
            relative_path=str(
                latest_file.get("effective_relative_path")
                or latest_file.get("relative_path")
                or ""
            ),
            original_filename=str(latest_file.get("original_filename") or ""),
        )
        resolved = resolve_attachment_path(snapshot, fallback)
        if resolved and resolved.suffix.lower() in PROCUREMENT_FILE_EXTENSIONS:
            return fallback, resolved

    raise ValueError("已识别为采购流程，但没有找到可用于采购解析的 Excel/CSV 附件。")
