from pathlib import Path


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
    assert "erp_public_files_router" in router_init
    assert "app.include_router(erp_public_files_router)" in app_main
