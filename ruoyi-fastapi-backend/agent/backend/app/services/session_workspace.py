"""会话工作区存储使用的文件系统路径辅助模块。"""

from __future__ import annotations

import shutil
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True, slots=True)
class SessionWorkspace:
    """解析单个会话的上传、覆盖、临时和清理路径。"""

    workspace_root: Path

    def session_root(self, session_id: str) -> Path:
        return self.workspace_root / str(session_id)

    def uploads_root(self, session_id: str) -> Path:
        return self.session_root(session_id) / "uploads"

    def source_upload_dir(self, session_id: str, *, slot: str, version: int) -> Path:
        return self.uploads_root(session_id) / "source" / slot / f"v{version:03d}"

    def override_upload_dir(self, session_id: str) -> Path:
        return self.uploads_root(session_id) / "overrides"

    def tmp_dir(self, session_id: str) -> Path:
        return self.session_root(session_id) / "tmp"

    def cleanup_session_root(self, session_id: str) -> bool:
        workspace_root = self.workspace_root.resolve()
        session_root = self.session_root(session_id).resolve()
        if session_root == workspace_root or workspace_root not in session_root.parents:
            raise ValueError("Session workspace is outside workspace root.")
        if not session_root.exists():
            return False
        shutil.rmtree(session_root)
        return True
