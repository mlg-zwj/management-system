"""DWG 到 DXF 的转换集成。

该服务定位 ODA File Converter 可执行文件，并在工作区临时目录中运行，
让上传的 DWG 文件可作为 DXF 被后续流程消费。
"""

from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path
from uuid import uuid4

from backend.app.config.settings import Settings

try:
    import winreg
except ImportError:  # pragma: no cover - Windows-only registry lookup
    winreg = None  # type: ignore[assignment]


ODA_FILE_CONVERTER_ENV = "ODA_FILE_CONVERTER_PATH"
DEFAULT_ODA_PATHS = [
    r"C:\Program Files\ODA\ODAFileConverter 26.7.0\ODAFileConverter.exe",
    r"C:\Program Files\ODA\ODAFileConverter\ODAFileConverter.exe",
    r"C:\Program Files\ODA\ODAFileConverter.exe",
]


class DwgConversionError(RuntimeError):
    pass


def _read_registry_env(name: str) -> str | None:
    if winreg is None:
        return None
    registry_locations = [
        (winreg.HKEY_CURRENT_USER, "Environment"),
        (
            winreg.HKEY_LOCAL_MACHINE,
            r"SYSTEM\CurrentControlSet\Control\Session Manager\Environment",
        ),
    ]
    for hive, key_path in registry_locations:
        try:
            key = winreg.OpenKey(hive, key_path, 0, winreg.KEY_READ)
            value, _ = winreg.QueryValueEx(key, name)
            winreg.CloseKey(key)
        except OSError:
            continue
        if value:
            return str(value)
    return None


def resolve_oda_converter_path(configured_path: str | None = None) -> Path | None:
    candidates = [
        configured_path,
        os.environ.get(ODA_FILE_CONVERTER_ENV),
        _read_registry_env(ODA_FILE_CONVERTER_ENV),
        *DEFAULT_ODA_PATHS,
    ]
    for candidate in candidates:
        if not candidate:
            continue
        path = Path(str(candidate)).expanduser()
        if path.exists() and path.is_file():
            return path
    return None


class DwgConverter:
    """使用已校验路径执行 ODA 转换，并提供清晰的失败信息。"""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings

    def convert_to_dxf(
        self,
        *,
        input_dwg: Path,
        output_dxf: Path,
        temp_root: Path,
        output_version: str = "ACAD2018",
    ) -> Path:
        oda_path = resolve_oda_converter_path(self._settings.oda_file_converter_path)
        if oda_path is None:
            raise DwgConversionError(
                "未找到 ODAFileConverter.exe，请配置 ODA_FILE_CONVERTER_PATH 后再上传 DWG。"
            )
        input_dwg = input_dwg.resolve()
        output_dxf = output_dxf.resolve()
        if not input_dwg.exists():
            raise DwgConversionError(f"DWG 输入文件不存在: {input_dwg}")

        temp_output_dir = temp_root / f"dwg2dxf_{input_dwg.stem}_{uuid4().hex}"
        temp_output_dir.mkdir(parents=True, exist_ok=True)
        output_dxf.parent.mkdir(parents=True, exist_ok=True)

        command = [
            str(oda_path),
            str(input_dwg.parent),
            str(temp_output_dir),
            output_version,
            "DXF",
            "0",
            "1",
        ]
        startupinfo = None
        creationflags = 0
        if os.name == "nt":
            startupinfo = subprocess.STARTUPINFO()
            startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
            startupinfo.wShowWindow = 0
            creationflags = subprocess.CREATE_NO_WINDOW

        try:
            completed = subprocess.run(
                command,
                check=False,
                capture_output=True,
                text=True,
                timeout=self._settings.dwg_conversion_timeout_seconds,
                startupinfo=startupinfo,
                creationflags=creationflags,
            )
            if completed.returncode != 0:
                raise DwgConversionError(
                    "DWG 转 DXF 失败，"
                    f"ODA 返回码 {completed.returncode}: {completed.stderr or completed.stdout}"
                )
            generated = temp_output_dir / f"{input_dwg.stem}.dxf"
            if not generated.exists():
                names = ", ".join(path.name for path in temp_output_dir.iterdir())
                raise DwgConversionError(f"DWG 转 DXF 未生成目标文件，输出目录内容: {names}")
            if output_dxf.exists():
                output_dxf.unlink()
            shutil.move(str(generated), str(output_dxf))
            return output_dxf
        except subprocess.TimeoutExpired as exc:
            raise DwgConversionError(
                f"DWG 转 DXF 超时: {self._settings.dwg_conversion_timeout_seconds}s"
            ) from exc
        finally:
            shutil.rmtree(temp_output_dir, ignore_errors=True)
