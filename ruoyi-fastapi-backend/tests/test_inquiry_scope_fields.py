import sys
import types
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))
sys.argv = [sys.argv[0]]

from sqlalchemy.orm import DeclarativeBase


class _TestBase(DeclarativeBase):
    pass


config_database_stub = types.ModuleType('config.database')
config_database_stub.Base = _TestBase
sys.modules['config.database'] = config_database_stub

from module_entrust.service.inquiry_service import InquiryService


def test_scope_fields_from_json_single_item():
    mold_no, part_no, part_name, items = InquiryService._scope_fields_from_json([
        {'mold_code': 'M250238-P4', 'part_no': 'UP-02', 'part_name': '上模座'},
    ])
    assert mold_no == 'M250238-P4'
    assert part_no == 'UP-02'
    assert part_name == '上模座'
    assert len(items) == 1


def test_scope_fields_from_json_multiple_items_no_primary():
    mold_no, part_no, part_name, items = InquiryService._scope_fields_from_json([
        {'mold_code': 'M250238-P4', 'part_no': 'UP-02'},
        {'mold_code': 'M250250-P4', 'part_no': 'UB-08'},
    ])
    assert mold_no == ''
    assert part_no == ''
    assert len(items) == 2
