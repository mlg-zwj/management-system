"""采购工作流环境配置的命令行冒烟检查。"""

from __future__ import annotations

import httpx

from backend.app.config.settings import get_settings


def main() -> int:
    settings = get_settings()
    base_url = settings.procurement_base_url.strip().rstrip("/")
    if not base_url:
        print("PROCUREMENT_BASE_URL is not configured.")
        return 1

    url = f"{base_url}/design/upload/parse"
    try:
        response = httpx.post(
            url,
            data={"sheetType": "steel_plate"},
            files={"file": ("empty.xlsx", b"", "application/octet-stream")},
            timeout=10,
        )
    except httpx.RequestError as exc:
        print(f"Cannot reach procurement backend: {exc}")
        return 1

    if response.status_code == 404:
        print(f"Procurement backend reached, but {url} returned 404.")
        return 1

    print(
        "Procurement backend is reachable. "
        f"{url} returned HTTP {response.status_code}."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
