import io
from datetime import datetime
from typing import Any

import pandas as pd
from fastapi import UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_admin.dao.equipment_dao import EquipmentDao
from module_admin.dao.equipment_operation_dao import EquipmentOperationDao
from module_admin.entity.do.equipment_do import Equipment
from module_admin.entity.do.equipment_operation_do import EquipmentOperation
from module_admin.entity.vo.equipment_vo import (
    EquipmentModel,
    EquipmentPageQueryModel,
    DeleteEquipmentModel,
    EquipmentExportModel,
)
from module_admin.entity.vo.equipment_operation_vo import EquipmentOperationModel
from utils.common_util import CamelCaseUtil
from utils.excel_util import ExcelUtil
from utils.log_util import logger


class EquipmentService:
    @classmethod
    async def get_equipment_list_services(
        cls, db: AsyncSession, query_object: EquipmentPageQueryModel, is_page: bool = False
    ) -> PageModel | list[dict[str, Any]]:
        equipment_list_result = await EquipmentDao.get_equipment_list(db, query_object, is_page)
        return equipment_list_result

    @classmethod
    async def get_equipment_detail_services(cls, db: AsyncSession, equipment_id: int) -> Equipment | None:
        equipment = await EquipmentDao.get_equipment_by_id(db, equipment_id)
        return equipment

    @classmethod
    async def add_equipment_services(cls, db: AsyncSession, equipment: EquipmentModel) -> None:
        await EquipmentDao.add_equipment_dao(db, equipment)
        await db.commit()

    @classmethod
    async def edit_equipment_services(cls, db: AsyncSession, equipment: EquipmentModel) -> None:
        equipment_dict = equipment.model_dump(exclude_unset=True, exclude={'created_at', 'updated_at'})
        await EquipmentDao.edit_equipment_dao(db, equipment_dict)
        await db.commit()

    @classmethod
    async def delete_equipment_services(cls, db: AsyncSession, delete_equipment: DeleteEquipmentModel) -> None:
        equipment_id_list = delete_equipment.ids.split(',') if delete_equipment.ids else []
        if equipment_id_list:
            await EquipmentDao.delete_equipment_dao(db, [int(equipment_id) for equipment_id in equipment_id_list])
            await db.commit()

    @classmethod
    async def get_equipment_operations_services(cls, db: AsyncSession, equipment_id: int) -> list[EquipmentOperation]:
        """
        获取设备关联的工序列表
        """
        items = await EquipmentOperationDao.get_operations_by_equipment_id(db, equipment_id)
        return items

    @classmethod
    async def update_equipment_operations_services(cls, db: AsyncSession, equipment_id: int, operations: list[EquipmentOperationModel]) -> None:
        """
        更新设备关联的工序列表（先删除旧的，再添加新的）
        """
        await EquipmentOperationDao.delete_by_equipment_id(db, equipment_id)
        for op in operations:
            await EquipmentOperationDao.add_equipment_operation_dao(db, op)
        await db.commit()

    @classmethod
    async def get_equipment_export_data_services(
        cls, db: AsyncSession, query_object: EquipmentExportModel
    ) -> list[dict]:
        """
        根据导出范围获取设备导出数据
        """
        export_scope = query_object.export_scope or 'all'
        if export_scope == 'page':
            page_result = await EquipmentDao.get_equipment_list(db, query_object, is_page=True)
            return [cls._normalize_equipment_item(item) for item in page_result.rows]

        if export_scope == 'selected':
            return [cls._normalize_equipment_item(item) for item in await EquipmentDao.get_equipment_list(db, query_object, False)]

        query_object.ids = None
        return [cls._normalize_equipment_item(item) for item in await EquipmentDao.get_equipment_list(db, query_object, False)]

    @classmethod
    async def export_equipment_list_services(cls, equipment_list: list[dict]) -> bytes:
        """
        导出设备列表
        """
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
    ) -> dict:
        """
        导入设备Excel
        """
        contents = await file.read()
        await file.close()
        df = pd.read_excel(io.BytesIO(contents), dtype=object)
        df = df.where(pd.notnull(df), None)
        if df.empty:
            return {'totalCount': 0, 'createCount': 0, 'updateCount': 0}

        logger.info(f'Excel原始列名: {list(df.columns)}')
        logger.info(f'表头映射: {cls._header_mapping()}')
        
        df.rename(columns=cls._header_mapping(), inplace=True)
        
        logger.info(f'重命名后列名: {list(df.columns)}')
        
        create_count = 0
        update_count = 0

        for index, row in df.iterrows():
            row_dict = row.to_dict()
            logger.info(f'第{index + 2}行数据: {row_dict}')
            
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
    def _normalize_equipment_item(item: dict | Equipment) -> dict:
        return CamelCaseUtil.transform_result(item)

    @staticmethod
    def _header_mapping() -> dict:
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

    @staticmethod
    def _clean(value) -> str | None:
        if value is None:
            return None
        text = str(value).strip()
        if not text or text.lower() == 'nan':
            return None
        return text

    @classmethod
    def _parse_status(cls, value) -> int:
        if value in (None, ''):
            return 1
        mapping = {
            '1': 1,
            '1.0': 1,
            '正常': 1,
            '可用': 1,
            '2': 2,
            '2.0': 2,
            '维修': 2,
            '维护中': 2,
            '3': 3,
            '3.0': 3,
            '报废': 3,
            '停用': 3,
        }
        return mapping.get(str(value), 1)

    @staticmethod
    def _status_text(value) -> str:
        mapping = {1: '正常', 2: '维护中', 3: '停用'}
        return mapping.get(int(value) if value else 1, '-')
