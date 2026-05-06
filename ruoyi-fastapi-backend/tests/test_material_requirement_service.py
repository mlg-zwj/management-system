import sys
import types
import unittest
from decimal import Decimal
from pathlib import Path
from unittest.mock import AsyncMock, patch
from types import SimpleNamespace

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

config_env_stub = types.ModuleType('config.env')
config_env_stub.DataBaseConfig = types.SimpleNamespace(db_type='postgresql')
config_env_stub.ExternalHoursDbConfig = types.SimpleNamespace(
    remote_pg_host='',
    remote_pg_port=5432,
    remote_pg_db='',
    remote_pg_user='',
    remote_pg_password='',
)
sys.modules['config.env'] = config_env_stub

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

from module_admin.entity.vo.material_requirement_vo import MaterialRequirementModel, MaterialRequirementPartLinkModel
from module_admin.service.material_requirement_service import MaterialRequirementService


class MaterialRequirementServiceTestCase(unittest.TestCase):
    def test_dedupe_requirement_models_merges_manual_and_remote_shared_group_rows(self):
        remote_anchor = MaterialRequirementModel(
            id=1078,
            mold_id=921259,
            part_id=922900,
            mold_no='M250238-P4',
            scope_type='shared_group',
            shared_group_code='DIE-01',
            source_type='remote_cost_db_shared_group',
            source_job_id='job-001',
            board_part_code='DIE-01',
            board_part_name='下模板',
            material_name='Cr12mov',
            material_category='steel_plate',
            length=Decimal('706.520'),
            width=Decimal('705.780'),
            height=Decimal('70.460'),
            weight=Decimal('275.808'),
            quantity=Decimal('1.000'),
            linked_parts=[
                MaterialRequirementPartLinkModel(
                    part_id=922900,
                    part_no='DIE-01',
                    part_name='下模板',
                    source_part_code='DIE-01',
                    source_part_name='下模板',
                    required_quantity=Decimal('1.000'),
                )
            ],
        )
        remote_follower = MaterialRequirementModel(
            id=1079,
            mold_id=921259,
            part_id=922915,
            mold_no='M250238-P4',
            scope_type='shared_group',
            shared_group_code='DIE-01',
            source_type='remote_cost_db_shared_group',
            source_job_id='job-001',
            board_part_code='DIE-01',
            board_part_name='下模板',
            material_name='Cr12mov',
            material_category='steel_plate',
            length=Decimal('706.520'),
            width=Decimal('705.780'),
            height=Decimal('70.460'),
            weight=Decimal('275.808'),
            quantity=Decimal('0.000'),
            linked_parts=[
                MaterialRequirementPartLinkModel(
                    part_id=922915,
                    part_no='PS2-01',
                    part_name='下脱板',
                    source_part_code='PS2-01',
                    source_part_name='下脱板',
                    required_quantity=Decimal('0.000'),
                )
            ],
        )
        manual_follower = MaterialRequirementModel(
            id=1413,
            mold_id=921259,
            part_id=922949,
            mold_no='M250238-P4',
            scope_type='shared_group',
            shared_group_code='DIE-01',
            source_type='manual_shared_group',
            source_job_id=None,
            board_part_code='DIE-01',
            board_part_name='下模板',
            material_name='Cr12mov',
            material_category='steel_plate',
            length=Decimal('155.950'),
            width=Decimal('146.950'),
            height=Decimal('108.000'),
            weight=Decimal('19.430'),
            quantity=Decimal('0.000'),
            linked_parts=[
                MaterialRequirementPartLinkModel(
                    part_id=922949,
                    part_no='UB-08',
                    part_name='上垫板',
                    source_part_code='UB-08',
                    source_part_name='上垫板',
                    required_quantity=Decimal('0.000'),
                )
            ],
        )

        result = MaterialRequirementService._dedupe_requirement_models(
            [remote_anchor, remote_follower, manual_follower]
        )

        self.assertEqual(len(result), 1)
        merged = result[0]
        self.assertEqual(merged.id, 1078)
        self.assertEqual(merged.length, Decimal('706.520'))
        self.assertEqual(merged.width, Decimal('705.780'))
        self.assertEqual(merged.height, Decimal('70.460'))
        self.assertEqual(
            {item.part_no or item.source_part_code for item in merged.linked_parts},
            {'DIE-01', 'PS2-01', 'UB-08'},
        )

    def test_dedupe_requirement_models_keeps_distinct_part_rows_separate(self):
        left = MaterialRequirementModel(
            id=1,
            mold_id=10,
            part_id=100,
            scope_type='part',
            board_part_code='UB-01',
            material_name='45#',
            material_category='steel_plate',
        )
        right = MaterialRequirementModel(
            id=2,
            mold_id=10,
            part_id=101,
            scope_type='part',
            board_part_code='UB-02',
            material_name='45#',
            material_category='steel_plate',
        )

        result = MaterialRequirementService._dedupe_requirement_models([left, right])

        self.assertEqual([item.id for item in result], [1, 2])

    def test_ensure_material_master_for_requirement_reuses_current_material_when_only_current_requirement_refs_it(self):
        current_material = types.SimpleNamespace(id=921768, stock_quantity=Decimal('0'))
        reused_material = types.SimpleNamespace(id=921768, material_no='GL000119', specification='706.52 * 705.78 * 70.46')
        fake_db = types.SimpleNamespace(flush=AsyncMock())

        with (
            patch('module_admin.service.material_requirement_service.MaterialDao.list_by_mold_part', AsyncMock(return_value=[current_material])),
            patch('module_admin.service.material_requirement_service.MaterialDao.get_by_id', AsyncMock(side_effect=[current_material, reused_material])),
            patch(
                'module_admin.service.material_requirement_service.MaterialDao.get_cleanup_relation_summary',
                AsyncMock(return_value={
                    921768: {
                        'total_usage_count': 0,
                        'bom_count': 0,
                        'material_supplier_count': 0,
                        'material_requirement_count': 1,
                    }
                }),
            ),
            patch('module_admin.service.material_requirement_service.MaterialDao.edit', AsyncMock()) as edit_mock,
            patch('module_admin.service.material_requirement_service.MaterialDao.get_by_inventory_identity_key', AsyncMock(return_value=None)),
            patch('module_admin.service.material_requirement_service.MaterialService.prepare_model_for_create', AsyncMock()) as prepare_mock,
            patch('module_admin.service.material_requirement_service.MaterialDao.add', AsyncMock()) as add_mock,
        ):
            result = self._run_async(
                MaterialRequirementService._ensure_material_master_for_requirement(
                    fake_db,
                    mold_id=921259,
                    part_id=922949,
                    material_name='Cr12mov',
                    material_category='steel_plate',
                    inventory_identity_key='Cr12mov|shared_group|DIE-01|DIE-01|706.52|705.78|70.46',
                    length=Decimal('706.52'),
                    width=Decimal('705.78'),
                    height=Decimal('70.46'),
                    unit='PCS',
                    created_by=1,
                    remark='test',
                    current_material_id=921768,
                    updated_by=1,
                )
            )

        self.assertEqual(result.id, 921768)
        edit_mock.assert_awaited_once()
        prepare_mock.assert_not_called()
        add_mock.assert_not_called()

    def test_ensure_material_master_for_requirement_reuses_idle_sibling_material_for_same_part(self):
        busy_current_material = types.SimpleNamespace(id=922103, stock_quantity=Decimal('0'))
        idle_sibling_material = types.SimpleNamespace(id=921768, stock_quantity=Decimal('0'))
        reused_material = types.SimpleNamespace(id=921768, material_no='GL000119', specification=None)
        fake_db = types.SimpleNamespace(flush=AsyncMock())

        with (
            patch(
                'module_admin.service.material_requirement_service.MaterialDao.list_by_mold_part',
                AsyncMock(return_value=[idle_sibling_material, busy_current_material]),
            ),
            patch(
                'module_admin.service.material_requirement_service.MaterialDao.get_by_id',
                AsyncMock(side_effect=[busy_current_material, idle_sibling_material, reused_material]),
            ),
            patch(
                'module_admin.service.material_requirement_service.MaterialDao.get_cleanup_relation_summary',
                AsyncMock(side_effect=[
                    {922103: {'total_usage_count': 0, 'bom_count': 0, 'material_supplier_count': 0, 'material_requirement_count': 2}},
                    {921768: {'total_usage_count': 0, 'bom_count': 0, 'material_supplier_count': 0, 'material_requirement_count': 0}},
                ]),
            ),
            patch('module_admin.service.material_requirement_service.MaterialDao.edit', AsyncMock()) as edit_mock,
            patch('module_admin.service.material_requirement_service.MaterialDao.get_by_inventory_identity_key', AsyncMock(return_value=None)),
            patch('module_admin.service.material_requirement_service.MaterialService.prepare_model_for_create', AsyncMock()) as prepare_mock,
            patch('module_admin.service.material_requirement_service.MaterialDao.add', AsyncMock()) as add_mock,
        ):
            result = self._run_async(
                MaterialRequirementService._ensure_material_master_for_requirement(
                    fake_db,
                    mold_id=921259,
                    part_id=922949,
                    material_name='123333333',
                    material_category='steel_plate',
                    inventory_identity_key='123333333|part|-|UB-08|-|-|-',
                    length=None,
                    width=None,
                    height=None,
                    unit='PCS',
                    created_by=1,
                    remark='test',
                    current_material_id=922103,
                    updated_by=1,
                )
            )

        self.assertEqual(result.id, 921768)
        edit_payload = edit_mock.await_args.args[1]
        self.assertEqual(edit_payload['id'], 921768)
        self.assertEqual(edit_payload['material_name'], '123333333')
        prepare_mock.assert_not_called()
        add_mock.assert_not_called()

    def test_ensure_material_master_for_requirement_reuses_sibling_material_even_with_stock_when_no_active_relations(self):
        sibling_material = types.SimpleNamespace(id=921771, stock_quantity=Decimal('10'))
        reused_material = types.SimpleNamespace(id=921771, material_no='GL000122', specification='706.52 * 705.78 * 70.46')
        fake_db = types.SimpleNamespace(flush=AsyncMock())

        with (
            patch(
                'module_admin.service.material_requirement_service.MaterialDao.list_by_mold_part',
                AsyncMock(return_value=[sibling_material]),
            ),
            patch(
                'module_admin.service.material_requirement_service.MaterialDao.get_by_id',
                AsyncMock(side_effect=[sibling_material, reused_material]),
            ),
            patch(
                'module_admin.service.material_requirement_service.MaterialDao.get_cleanup_relation_summary',
                AsyncMock(return_value={
                    921771: {
                        'total_usage_count': 0,
                        'bom_count': 0,
                        'material_supplier_count': 0,
                        'material_requirement_count': 0,
                    }
                }),
            ),
            patch('module_admin.service.material_requirement_service.MaterialDao.edit', AsyncMock()) as edit_mock,
            patch('module_admin.service.material_requirement_service.MaterialDao.get_by_inventory_identity_key', AsyncMock(return_value=None)),
            patch('module_admin.service.material_requirement_service.MaterialService.prepare_model_for_create', AsyncMock()) as prepare_mock,
            patch('module_admin.service.material_requirement_service.MaterialDao.add', AsyncMock()) as add_mock,
        ):
            result = self._run_async(
                MaterialRequirementService._ensure_material_master_for_requirement(
                    fake_db,
                    mold_id=921259,
                    part_id=922915,
                    material_name='Cr12mov',
                    material_category='steel_plate',
                    inventory_identity_key='Cr12mov|part|-|PS2-01|706.52|705.78|70.46',
                    length=Decimal('706.52'),
                    width=Decimal('705.78'),
                    height=Decimal('70.46'),
                    unit='PCS',
                    created_by=1,
                    remark='test',
                    current_material_id=922104,
                    updated_by=1,
                )
            )

        self.assertEqual(result.id, 921771)
        edit_payload = edit_mock.await_args.args[1]
        self.assertEqual(edit_payload['id'], 921771)
        self.assertEqual(edit_payload['specification'], '706.52 * 705.78 * 70.46')
        prepare_mock.assert_not_called()
        add_mock.assert_not_called()

    def test_try_switch_requirement_to_shared_group_reuses_old_material_for_current_part_when_safe(self):
        db = SimpleNamespace(execute=AsyncMock(), commit=AsyncMock())
        requirement = SimpleNamespace(
            id=1413,
            part_id=922949,
            mold_id=921259,
            material_id=921768,
            unit='PCS',
        )
        model = SimpleNamespace(id=1413, material_id=921770, unit='PCS', remark='test', updated_by=1)
        selected_material = SimpleNamespace(
            id=921770,
            part_id=922900,
            mold_id=921259,
            material_no='GL000121',
            material_name='Cr12mov',
            material_category='steel_plate',
            specification='706.52 * 705.78 * 70.46',
            unit='PCS',
        )
        owner_part = SimpleNamespace(part_no='DIE-01', part_name='下模板')
        current_part = SimpleNamespace(part_no='UB-08', part_name='上垫板')
        owner_requirement = SimpleNamespace(
            id=1078,
            part_id=922900,
            material_id=921770,
            quantity=Decimal('1'),
            inventory_identity_key='Cr12mov|shared_group|DIE-01|DIE-01|706.52|705.78|70.46',
            length=Decimal('706.52'),
            width=Decimal('705.78'),
            height=Decimal('70.46'),
            weight=Decimal('275.808'),
            is_deleted=0,
        )
        old_material = SimpleNamespace(
            id=921768,
            material_no='GL000119',
            stock_quantity=Decimal('0'),
        )
        mold_requirement_rows = [owner_requirement, requirement]

        with (
            patch('module_admin.service.material_requirement_service.MaterialDao.get_by_id', AsyncMock(side_effect=[selected_material, old_material])),
            patch('module_admin.service.material_requirement_service.PartDao.get_part_by_id', AsyncMock(side_effect=[owner_part, current_part])),
            patch('module_admin.service.material_requirement_service.MaterialRequirementDao.list_requirements_by_mold_id', AsyncMock(return_value=mold_requirement_rows)),
            patch('module_admin.service.material_requirement_service.MaterialRequirementDao.edit_requirement_dao', AsyncMock()) as edit_requirement_mock,
            patch('module_admin.service.material_requirement_service.BomDao.get_boms_by_material_ids', AsyncMock(side_effect=[[], []])),
            patch(
                'module_admin.service.material_requirement_service.MaterialDao.get_cleanup_relation_summary',
                AsyncMock(return_value={
                    921768: {
                        'total_usage_count': 0,
                        'material_supplier_count': 0,
                        'material_requirement_count': 1,
                    }
                }),
            ),
            patch('module_admin.service.material_requirement_service.MaterialDao.edit', AsyncMock()) as edit_material_mock,
            patch('module_admin.service.material_requirement_service.MaterialDao.delete', AsyncMock()) as delete_material_mock,
        ):
            result = self._run_async(
                MaterialRequirementService._try_switch_requirement_to_shared_group_by_material(db, requirement, model)
            )

        self.assertTrue(result)
        self.assertGreaterEqual(edit_requirement_mock.await_count, 2)
        material_edit_payloads = [call.args[1] for call in edit_material_mock.await_args_list]
        reused_old_material_payload = next(payload for payload in material_edit_payloads if payload.get('id') == 921768)
        self.assertEqual(reused_old_material_payload['part_id'], 922949)
        self.assertEqual(reused_old_material_payload['material_name'], 'Cr12mov')
        current_requirement_payload = edit_requirement_mock.await_args_list[-1].args[2]
        self.assertEqual(current_requirement_payload['material_id'], 921768)
        self.assertEqual(current_requirement_payload['material_no'], 'GL000119')
        delete_material_mock.assert_not_called()

    def test_edit_requirement_services_switches_shared_group_back_to_part_when_scope_type_is_part(self):
        db = SimpleNamespace(commit=AsyncMock())
        requirement = SimpleNamespace(
            id=1415,
            mold_id=921259,
            part_id=922947,
            scope_type='shared_group',
            shared_group_code='DIE-01',
            board_part_code='DIE-01',
        )
        model = SimpleNamespace(
            id=1415,
            mold_id=921259,
            part_id=922947,
            scope_type='part',
            material_name='123',
            material_category='steel_plate',
            unit='PCS',
            length=None,
            width=None,
            height=None,
            weight=None,
            quantity=Decimal('1'),
            remark='test',
            updated_by=1,
        )
        current_part = SimpleNamespace(part_no='UB-06')
        material = SimpleNamespace(id=922102, material_no='GL000123', specification=None)

        with (
            patch('module_admin.service.material_requirement_service.MaterialRequirementDao.get_requirement_by_id', AsyncMock(return_value=requirement)),
            patch('module_admin.service.material_requirement_service.MaterialRequirementService._try_switch_requirement_to_shared_group_by_material', AsyncMock(return_value=False)),
            patch('module_admin.service.material_requirement_service.PartDao.get_part_by_id', AsyncMock(return_value=current_part)),
            patch('module_admin.service.material_requirement_service.MaterialRequirementService._ensure_material_master_for_requirement', AsyncMock(return_value=material)),
            patch('module_admin.service.material_requirement_service.MaterialRequirementDao.edit_requirement_dao', AsyncMock()) as edit_requirement_mock,
        ):
            self._run_async(MaterialRequirementService.edit_requirement_services(db, model))

        payload = edit_requirement_mock.await_args.args[2]
        self.assertEqual(payload['scope_type'], 'part')
        self.assertIsNone(payload['shared_group_code'])
        self.assertEqual(payload['board_part_code'], 'UB-06')

    def test_edit_requirement_services_keeps_existing_dimensions_when_model_omits_them(self):
        db = SimpleNamespace(commit=AsyncMock())
        requirement = SimpleNamespace(
            id=1079,
            mold_id=921259,
            part_id=922915,
            scope_type='shared_group',
            shared_group_code='DIE-01',
            board_part_code='DIE-01',
            length=Decimal('706.52'),
            width=Decimal('705.78'),
            height=Decimal('70.46'),
        )
        model = SimpleNamespace(
            id=1079,
            mold_id=921259,
            part_id=922915,
            scope_type='part',
            material_name='Cr12mov',
            material_category='steel_plate',
            unit='PCS',
            length=None,
            width=None,
            height=None,
            weight=None,
            quantity=Decimal('0.001'),
            remark='test',
            updated_by=1,
        )
        current_part = SimpleNamespace(part_no='PS2-01')
        material = SimpleNamespace(id=921771, material_no='GL000122', specification='706.52 * 705.78 * 70.46')

        with (
            patch('module_admin.service.material_requirement_service.MaterialRequirementDao.get_requirement_by_id', AsyncMock(return_value=requirement)),
            patch('module_admin.service.material_requirement_service.MaterialRequirementService._try_switch_requirement_to_shared_group_by_material', AsyncMock(return_value=False)),
            patch('module_admin.service.material_requirement_service.PartDao.get_part_by_id', AsyncMock(return_value=current_part)),
            patch('module_admin.service.material_requirement_service.MaterialRequirementService._ensure_material_master_for_requirement', AsyncMock(return_value=material)),
            patch('module_admin.service.material_requirement_service.MaterialRequirementDao.edit_requirement_dao', AsyncMock()) as edit_requirement_mock,
        ):
            self._run_async(MaterialRequirementService.edit_requirement_services(db, model))

        payload = edit_requirement_mock.await_args.args[2]
        self.assertEqual(payload['length'], Decimal('706.52'))
        self.assertEqual(payload['width'], Decimal('705.78'))
        self.assertEqual(payload['height'], Decimal('70.46'))

    def _run_async(self, coro):
        import asyncio

        return asyncio.run(coro)


if __name__ == '__main__':
    unittest.main()
