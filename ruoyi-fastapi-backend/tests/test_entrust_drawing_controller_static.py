from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_entrust_drawing_preview_file_is_public_readonly() -> None:
    source = (
        ROOT / "module_entrust" / "controller" / "drawing_controller.py"
    ).read_text(encoding="utf-8")

    assert "PreAuthDependency(" in source
    assert "exclude_routes=" in source
    assert "'/entrust/drawing/preview-file/{drawing_id}'" in source
    assert "'methods': ['GET']" in source
