"""Public ERP drawing file proxy for embedded Agent workbench previews."""

from __future__ import annotations

from urllib.parse import quote

import httpx
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import Response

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


@router.get("/{erp_path:path}", include_in_schema=False)
async def proxy_public_erp_drawing_file(erp_path: str, request: Request) -> Response:
    normalized_path = _normalize_erp_path(erp_path)
    if not _is_public_drawing_path(normalized_path):
        raise HTTPException(status_code=404, detail="Not Found")

    async with httpx.AsyncClient(timeout=30.0, follow_redirects=True, trust_env=False) as client:
        response = await client.get(_target_url(normalized_path), params=request.query_params)

    headers = {
        key: value
        for key in FORWARDED_FILE_HEADERS
        if (value := response.headers.get(key)) is not None
    }
    return Response(content=response.content, status_code=response.status_code, headers=headers)
