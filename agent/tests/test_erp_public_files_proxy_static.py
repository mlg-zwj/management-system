from pathlib import Path

from backend.app.routers import erp_public_files


ROOT = Path(__file__).resolve().parents[1]


def test_agent_backend_exposes_public_erp_drawing_proxy() -> None:
    router = (
        ROOT / "backend" / "app" / "routers" / "erp_public_files.py"
    ).read_text(encoding="utf-8")
    app_main = (ROOT / "backend" / "app" / "main.py").read_text(encoding="utf-8")
    router_init = (
        ROOT / "backend" / "app" / "routers" / "__init__.py"
    ).read_text(encoding="utf-8")

    assert 'prefix="/api/procurement-agent"' in router
    assert '"profile/"' in router
    assert '"design/upload/standard-drawing-preview"' in router
    assert '"design/upload/misumi-drawing-preview"' in router
    assert '"entrust/drawing/preview-file/"' in router
    assert "dev-api/" in router
    assert "prod-api/" in router
    assert "trust_env=False" in router
    assert '"x-procurement-token"' in router
    assert '"Authorization"' in router
    assert "entrust_drawings" in router
    assert "FileResponse" in router
    assert "erp_public_files_router" in router_init
    assert "app.include_router(erp_public_files_router)" in app_main


def test_public_erp_drawing_proxy_normalizes_forwarded_tokens() -> None:
    assert erp_public_files._first_token("Bearer erp-user-token", "fallback") == "erp-user-token"
    assert erp_public_files._first_token("", "raw-fallback-token") == "raw-fallback-token"
    assert erp_public_files._first_token("   ", None) is None


def test_public_erp_drawing_proxy_resolves_local_entrust_preview(
    tmp_path: Path,
    monkeypatch,
) -> None:
    drawing_file = tmp_path / "M250238-P4" / "A01-M250238-P4.png"
    drawing_file.parent.mkdir()
    drawing_file.write_bytes(b"preview")
    monkeypatch.setattr(erp_public_files, "_part_drawings_root", lambda: tmp_path)

    resolved = erp_public_files._existing_entrust_drawing_path(
        {
            "mold_code": "M250238-P4",
            "file_name": "A01-M250238-P4.png",
            "file_path": "",
        }
    )

    assert resolved == drawing_file.resolve()
