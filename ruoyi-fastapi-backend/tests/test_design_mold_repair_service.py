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


config_database_stub = types.ModuleType('config.database')
config_database_stub.Base = _TestBase
sys.modules['config.database'] = config_database_stub

common_util_stub = types.ModuleType('utils.common_util')
common_util_stub.CamelCaseUtil = types.SimpleNamespace(transform_result=lambda value: value)
common_util_stub.SnakeCaseUtil = types.SimpleNamespace(transform_result=lambda value: value)
common_util_stub.SqlalchemyUtil = types.SimpleNamespace(get_server_default_null=lambda *args, **kwargs: None)
common_util_stub.bytes2human = lambda value: value
sys.modules['utils.common_util'] = common_util_stub

loguru_stub = types.ModuleType('loguru')
loguru_stub.logger = types.SimpleNamespace(
    info=lambda *args, **kwargs: None,
    error=lambda *args, **kwargs: None,
    warning=lambda *args, **kwargs: None,
    debug=lambda *args, **kwargs: None,
    exception=lambda *args, **kwargs: None,
    add=lambda *args, **kwargs: None,
    remove=lambda *args, **kwargs: None,
)
sys.modules['loguru'] = loguru_stub

log_util_stub = types.ModuleType('utils.log_util')
log_util_stub.logger = loguru_stub.logger
sys.modules['utils.log_util'] = log_util_stub

pydantic_validation_stub = types.ModuleType('pydantic_validation_decorator')
pydantic_validation_stub.NotBlank = lambda *args, **kwargs: (lambda func: func)
pydantic_validation_stub.Network = lambda *args, **kwargs: (lambda func: func)
pydantic_validation_stub.Pattern = lambda *args, **kwargs: (lambda func: func)
pydantic_validation_stub.Size = lambda *args, **kwargs: (lambda func: func)
pydantic_validation_stub.Xss = lambda *args, **kwargs: (lambda func: func)
sys.modules['pydantic_validation_decorator'] = pydantic_validation_stub

fastapi_stub = types.ModuleType('fastapi')
fastapi_stub.UploadFile = object
sys.modules['fastapi'] = fastapi_stub

mold_repair_toolkit_stub = types.ModuleType('mold_repair_toolkit')
compare_runner_stub = types.ModuleType('mold_repair_toolkit.compare_runner')
compare_runner_stub.CHANGE_TYPE_LABELS = {
    '修改': '修改',
    '添加': '添加',
    '删除': '删除',
}
compare_runner_stub.extract_factory_model = lambda filename: Path(filename).stem.split('-修改')[0]
compare_runner_stub.run_mold_repair_compare = lambda *args, **kwargs: {}
sys.modules['mold_repair_toolkit'] = mold_repair_toolkit_stub
sys.modules['mold_repair_toolkit.compare_runner'] = compare_runner_stub

production_exception_service_stub = types.ModuleType('module_admin.service.production_exception_service')


class _ProductionExceptionService:
    @classmethod
    async def add_production_exception_services(cls, db, payload):
        return {'id': 0}


production_exception_service_stub.ProductionExceptionService = _ProductionExceptionService
sys.modules['module_admin.service.production_exception_service'] = production_exception_service_stub

from module_admin.service.design_mold_repair_service import DesignMoldRepairService


class DesignMoldRepairServiceTestCase(unittest.IsolatedAsyncioTestCase):
    async def test_process_upload_passes_original_filename_mold_no_to_compare_runner(self):
        upload_file = types.SimpleNamespace(filename='6ac8d9a56c0b4b21b10305dca89ba615_M250237-P9-修改.dxf')

        def fake_compare(new_dxf, old_dir, output_root, skip_vision=False, factory_model=None):
            return {
                'success': True,
                'factory_model': factory_model,
                'old_dxf': None,
                'summary': {'修改': 1, '添加': 0, '删除': 0},
                'items': [
                    {
                        'part_key': 'U2-0A2-M250237-P9',
                        'part_no': 'U2-0A2',
                        'change_type': '修改',
                    }
                ],
            }

        with (
            patch.object(
                DesignMoldRepairService,
                '_save_upload_file',
                AsyncMock(return_value='uploads/mold_repair/1/1780659245_M250237-P9-修改.dxf'),
            ),
            patch(
                'module_admin.service.design_mold_repair_service.run_mold_repair_compare',
                side_effect=fake_compare,
            ) as compare_runner,
            patch.object(DesignMoldRepairService, '_create_exceptions', AsyncMock(return_value=[])),
            patch.object(DesignMoldRepairService, '_archive_uploaded_dxf'),
        ):
            result = await DesignMoldRepairService.process_mold_repair_upload_services(
                db=object(),
                upload_file=upload_file,
                user_id=1,
                user_name='admin',
                skip_vision=True,
            )

        self.assertEqual(compare_runner.call_args.args[3], True)
        self.assertEqual(compare_runner.call_args.args[4], 'M250237-P9')
        self.assertEqual(result.factory_model, 'M250237-P9')
        self.assertEqual(result.file_name, 'M250237-P9-修改.dxf')

    async def test_create_exceptions_keeps_item_rows_and_cleans_uuid_prefix(self):
        report = {
            'factory_model': '6ac8d9a56c0b4b21b10305dca89ba615_M250237-P9-_',
            'summary': {'修改': 1, '添加': 0, '删除': 0},
            'items': [
                {
                    'part_key': 'U2-0A2-M250237-P9',
                    'part_no': 'U2-0A2',
                    'change_type': '修改',
                    'summary': '设计上传修模改模：零件 U2-0A2-M250237-P9 发生修改。',
                    'material': '未识别',
                }
            ],
        }

        with patch(
            'module_admin.service.design_mold_repair_service.ProductionExceptionService.add_production_exception_services',
            AsyncMock(return_value={'id': 142}),
        ) as add_exception:
            created = await DesignMoldRepairService._create_exceptions(
                db=object(),
                report=report,
                file_name='6ac8d9a56c0b4b21b10305dca89ba615_M250237-P9-修改.dxf',
                owner_user='admin',
            )

        payload = add_exception.await_args.args[1]
        self.assertEqual(payload.mold_no, 'M250237-P9')
        self.assertEqual(payload.part_no, 'U2-0A2')
        self.assertEqual(payload.part_id, 'U2-0A2')
        self.assertEqual(payload.object_type, 'part')
        self.assertEqual(payload.object_no, 'U2-0A2')
        self.assertEqual(payload.related_doc_type, 'design_upload')
        self.assertEqual(payload.related_doc_no, 'M250237-P9-修改.dxf')
        self.assertEqual(payload.affected_qty, 1)
        self.assertEqual(created[0]['partNo'], 'U2-0A2')
        self.assertEqual(len(created), 1)
        self.assertIn('模号 M250237-P9', payload.description)
        self.assertIn('来源文件：M250237-P9-修改.dxf', payload.description)
        self.assertIn('U2-0A2-M250237-P9', payload.description)


if __name__ == '__main__':
    unittest.main()
