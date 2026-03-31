import sys
import types
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from sqlalchemy.orm import DeclarativeBase

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))
sys.argv = [sys.argv[0]]


class _TestBase(DeclarativeBase):
    pass


config_database_stub = types.ModuleType('config.database')
config_database_stub.Base = _TestBase
sys.modules['config.database'] = config_database_stub

loguru_stub = types.ModuleType('loguru')
loguru_stub.logger = SimpleNamespace(
    info=lambda *args, **kwargs: None,
    error=lambda *args, **kwargs: None,
    warning=lambda *args, **kwargs: None,
    debug=lambda *args, **kwargs: None,
    exception=lambda *args, **kwargs: None,
    add=lambda *args, **kwargs: None,
    remove=lambda *args, **kwargs: None,
)
sys.modules['loguru'] = loguru_stub
loguru_logger_stub = types.ModuleType('loguru._logger')
loguru_logger_stub.Logger = object
sys.modules['loguru._logger'] = loguru_logger_stub

page_util_stub = types.ModuleType('utils.page_util')
page_util_stub.PageUtil = SimpleNamespace(paginate=AsyncMock())
sys.modules['utils.page_util'] = page_util_stub

common_util_stub = types.ModuleType('utils.common_util')
common_util_stub.CamelCaseUtil = SimpleNamespace(transform_result=lambda value: value)
sys.modules['utils.common_util'] = common_util_stub

excel_util_stub = types.ModuleType('utils.excel_util')
excel_util_stub.ExcelUtil = SimpleNamespace(export_list2excel=lambda *args, **kwargs: b'')
sys.modules['utils.excel_util'] = excel_util_stub

fastapi_stub = types.ModuleType('fastapi')
fastapi_stub.UploadFile = object
sys.modules['fastapi'] = fastapi_stub

from module_admin.entity.vo.contract_vo import DeleteContractModel
from module_admin.entity.vo.mold_vo import DeleteMoldModel
from module_admin.entity.vo.project_vo import DeleteProjectModel
from module_admin.service.contract_service import ContractService
from module_admin.service.mold_service import MoldService
from module_admin.service.project_service import ProjectService


class ContractServiceDeleteCascadeTestCase(unittest.IsolatedAsyncioTestCase):
    async def test_delete_contract_services_cascades_to_projects_molds_and_parts(self):
        db = SimpleNamespace(commit=AsyncMock())
        contracts = [SimpleNamespace(id=1, contract_no='HT-001')]
        projects = [SimpleNamespace(id=11), SimpleNamespace(id=12)]
        molds = [SimpleNamespace(id=101), SimpleNamespace(id=102)]

        with (
            patch('module_admin.service.contract_service.ContractDao.get_contract_list_by_ids', AsyncMock(return_value=contracts)) as get_contracts,
            patch('module_admin.service.contract_service.ProjectDao.get_projects_by_contracts', AsyncMock(return_value=projects)) as get_projects,
            patch('module_admin.service.contract_service.MoldDao.get_molds_by_project_ids', AsyncMock(return_value=molds)) as get_molds,
            patch('module_admin.service.contract_service.PartDao.delete_parts_by_mold_ids_hard', AsyncMock()) as delete_parts,
            patch('module_admin.service.contract_service.MoldDao.delete_mold_amounts_by_relation_ids', AsyncMock()) as delete_amounts,
            patch('module_admin.service.contract_service.MoldDao.delete_mold_dao', AsyncMock()) as delete_molds,
            patch('module_admin.service.contract_service.ProjectDao.delete_project_dao', AsyncMock()) as delete_projects,
            patch('module_admin.service.contract_service.ContractDao.delete_contract_relations_by_contract_ids', AsyncMock()) as delete_relations,
            patch('module_admin.service.contract_service.ContractDao.delete_contract_dao', AsyncMock()) as delete_contracts,
        ):
            await ContractService.delete_contract_services(db, DeleteContractModel(ids='1'))

        get_contracts.assert_awaited_once_with(db, [1])
        get_projects.assert_awaited_once_with(db, contract_ids=[1], contract_nos=['HT-001'])
        get_molds.assert_awaited_once_with(db, [11, 12])
        delete_parts.assert_awaited_once_with(db, [101, 102])
        delete_amounts.assert_awaited_once_with(db, contract_ids=[1], project_ids=[11, 12], mold_ids=[101, 102])
        delete_molds.assert_awaited_once_with(db, [101, 102])
        delete_projects.assert_awaited_once_with(db, [11, 12])
        delete_relations.assert_awaited_once_with(db, [1])
        delete_contracts.assert_awaited_once_with(db, [1])
        db.commit.assert_awaited_once()

    async def test_delete_contract_services_skips_when_ids_empty(self):
        db = SimpleNamespace(commit=AsyncMock())

        with patch('module_admin.service.contract_service.ContractDao.delete_contract_dao', AsyncMock()) as delete_contracts:
            await ContractService.delete_contract_services(db, DeleteContractModel(ids=''))

        delete_contracts.assert_not_called()
        db.commit.assert_not_called()


