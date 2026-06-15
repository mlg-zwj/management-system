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


config_database_stub = types.ModuleType('config.database')
config_database_stub.Base = _TestBase
config_database_stub.async_engine = None
sys.modules['config.database'] = config_database_stub

from module_entrust.service.todo_service import (
    _todo_matches_inquiry_response,
    _todo_matches_order_accept,
)


class _Todo:
    def __init__(self, *, ref_type, ref_id, payload):
        self.ref_type = ref_type
        self.ref_id = ref_id
        self.payload = payload


def test_todo_matches_inquiry_response_by_inquiry_ref_id():
    todo = _Todo(ref_type='invitation', ref_id=12, payload={'projectNo': 'E26-0007'})
    assert _todo_matches_inquiry_response(todo, inquiry_id=12, invitation_id=99) is True


def test_todo_matches_inquiry_response_by_invitation_ref_id():
    todo = _Todo(ref_type='invitation', ref_id=99, payload={'projectNo': 'E26-0007'})
    assert _todo_matches_inquiry_response(todo, inquiry_id=12, invitation_id=99) is True


def test_todo_matches_inquiry_response_by_payload_inquiry_id():
    todo = _Todo(ref_type='invitation', ref_id=0, payload={'inquiryId': 12, 'projectNo': 'E26-0007'})
    assert _todo_matches_inquiry_response(todo, inquiry_id=12, invitation_id=99) is True


def test_todo_matches_order_accept_by_ref_id():
    todo = _Todo(ref_type='order', ref_id=160, payload={'orderNo': 'EO-1781501738-0160'})
    assert _todo_matches_order_accept(todo, order_id=160) is True


def test_todo_matches_order_accept_by_payload_order_id():
    todo = _Todo(ref_type='order', ref_id=0, payload={'orderId': 160})
    assert _todo_matches_order_accept(todo, order_id=160) is True
