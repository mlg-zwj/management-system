"""Public ERP drawing file proxy for embedded Agent workbench previews."""

from __future__ import annotations

import mimetypes
import re
from pathlib import Path
from typing import Any
from urllib.parse import quote

import asyncpg
import httpx
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import FileResponse, Response

from backend.app.config.settings import get_settings

router = APIRouter(prefix="/api/procurement-agent", tags=["erp-public-files"])

PUBLIC_ERP_DRAWING_PATH_PREFIXES = (
    "profile/",
    "design/upload/standard-drawing-preview",
    "design/upload/misumi-drawing-preview",
    "entrust/drawing/preview-file/",
)

FORWARDED_FILE_HEADERS = (
    "content-type",
    "content-length",
    "content-disposition",
    "cache-control",
    "etag",
    "last-modified",
)

ENTRUST_PREVIEW_FILE_RE = re.compile(r"^entrust/drawing/preview-file/(\d+)/?$")
PART_DRAWINGS_REL = "uploads/part_drawings"
FALLBACK_DRAWING_EXTENSIONS = {
    ".bmp",
    ".dxf",
    ".dwg",
    ".gif",
    ".jpeg",
    ".jpg",
    ".pdf",
    ".png",
    ".webp",
}


def _erp_base_url() -> str:
    return (get_settings().procurement_base_url or "http://127.0.0.1:9099").strip().rstrip("/")


def _normalize_erp_path(path: str) -> str:
    normalized = path.strip().lstrip("/")
    for prefix in ("dev-api/", "prod-api/"):
        if normalized.startswith(prefix):
            return normalized[len(prefix) :]
    return normalized


def _is_public_drawing_path(path: str) -> bool:
    return any(
        path == prefix.rstrip("/") or path.startswith(prefix)
        for prefix in PUBLIC_ERP_DRAWING_PATH_PREFIXES
    )


def _target_url(path: str) -> str:
    encoded_path = "/".join(quote(segment, safe="") for segment in path.split("/"))
    return f"{_erp_base_url()}/{encoded_path}"


async def _local_entrust_drawing_response(path: str) -> FileResponse | None:
    match = ENTRUST_PREVIEW_FILE_RE.match(path)
    if not match:
        return None
    record = await _entrust_drawing_record(int(match.group(1)))
    if not record or str(record.get("status") or "").strip() != "available":
        return None
    file_path = _existing_entrust_drawing_path(record)
    if file_path is None:
        return None
    file_name = str(record.get("file_name") or "").strip() or file_path.name
    return FileResponse(
        path=file_path,
        filename=file_name,
        media_type=_drawing_media_type(file_path),
    )


async def _entrust_drawing_record(drawing_id: int) -> dict[str, Any] | None:
    settings = get_settings()
    if not str(settings.erp_db_host or "").strip():
        return None

    conn: asyncpg.Connection | None = None
    try:
        conn = await asyncpg.connect(
            host=settings.erp_db_host,
            port=settings.erp_db_port,
            user=settings.erp_db_username,
            password=settings.erp_db_password,
            database=settings.erp_db_database,
            timeout=5.0,
        )
        row = await conn.fetchrow(
            """
            SELECT id, mold_code, part_code, file_name, file_path, status
            FROM entrust_drawings
            WHERE id = $1
            """,
            drawing_id,
        )
    except (OSError, TimeoutError, asyncpg.PostgresError):
        return None
    finally:
        if conn is not None:
            await conn.close()
    return dict(row) if row else None


def _existing_entrust_drawing_path(record: dict[str, Any]) -> Path | None:
    for candidate in _entrust_drawing_candidates(record):
        path = _supported_drawing_path(candidate)
        if path is not None:
            return path
    return None


def _entrust_drawing_candidates(record: dict[str, Any]) -> list[Path]:
    raw_path = str(record.get("file_path") or "").strip()
    file_name = str(record.get("file_name") or "").strip()
    mold_code = str(record.get("mold_code") or "").strip()
    project_no = mold_code.split("-", 1)[0] if mold_code else ""

    candidates: list[Path] = []
    if raw_path:
        path = Path(raw_path)
        if path.is_absolute():
            candidates.append(path)
        else:
            normalized = raw_path.replace("\\", "/").lstrip("/")
            prefix = f"{PART_DRAWINGS_REL}/"
            if normalized.startswith(prefix):
                normalized = normalized[len(prefix) :]
            candidates.append(_part_drawings_root().joinpath(*normalized.split("/")))

    if file_name:
        if mold_code:
            candidates.append(_part_drawings_root() / mold_code / file_name)
        if project_no and project_no != mold_code:
            candidates.append(_part_drawings_root() / project_no / file_name)

    expanded: list[Path] = []
    seen: set[str] = set()
    for candidate in candidates:
        for item in _drawing_extension_candidates(candidate):
            key = str(item)
            if key not in seen:
                seen.add(key)
                expanded.append(item)
    return expanded


def _drawing_extension_candidates(path: Path) -> list[Path]:
    ext = path.suffix.lower()
    if ext == ".dxf":
        return [path, path.with_suffix(".dwg")]
    if ext == ".dwg":
        return [path, path.with_suffix(".dxf")]
    return [path]


def _supported_drawing_path(path: Path) -> Path | None:
    if path.suffix.lower() not in FALLBACK_DRAWING_EXTENSIONS:
        return None
    try:
        resolved = path.resolve()
    except OSError:
        return None
    return resolved if resolved.is_file() else None


def _drawing_media_type(path: Path) -> str:
    ext = path.suffix.lower()
    if ext == ".dxf":
        return "application/dxf"
    if ext == ".dwg":
        return "application/acad"
    return mimetypes.guess_type(path.name)[0] or "application/octet-stream"


def _part_drawings_root() -> Path:
    return Path(__file__).resolve().parents[4] / "uploads" / "part_drawings"


def _outbound_auth_headers(request: Request) -> dict[str, str]:
    token = _first_token(
        request.headers.get("x-procurement-token"),
        request.headers.get("authorization"),
        get_settings().procurement_token,
    )
    if not token:
        return {}
    authorization = f"Bearer {token}"
    return {
        "Authorization": authorization,
        "x-procurement-token": authorization,
    }


def _first_token(*values: str | None) -> str | None:
    for value in values:
        token = _token_value(value)
        if token:
            return token
    return None


def _token_value(value: str | None) -> str | None:
    trimmed = (value or "").strip()
    if not trimmed:
        return None
    scheme, _, token = trimmed.partition(" ")
    if scheme.lower() == "bearer" and token.strip():
        return token.strip()
    return trimmed


@router.get("/{erp_path:path}", include_in_schema=False)
async def proxy_public_erp_drawing_file(erp_path: str, request: Request) -> Response:
    normalized_path = _normalize_erp_path(erp_path)
    if not _is_public_drawing_path(normalized_path):
        raise HTTPException(status_code=404, detail="Not Found")

    local_response = await _local_entrust_drawing_response(normalized_path)
    if local_response is not None:
        return local_response

    async with httpx.AsyncClient(timeout=30.0, follow_redirects=True, trust_env=False) as client:
        response = await client.get(
            _target_url(normalized_path),
            params=request.query_params,
            headers=_outbound_auth_headers(request),
        )

    headers = {
        key: value
        for key in FORWARDED_FILE_HEADERS
        if (value := response.headers.get(key)) is not None
    }
    return Response(content=response.content, status_code=response.status_code, headers=headers)