class ProjectServiceDeleteCascadeTestCase(unittest.IsolatedAsyncioTestCase):
    async def test_delete_project_services_cascades_to_molds_parts_amounts_and_packages(self):
        db = SimpleNamespace(commit=AsyncMock())
        molds = [SimpleNamespace(id=201), SimpleNamespace(id=202)]

        with (
            patch('module_admin.service.project_service.MoldDao.get_molds_by_project_ids', AsyncMock(return_value=molds)) as get_molds,
            patch('module_admin.service.project_service.PartDao.delete_parts_by_mold_ids_hard', AsyncMock()) as delete_parts,
            patch('module_admin.service.project_service.MoldDao.delete_mold_amounts_by_relation_ids', AsyncMock()) as delete_amounts,
            patch('module_admin.service.project_service.MoldDao.delete_mold_dao', AsyncMock()) as delete_molds,
            patch('module_admin.service.project_service.OutsourcePackageOrderDao.delete_outsource_packages_by_project_ids', AsyncMock()) as delete_packages,
            patch('module_admin.service.project_service.ProjectDao.delete_project_dao', AsyncMock()) as delete_projects,
        ):
            await ProjectService.delete_project_services(db, DeleteProjectModel(ids='11,12'))

        get_molds.assert_awaited_once_with(db, [11, 12])
        delete_parts.assert_awaited_once_with(db, [201, 202])
        delete_amounts.assert_awaited_once_with(db, project_ids=[11, 12], mold_ids=[201, 202])
        delete_molds.assert_awaited_once_with(db, [201, 202])
        delete_packages.assert_awaited_once_with(db, [11, 12])
        delete_projects.assert_awaited_once_with(db, [11, 12])
        db.commit.assert_awaited_once()

    async def test_delete_project_services_skips_when_ids_empty(self):
        db = SimpleNamespace(commit=AsyncMock())

        with patch('module_admin.service.project_service.ProjectDao.delete_project_dao', AsyncMock()) as delete_projects:
            await ProjectService.delete_project_services(db, DeleteProjectModel(ids=''))

        delete_projects.assert_not_called()
        db.commit.assert_not_called()


class MoldServiceDeleteCascadeTestCase(unittest.IsolatedAsyncioTestCase):
    async def test_delete_mold_services_cascades_to_parts_and_amounts(self):
        db = SimpleNamespace(commit=AsyncMock())

        with (
            patch('module_admin.service.mold_service.PartDao.delete_parts_by_mold_ids_hard', AsyncMock()) as delete_parts,
            patch('module_admin.service.mold_service.MoldDao.delete_mold_amounts_by_relation_ids', AsyncMock()) as delete_amounts,
            patch('module_admin.service.mold_service.MoldDao.delete_mold_dao', AsyncMock()) as delete_molds,
        ):
            await MoldService.delete_mold_services(db, DeleteMoldModel(ids='21,22'))

        delete_parts.assert_awaited_once_with(db, [21, 22])
        delete_amounts.assert_awaited_once_with(db, mold_ids=[21, 22])
        delete_molds.assert_awaited_once_with(db, [21, 22])
        db.commit.assert_awaited_once()

    async def test_delete_mold_services_skips_when_ids_empty(self):
        db = SimpleNamespace(commit=AsyncMock())

        with patch('module_admin.service.mold_service.MoldDao.delete_mold_dao', AsyncMock()) as delete_molds:
            await MoldService.delete_mold_services(db, DeleteMoldModel(ids=''))

        delete_molds.assert_not_called()
        db.commit.assert_not_called()
