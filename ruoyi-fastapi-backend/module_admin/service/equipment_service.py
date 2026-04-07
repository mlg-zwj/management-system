import io
from datetime import datetime
from decimal import Decimal, InvalidOperation
from typing import Any

import pandas as pd
from fastapi import UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_admin.dao.equipment_dao import EquipmentDao
from module_admin.dao.equipment_operation_dao import EquipmentOperationDao
from module_admin.entity.do.equipment_do import Equipment
from module_admin.entity.do.equipment_operation_do import EquipmentOperation
from module_admin.entity.do.resource_do import Resource
from module_admin.entity.vo.equipment_operation_vo import EquipmentOperationModel
from module_admin.entity.vo.equipment_vo import (
    DeleteEquipmentModel,
    EquipmentExportModel,
    EquipmentModel,
    EquipmentPageQueryModel,
)
from utils.common_util import CamelCaseUtil
from utils.excel_util import ExcelUtil
from utils.log_util import logger
from utils.page_util import get_page_obj


class EquipmentService:
    @classmethod
    async def get_equipment_list_services(
        cls, db: AsyncSession, query_object: EquipmentPageQueryModel, is_page: bool = False
    ) -> PageModel | list[dict[str, Any]]:
        resources = await EquipmentDao.get_resource_equipment_list(db)
        skill_options = await EquipmentDao.get_skill_options(db)
        process_label_map = {item['value']: item['label'] for item in skill_options}
        process_map = await EquipmentDao.get_resource_process_map(db, [item.name for item in resources])

        equipment_list = [
            cls._resource_to_equipment_item(
                item,
                supported_process_types=process_map.get(item.name, []),
                process_label_map=process_label_map,
            )
            for item in resources
        ]
        equipment_list = cls._filter_equipment_list(equipment_list, query_object)
        if is_page:
            return get_page_obj(equipment_list, query_object.page_num, query_object.page_size)
        return equipment_list

    @classmethod
    async def get_equipment_detail_services(cls, db: AsyncSession, equipment_id: str) -> dict[str, Any] | None:
        resource = await EquipmentDao.get_resource_equipment_by_name(db, equipment_id)
        if not resource:
            return None

        skill_options = await EquipmentDao.get_skill_options(db)
        process_label_map = {item['value']: item['label'] for item in skill_options}
        process_map = await EquipmentDao.get_resource_process_map(db, [resource.name])
        return cls._resource_to_equipment_item(
            resource,
            supported_process_types=process_map.get(resource.name, []),
            process_label_map=process_label_map,
        )

    @classmethod
    async def add_equipment_services(cls, db: AsyncSession, equipment: EquipmentModel) -> None:
        equipment_code = cls._clean(equipment.equipment_code)
        if not equipment_code:
            raise ValueError('设备编号不能为空')
        exists = await EquipmentDao.get_resource_equipment_by_name(db, equipment_code)
        if exists:
            raise ValueError(f'设备编号 {equipment_code} 已存在')

        process_codes = cls._normalize_process_types(equipment.supported_process_types)

        await EquipmentDao.add_resource_equipment_dao(db, cls._equipment_to_resource_data(equipment))
        await EquipmentDao.ensure_skill_records(db, process_codes)
        await EquipmentDao.replace_resource_process_skills(db, equipment_code, process_codes)
        await db.commit()

    @classmethod
    async def edit_equipment_services(cls, db: AsyncSession, equipment: EquipmentModel) -> None:
        original_name = cls._clean(equipment.id)
        if not original_name:
            raise ValueError('缺少设备标识，无法修改')

        exists = await EquipmentDao.get_resource_equipment_by_name(db, original_name)
        if not exists:
            raise ValueError(f'设备 {original_name} 不存在')

        next_name = cls._clean(equipment.equipment_code)
        if not next_name:
            raise ValueError('设备编号不能为空')

        if next_name != original_name:
            duplicated = await EquipmentDao.get_resource_equipment_by_name(db, next_name)
            if duplicated:
                raise ValueError(f'设备编号 {next_name} 已存在')

        process_codes = await cls._resolve_process_types_for_save(db, equipment, original_name)

        await EquipmentDao.edit_resource_equipment_dao(db, original_name, cls._equipment_to_resource_data(equipment))
        await EquipmentDao.rename_resource_process_skills(db, original_name, next_name)
        await EquipmentDao.ensure_skill_records(db, process_codes)
        await EquipmentDao.replace_resource_process_skills(db, next_name, process_codes)
        await db.commit()

    @classmethod
    async def delete_equipment_services(cls, db: AsyncSession, delete_equipment: DeleteEquipmentModel) -> None:
        equipment_id_list = [item.strip() for item in (delete_equipment.ids or '').split(',') if item.strip()]
        if equipment_id_list:
            await EquipmentDao.delete_resource_equipment_dao(db, equipment_id_list)
            await db.commit()

    @classmethod
    async def get_equipment_operations_services(cls, db: AsyncSession, equipment_id: int) -> list[EquipmentOperation]:
        return await EquipmentOperationDao.get_operations_by_equipment_id(db, equipment_id)

    @classmethod
    async def update_equipment_operations_services(
        cls, db: AsyncSession, equipment_id: int, operations: list[EquipmentOperationModel]
    ) -> None:
        await EquipmentOperationDao.delete_by_equipment_id(db, equipment_id)
        for op in operations:
            await EquipmentOperationDao.add_equipment_operation_dao(db, op)
        await db.commit()

    @classmethod
    async def get_equipment_export_data_services(
        cls, db: AsyncSession, query_object: EquipmentExportModel
    ) -> list[dict[str, Any]]:
        export_scope = query_object.export_scope or 'all'
        if export_scope == 'page':
            page_result = await cls.get_equipment_list_services(db, query_object, is_page=True)
            return [cls._normalize_equipment_item(item) for item in page_result.rows]

        equipment_list = await cls.get_equipment_list_services(db, query_object, is_page=False)
        if export_scope == 'selected' and query_object.ids:
            selected_ids = {item.strip() for item in query_object.ids.split(',') if item.strip()}
            equipment_list = [item for item in equipment_list if str(item.get('id')) in selected_ids]
        return [cls._normalize_equipment_item(item) for item in equipment_list]

    @classmethod
    async def export_equipment_list_services(cls, equipment_list: list[dict[str, Any]]) -> bytes:
        mapping_dict = {
            'equipmentCode': '设备编号',
            'category': '类别',
            'equipmentName': '设备名称',
            'productionCapacity': '产能',
            'brand': '品牌',
            'systemSoftware': '系统软件',
            'travelRange': '机台行程',
            'model': '设备型号',
            'department': '使用部门',
            'statusText': '状态',
            'commissionYearMonth': '启用年月',
            'machiningAccuracy': '加工精度',
            'machiningRange': '可加工范围',
            'remark': '备注',
        }
        export_rows = []
        for item in equipment_list:
            export_rows.append(
                {
                    'equipmentCode': item.get('equipmentCode'),
                    'category': item.get('category'),
                    'equipmentName': item.get('equipmentName'),
                    'productionCapacity': item.get('productionCapacity'),
                    'brand': item.get('brand'),
                    'systemSoftware': item.get('systemSoftware'),
                    'travelRange': item.get('travelRange'),
                    'model': item.get('model'),
                    'department': item.get('department'),
                    'statusText': cls._status_text(item.get('status')),
                    'commissionYearMonth': item.get('commissionYearMonth'),
                    'machiningAccuracy': item.get('machiningAccuracy'),
                    'machiningRange': item.get('machiningRange'),
                    'remark': item.get('remark'),
                }
            )
        return ExcelUtil.export_list2excel(export_rows, mapping_dict)

    @classmethod
    async def import_equipment_excel_services(
        cls,
        db: AsyncSession,
        file: UploadFile,
        current_user_id: int,
    ) -> dict[str, int]:
        contents = await file.read()
        await file.close()
        df = pd.read_excel(io.BytesIO(contents), dtype=object)
        df = df.where(pd.notnull(df), None)
        if df.empty:
            return {'totalCount': 0, 'createCount': 0, 'updateCount': 0}

        logger.info(f'Excel original headers: {list(df.columns)}')
        logger.info(f'Header mapping: {cls._header_mapping()}')

        df.rename(columns=cls._header_mapping(), inplace=True)
        logger.info(f'Renamed headers: {list(df.columns)}')

        create_count = 0
        update_count = 0

        for index, row in df.iterrows():
            row_dict = row.to_dict()
            logger.info(f'Row {index + 2}: {row_dict}')

            equipment_code = cls._clean(row_dict.get('equipment_code'))
            equipment_name = cls._clean(row_dict.get('equipment_name'))
            if not equipment_code:
                raise ValueError(f'第 {index + 2} 行缺少设备编号')
            if not equipment_name:
                raise ValueError(f'第 {index + 2} 行缺少设备名称')

            equipment_data = EquipmentModel(
                equipmentCode=equipment_code,
                category=cls._clean(row_dict.get('category')),
                equipmentName=equipment_name,
                productionCapacity=cls._clean(row_dict.get('production_capacity')),
                brand=cls._clean(row_dict.get('brand')),
                systemSoftware=cls._clean(row_dict.get('system_software')),
                travelRange=cls._clean(row_dict.get('travel_range')),
                model=cls._clean(row_dict.get('model')),
                department=cls._clean(row_dict.get('department')),
                status=cls._parse_status(row_dict.get('status')),
                commissionYearMonth=cls._clean(row_dict.get('commission_year_month')),
                machiningAccuracy=cls._clean(row_dict.get('machining_accuracy')),
                machiningRange=cls._clean(row_dict.get('machining_range')),
                remark=cls._clean(row_dict.get('remark')),
                updatedBy=current_user_id,
                updatedAt=datetime.now(),
            )

            exists_equipment = await EquipmentDao.get_equipment_by_code(db, equipment_code, include_deleted=True)
            if exists_equipment:
                if exists_equipment.is_deleted == 1:
                    await EquipmentDao.hard_delete_equipment_by_code(db, equipment_code)
                    await db.flush()
                    equipment_data.created_by = current_user_id
                    equipment_data.created_at = datetime.now()
                    await EquipmentDao.add_equipment_dao(db, equipment_data)
                    create_count += 1
                else:
                    payload = equipment_data.model_dump(
                        by_alias=False,
                        exclude_unset=True,
                        exclude={'created_at', 'updated_at'},
                    )
                    payload['id'] = exists_equipment.id
                    await EquipmentDao.edit_equipment_dao(db, payload)
                    update_count += 1
            else:
                equipment_data.created_by = current_user_id
                equipment_data.created_at = datetime.now()
                await EquipmentDao.add_equipment_dao(db, equipment_data)
                create_count += 1

        await db.commit()
        return {
            'totalCount': len(df.index),
            'createCount': create_count,
            'updateCount': update_count,
        }

    @staticmethod
    def _normalize_equipment_item(item: dict | Equipment) -> dict[str, Any]:
        return CamelCaseUtil.transform_result(item)

    @staticmethod
    def _header_mapping() -> dict[str, str]:
        return {
            '设备编号': 'equipment_code',
            'equipmentCode': 'equipment_code',
            'equipment_code': 'equipment_code',
            '类别': 'category',
            'category': 'category',
            '设备名称': 'equipment_name',
            'equipmentName': 'equipment_name',
            'equipment_name': 'equipment_name',
            '产能': 'production_capacity',
            'productionCapacity': 'production_capacity',
            'production_capacity': 'production_capacity',
            '品牌': 'brand',
            'brand': 'brand',
            '系统软件': 'system_software',
            'systemSoftware': 'system_software',
            'system_software': 'system_software',
            '机台行程': 'travel_range',
            'travelRange': 'travel_range',
            'travel_range': 'travel_range',
            '设备型号': 'model',
            'model': 'model',
            '使用部门': 'department',
            'department': 'department',
            '状态': 'status',
            'status': 'status',
            '启用年月': 'commission_year_month',
            'commissionYearMonth': 'commission_year_month',
            'commission_year_month': 'commission_year_month',
            '加工精度': 'machining_accuracy',
            'machiningAccuracy': 'machining_accuracy',
            'machining_accuracy': 'machining_accuracy',
            '可加工范围': 'machining_range',
            'machiningRange': 'machining_range',
            'machining_range': 'machining_range',
            '备注': 'remark',
            'remark': 'remark',
        }

    @classmethod
    def _resource_to_equipment_item(
        cls,
        resource: Resource,
        supported_process_types: list[str] | None = None,
        process_label_map: dict[str, str] | None = None,
    ) -> dict[str, Any]:
        supported_process_types = supported_process_types or []
        process_label_map = process_label_map or {}
        if process_label_map:
            supported_process_types = [
                process_type for process_type in supported_process_types if process_type in process_label_map
            ]
        supported_process_labels = [
            process_label_map.get(process_type, process_type) for process_type in supported_process_types
        ]
        supported_process_display = '、'.join(
            f'{process_type}({process_label_map.get(process_type, process_type)})'
            for process_type in supported_process_types
        )

        return {
            'id': resource.name,
            'equipment_code': resource.name,
            'category': cls._clean(resource.category) or cls._clean(resource.machine_type),
            'equipment_name': cls._clean(resource.description) or resource.name,
            'production_capacity': cls._capacity_text(resource),
            'brand': cls._clean(resource.brand),
            'system_software': cls._clean(resource.system_software),
            'travel_range': cls._clean(resource.machine_stroke),
            'model': cls._clean(resource.equipment_model),
            'department': cls._clean(resource.workshop),
            'status': cls._resource_status(resource.machine_status),
            'commission_year_month': cls._clean(resource.commission_date),
            'machining_accuracy': cls._machining_accuracy_text(resource),
            'machining_range': cls._clean(resource.part_size_range),
            'supported_process_types': supported_process_types,
            'supported_process_labels': supported_process_labels,
            'supported_process_display': supported_process_display,
            'remark': cls._clean(resource.remark),
        }

    @classmethod
    def _equipment_to_resource_data(cls, equipment: EquipmentModel) -> dict[str, Any]:
        machining_accuracy_text = cls._clean(equipment.machining_accuracy)
        return {
            'name': cls._clean(equipment.equipment_code),
            'description': cls._clean(equipment.equipment_name) or cls._clean(equipment.equipment_code),
            'category': cls._clean(equipment.category),
            'type': 'default',
            'available_id': 'default',
            'efficiency': Decimal('1'),
            'source': 'manual',
            'lastmodified': datetime.now(),
            'machine_precision': machining_accuracy_text,
            'machine_status': cls._status_label(equipment.status),
            'machine_type': cls._clean(equipment.category),
            'workshop': cls._clean(equipment.department),
            'capacity': 1,
            'brand': cls._clean(equipment.brand),
            'machine_stroke': cls._clean(equipment.travel_range),
            'equipment_model': cls._clean(equipment.model),
            'commission_date': cls._clean(equipment.commission_year_month),
            'machining_precision': cls._parse_decimal(machining_accuracy_text),
            'system_software': cls._clean(equipment.system_software),
            'part_size_range': cls._clean(equipment.machining_range),
            'remark': cls._clean(equipment.remark),
            'capacity_text': cls._clean(equipment.production_capacity),
        }

    @classmethod
    def _filter_equipment_list(
        cls, equipment_list: list[dict[str, Any]], query_object: EquipmentPageQueryModel
    ) -> list[dict[str, Any]]:
        result = []
        for item in equipment_list:
            if query_object.equipment_code and query_object.equipment_code not in (item.get('equipment_code') or ''):
                continue
            if query_object.equipment_name and query_object.equipment_name not in (item.get('equipment_name') or ''):
                continue
            if query_object.category and query_object.category not in (item.get('category') or ''):
                continue
            if query_object.status is not None and query_object.status != item.get('status'):
                continue
            result.append(item)
        return result

    @classmethod
    async def _resolve_process_types_for_save(
        cls, db: AsyncSession, equipment: EquipmentModel, resource_name: str
    ) -> list[str]:
        if 'supported_process_types' in equipment.model_fields_set or 'supportedProcessTypes' in equipment.model_fields_set:
            return cls._normalize_process_types(equipment.supported_process_types)
        process_map = await EquipmentDao.get_resource_process_map(db, [resource_name])
        return cls._normalize_process_types(process_map.get(resource_name, []))

    @staticmethod
    def _normalize_process_types(values: list[str] | None) -> list[str]:
        normalized: list[str] = []
        seen: set[str] = set()
        for value in values or []:
            text = str(value or '').strip()
            if not text or text in seen:
                continue
            seen.add(text)
            normalized.append(text)
        return normalized

    @classmethod
    def _capacity_text(cls, resource: Resource) -> str | None:
        if cls._clean(resource.capacity_text):
            return cls._clean(resource.capacity_text)
        if resource.rated_capacity_hours is None:
            return None
        return cls._decimal_text(resource.rated_capacity_hours)

    @classmethod
    def _machining_accuracy_text(cls, resource: Resource) -> str | None:
        if cls._clean(resource.machine_precision):
            return cls._clean(resource.machine_precision)
        if resource.machining_precision is None:
            return None
        return cls._decimal_text(resource.machining_precision)

    @classmethod
    def _resource_status(cls, value: str | None) -> int:
        text = cls._clean(value) or ''
        if any(keyword in text for keyword in ('维护', '维修', '保养')):
            return 2
        if any(keyword in text for keyword in ('停用', '报废', '停机', '禁用')):
            return 3
        return 1

    @classmethod
    def _status_label(cls, value: int | None) -> str:
        mapping = {1: '在用', 2: '维护中', 3: '停用'}
        return mapping.get(value or 1, '在用')

    @staticmethod
    def _clean(value: Any) -> str | None:
        if value is None:
            return None
        text = str(value).strip()
        if not text or text.lower() == 'nan':
            return None
        return text

    @classmethod
    def _parse_status(cls, value: Any) -> int:
        if value in (None, ''):
            return 1
        mapping = {
            '1': 1,
            '1.0': 1,
            '正常': 1,
            '可用': 1,
            '在用': 1,
            '2': 2,
            '2.0': 2,
            '维护': 2,
            '维护中': 2,
            '维修': 2,
            '3': 3,
            '3.0': 3,
            '报废': 3,
            '停用': 3,
        }
        return mapping.get(str(value), 1)

    @staticmethod
    def _status_text(value: Any) -> str:
        mapping = {1: '正常', 2: '维护中', 3: '停用'}
        return mapping.get(int(value) if value else 1, '-')

    @classmethod
    def _parse_decimal(cls, value: Any) -> Decimal | None:
        text = cls._clean(value)
        if not text:
            return None
        try:
            return Decimal(text)
        except (InvalidOperation, ValueError):
            return None

    @staticmethod
    def _decimal_text(value: Any) -> str | None:
        if value is None:
            return None
        text = format(value.normalize(), 'f') if isinstance(value, Decimal) else str(value)
        return text.rstrip('0').rstrip('.') if '.' in text else text
