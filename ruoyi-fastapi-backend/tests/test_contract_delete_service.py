import sys
import types
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, patch

from sqlalchemy.orm import DeclarativeBase

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))
sys.argv = [sys.argv[0]]


class _TestBase(DeclarativeBase):
    pass


config_database_stub = types.ModuleType("config.database")
config_database_stub.Base = _TestBase
sys.modules["config.database"] = config_database_stub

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

project_service_stub = types.ModuleType("module_admin.service.project_service")
project_service_stub.ProjectService = types.SimpleNamespace(_cascade_delete_project_ids=AsyncMock())
sys.modules["module_admin.service.project_service"] = project_service_stub

from module_admin.entity.vo.contract_vo import DeleteContractModel
from module_admin.service.contract_service import ContractService


class _FakeDb:
    def __init__(self):
        self.commit = AsyncMock()


class ContractDeleteServiceTestCase(unittest.IsolatedAsyncioTestCase):
    async def test_delete_contract_services_cascades_projects_before_contract_delete(self):
        db = _FakeDb()
        contracts = [types.SimpleNamespace(id=1, contract_no="CT-01")]
        projects = [types.SimpleNamespace(id=11), types.SimpleNamespace(id=12)]

        with (
            patch("module_admin.service.contract_service.ContractDao.get_contract_list_by_ids", AsyncMock(return_value=contracts)),
            patch("module_admin.service.contract_service.ProjectDao.get_projects_by_contracts", AsyncMock(return_value=projects)),
            patch("module_admin.service.contract_service.ContractDao.delete_contract_relations_by_contract_ids", AsyncMock()) as delete_relations_mock,
            patch("module_admin.service.contract_service.ContractDao.delete_contract_dao", AsyncMock()) as delete_contract_mock,
            patch("module_admin.service.project_service.ProjectService._cascade_delete_project_ids", AsyncMock()) as cascade_projects_mock,
        ):
            await ContractService.delete_contract_services(db, DeleteContractModel(ids="1"))

        cascade_projects_mock.assert_awaited_once_with(db, [11, 12])
        delete_relations_mock.assert_awaited_once_with(db, [1])
        delete_contract_mock.assert_awaited_once_with(db, [1])
        db.commit.assert_awaited_once()


if __name__ == "__main__":
    unittest.main()
