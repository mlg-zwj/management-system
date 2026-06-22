"""上传规划和源文件元数据标准化。

本模块负责识别上传的 CAD/采购文件，选择稳定的工作区路径，
为源文件槽位生成版本，并记录 DWG 输入的转换元数据。
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Protocol

from backend.app.services.session_state import SessionSnapshot
from backend.app.services.session_workspace import SessionWorkspace

SOURCE_FILE_EXTENSIONS = {
    ".dxf": ("2d", "two_d"),
    ".dwg": ("2d", "two_d"),
    ".prt": ("3d", "three_d"),
    ".xls": ("procurement", "procurement"),
    ".xlsx": ("procurement", "procurement"),
    ".csv": ("procurement", "procurement"),
}
THREE_D_AUX_EXTENSIONS = {".stp", ".step"}
UPLOAD_PURPOSE_SOURCE = "source"
UPLOAD_PURPOSE_OVERRIDE = "override"


class DwgConverterProtocol(Protocol):
    """转换器接口，用于避免上传接收逻辑耦合到具体实现。"""

    def convert_to_dxf(
        self,
        *,
        input_dwg: Path,
        output_dxf: Path,
        temp_root: Path,
        output_version: str = "ACAD2018",
    ) -> Path:
        ...


@dataclass(frozen=True, slots=True)
class UploadTargetPlan:
    file_id: str
    purpose: str
    original_filename: str
    stored_filename: str
    target_path: Path
    file_role: str
    source_slot: str | None
    source_version: int | None
    replaces_file_id: str | None


class SourceFileIntake:
    """为上传文件落盘和会话状态更新做准备。"""

    def __init__(
        self,
        *,
        workspace: SessionWorkspace,
        dwg_converter: DwgConverterProtocol,
    ) -> None:
        self._workspace = workspace
        self._dwg_converter = dwg_converter

    def plan_upload(
        self,
        *,
        snapshot: SessionSnapshot,
        file_id: str,
        original_filename: str,
        safe_filename: str,
        purpose: str,
    ) -> UploadTargetPlan:
        purpose = self._normalize_purpose(purpose)
        extension = Path(safe_filename).suffix.lower()
        file_role, source_slot = self._classify_extension(extension)

        # 源文件上传先归入稳定的逻辑槽位，便于后续普通附件能力复用：
        # DXF/DWG -> two_d，PRT -> three_d。
        if purpose == UPLOAD_PURPOSE_SOURCE and source_slot is not None:
            version = self._next_source_version(snapshot, source_slot)
            stored_filename = self._source_stored_filename(
                role=file_role,
                version=version,
                safe_filename=safe_filename,
            )
            target_dir = self._workspace.source_upload_dir(
                str(snapshot.id),
                slot=source_slot,
                version=version,
            )
            target_path = target_dir / stored_filename
            current = self._current_source_file(snapshot, source_slot)
            replaces_file_id = str(current.get("file_id")) if current else None
            # 同一槽位再次上传会生成新版本，并记录它替换了哪个文件。
            return UploadTargetPlan(
                file_id=file_id,
                purpose=purpose,
                original_filename=original_filename,
                stored_filename=stored_filename,
                target_path=target_path,
                file_role=file_role,
                source_slot=source_slot,
                source_version=version,
                replaces_file_id=replaces_file_id,
            )

        # 覆盖类上传不改变当前 source_files 记忆。
        stored_filename = f"{file_id}_{safe_filename}"
        target_path = self._workspace.override_upload_dir(str(snapshot.id)) / stored_filename
        return UploadTargetPlan(
            file_id=file_id,
            purpose=UPLOAD_PURPOSE_OVERRIDE,
            original_filename=original_filename,
            stored_filename=stored_filename,
            target_path=target_path,
            file_role=file_role,
            source_slot=None,
            source_version=None,
            replaces_file_id=None,
        )

    def build_metadata(
        self,
        *,
        plan: UploadTargetPlan,
        session_id: str,
        size_bytes: int,
        content_type: str | None,
    ) -> dict[str, Any]:
        target_path = plan.target_path
        metadata: dict[str, Any] = {
            "file_id": plan.file_id,
            "original_filename": plan.original_filename,
            "stored_filename": plan.stored_filename,
            "relative_path": target_path.as_posix(),
            "effective_filename": plan.stored_filename,
            "effective_relative_path": target_path.as_posix(),
            "size_bytes": size_bytes,
            "content_type": content_type,
            "upload_purpose": plan.purpose,
            "file_role": plan.file_role,
            "source_slot": plan.source_slot,
            "source_version": plan.source_version,
            "replaces_file_id": plan.replaces_file_id,
        }
        if target_path.suffix.lower() == ".dwg" and plan.source_slot == "two_d":
            # 原始 DWG 仍然保留记录，effective_* 指向接收阶段转换出来的 DXF。
            output_path = target_path.with_suffix(".dxf")
            converted = self._dwg_converter.convert_to_dxf(
                input_dwg=target_path,
                output_dxf=output_path,
                temp_root=self._workspace.tmp_dir(session_id),
            )
            metadata["effective_filename"] = converted.name
            metadata["effective_relative_path"] = converted.as_posix()
            metadata["conversion"] = {
                "status": "converted",
                "source": "dwg",
                "target": "dxf",
                "output_path": converted.as_posix(),
            }
        return metadata

    def state_patch_for_upload(
        self,
        *,
        snapshot: SessionSnapshot,
        metadata: dict[str, Any],
    ) -> dict[str, Any]:
        if metadata.get("upload_purpose") != UPLOAD_PURPOSE_SOURCE:
            return {}

        # 这个状态变更保留会话内的权威文件清单，供普通附件能力复用。
        source_slot = metadata.get("source_slot")
        uploaded_files = [
            *self._list_dicts(snapshot.state.get("uploaded_files")),
            metadata,
        ]
        source_files = {
            **self._dict_of_dicts(snapshot.state.get("source_files")),
        }
        versions = {
            **self._dict_of_ints(snapshot.state.get("source_file_versions")),
        }
        if isinstance(source_slot, str) and source_slot:
            source_files[source_slot] = metadata
            version = metadata.get("source_version")
            if isinstance(version, int):
                versions[source_slot] = version
        file_kind = self._file_kind_from_sources(source_files)
        return {
            "uploaded_files": uploaded_files,
            "source_files": source_files,
            "source_file_versions": versions,
            "latest_file": metadata,
            "file_kind": file_kind,
            "status": "file_uploaded",
        }

    def _normalize_purpose(self, purpose: str) -> str:
        return purpose if purpose in {UPLOAD_PURPOSE_SOURCE, UPLOAD_PURPOSE_OVERRIDE} else "source"

    def _classify_extension(self, extension: str) -> tuple[str, str | None]:
        if extension in SOURCE_FILE_EXTENSIONS:
            return SOURCE_FILE_EXTENSIONS[extension]
        if extension in THREE_D_AUX_EXTENSIONS:
            return "3d", None
        return "auxiliary", None

    def _next_source_version(self, snapshot: SessionSnapshot, source_slot: str) -> int:
        versions = self._dict_of_ints(snapshot.state.get("source_file_versions"))
        return versions.get(source_slot, 0) + 1

    def _source_stored_filename(self, *, role: str, version: int, safe_filename: str) -> str:
        return f"{role}_v{version:03d}_{safe_filename}"

    def _current_source_file(
        self,
        snapshot: SessionSnapshot,
        source_slot: str,
    ) -> dict[str, Any] | None:
        source_files = self._dict_of_dicts(snapshot.state.get("source_files"))
        current = source_files.get(source_slot)
        return current if isinstance(current, dict) else None

    def _file_kind_from_sources(self, source_files: dict[str, dict[str, Any]]) -> str | None:
        has_2d = "two_d" in source_files
        has_3d = "three_d" in source_files
        if has_2d and has_3d:
            return "3d"
        if has_2d:
            return "2d"
        if has_3d:
            return "3d_pending_2d"
        return None

    def _list_dicts(self, value: Any) -> list[dict[str, Any]]:
        if not isinstance(value, list):
            return []
        return [item for item in value if isinstance(item, dict)]

    def _dict_of_dicts(self, value: Any) -> dict[str, dict[str, Any]]:
        if not isinstance(value, dict):
            return {}
        return {str(key): item for key, item in value.items() if isinstance(item, dict)}

    def _dict_of_ints(self, value: Any) -> dict[str, int]:
        if not isinstance(value, dict):
            return {}
        result: dict[str, int] = {}
        for key, item in value.items():
            if isinstance(item, int):
                result[str(key)] = item
        return result
