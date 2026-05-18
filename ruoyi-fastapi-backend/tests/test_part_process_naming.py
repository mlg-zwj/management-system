import sys
import types
from pathlib import Path

from sqlalchemy.orm import DeclarativeBase

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))
sys.argv = [sys.argv[0]]


class _TestBase(DeclarativeBase):
    pass


loguru_stub = types.ModuleType("loguru")
loguru_stub.logger = types.SimpleNamespace(
    info=lambda *args, **kwargs: None,
    error=lambda *args, **kwargs: None,
    warning=lambda *args, **kwargs: None,
    debug=lambda *args, **kwargs: None,
    exception=lambda *args, **kwargs: None,
    add=lambda *args, **kwargs: None,
    remove=lambda *args, **kwargs: None,
)
sys.modules["loguru"] = loguru_stub

log_util_stub = types.ModuleType("utils.log_util")
log_util_stub.logger = loguru_stub.logger
sys.modules["utils.log_util"] = log_util_stub

config_database_stub = types.ModuleType("config.database")
config_database_stub.Base = _TestBase
sys.modules["config.database"] = config_database_stub

from module_admin.service.part_service import PartService


def test_json_part_process_no_uses_mold_and_part():
    assert PartService._build_json_part_process_no('DIE-01', 'M250238-P4') == 'GY-M250238-P4-DIE-01'


def test_json_part_process_name_uses_mold_part_and_name():
    assert (
        PartService._build_json_part_process_name('DIE-01', 'M250238-P4', '下模板')
        == 'M250238-P4 / DIE-01 / 下模板 工艺路线'
    )


def test_json_part_process_name_omits_missing_part_name():
    assert (
        PartService._build_json_part_process_name('DIE-01', 'M250238-P4', None)
        == 'M250238-P4 / DIE-01 工艺路线'
    )
