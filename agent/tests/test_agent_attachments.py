from __future__ import annotations

from dataclasses import dataclass

from backend.app.agent import attachments


@dataclass
class _Attachment:
    file_id: str | None = None
    relative_path: str | None = None


@dataclass
class _Snapshot:
    state: dict


def test_resolve_attachment_path_accepts_absolute_path(tmp_path) -> None:
    source = tmp_path / "order.xlsx"
    source.write_text("x", encoding="utf-8")

    resolved = attachments.resolve_attachment_path(
        _Snapshot(state={}),
        _Attachment(relative_path=str(source)),
        workspace_root=tmp_path,
    )

    assert resolved == source


def test_resolve_attachment_path_uses_uploaded_file_effective_path(tmp_path) -> None:
    source = tmp_path / "uploads" / "converted.xlsx"
    source.parent.mkdir()
    source.write_text("x", encoding="utf-8")
    snapshot = _Snapshot(
        state={
            "uploaded_files": [
                {
                    "file_id": "file-1",
                    "relative_path": "uploads/original.xls",
                    "effective_relative_path": "uploads/converted.xlsx",
                }
            ]
        }
    )

    resolved = attachments.resolve_attachment_path(
        snapshot,
        _Attachment(file_id="file-1"),
        workspace_root=tmp_path,
    )

    assert resolved == source


def test_path_candidates_keep_workspace_root_fallback(tmp_path) -> None:
    candidates = attachments.path_candidates("uploads/order.xlsx", workspace_root=tmp_path)

    assert candidates[-1] == tmp_path / "uploads" / "order.xlsx"
