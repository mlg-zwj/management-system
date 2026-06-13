"""本地配置工具使用的 YAML 发现辅助函数。"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml


def load_yaml_file(path: Path) -> dict[str, Any]:
    with path.open(encoding="utf-8") as yaml_file:
        payload = yaml.safe_load(yaml_file) or {}
    if not isinstance(payload, dict):
        raise ValueError(f"YAML root must be a mapping: {path}")
    return payload


def scan_yaml_files(directory: Path) -> dict[str, dict[str, Any]]:
    documents: dict[str, dict[str, Any]] = {}
    paths = sorted({*directory.glob("*.yaml"), *directory.glob("*.yml")})
    for path in paths:
        documents[path.stem] = load_yaml_file(path)
    return documents
