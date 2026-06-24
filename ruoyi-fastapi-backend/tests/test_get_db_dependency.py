import sys
from pathlib import Path

import pytest

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))
sys.argv = [sys.argv[0]]

from config import get_db as get_db_module


class FakeSession:
    def __init__(self) -> None:
        self.rollback_count = 0

    async def execute(self, _statement):
        return None

    async def rollback(self) -> None:
        self.rollback_count += 1


class FakeSessionContext:
    def __init__(self, session: FakeSession) -> None:
        self.session = session

    async def __aenter__(self) -> FakeSession:
        return self.session

    async def __aexit__(self, exc_type, exc, tb) -> bool:
        return False


@pytest.mark.asyncio
async def test_get_db_route_exception_rolls_back_without_retrying_yield(monkeypatch) -> None:
    session = FakeSession()
    monkeypatch.setattr(get_db_module, "AsyncSessionLocal", lambda: FakeSessionContext(session))

    dependency = get_db_module.get_db()
    yielded_session = await dependency.__anext__()

    assert yielded_session is session

    with pytest.raises(RuntimeError, match="route failed"):
        await dependency.athrow(RuntimeError("route failed"))

    assert session.rollback_count == 1
