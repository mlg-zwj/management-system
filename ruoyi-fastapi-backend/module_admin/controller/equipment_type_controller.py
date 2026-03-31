from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from config.get_db import get_db
from common.router import APIRouterPro
from common.vo import DataResponseModel, DynamicResponseModel, PageResponseModel, ResponseBaseModel, ResultModel
from module_admin.entity.vo.equipment_type_vo import EquipmentTypeModel, EquipmentTypeQueryModel
from module_admin.service.equipment_type_service import EquipmentTypeService
from utils.response_util import ResponseUtil

equipment_type_controller = APIRouterPro(prefix='/system/equipment_type', tags=['设备类型管理'])

@equipment_type_controller.get('/list', response_model=PageResponseModel[EquipmentTypeModel])
async def list_equipment_type(
    query: EquipmentTypeQueryModel = Depends(),
    db: AsyncSession = Depends(get_db)
):
    """
    查询设备类型列表
    """
    result = await EquipmentTypeService.get_equipment_type_list_services(db, query)
    return ResponseUtil.success(rows=result.rows)

@equipment_type_controller.get('/{id}', response_model=DynamicResponseModel[EquipmentTypeModel])
async def get_equipment_type(
    id: int,
    db: AsyncSession = Depends(get_db)
):
    """
    获取设备类型详细信息
    """
    result = await EquipmentTypeService.get_equipment_type_by_id_services(db, id)
    return ResponseUtil.success(model_content=result)

@equipment_type_controller.post('', response_model=ResponseBaseModel)
async def add_equipment_type(
    model: EquipmentTypeModel,
    db: AsyncSession = Depends(get_db)
):
    """
    新增设备类型
    """
    await EquipmentTypeService.add_equipment_type_services(db, model)
    return ResponseUtil.success(msg='新增成功')

@equipment_type_controller.put('', response_model=ResponseBaseModel)
async def update_equipment_type(
    model: EquipmentTypeModel,
    db: AsyncSession = Depends(get_db)
):
    """
    修改设备类型
    """
    await EquipmentTypeService.update_equipment_type_services(db, model)
    return ResponseUtil.success(msg='修改成功')

@equipment_type_controller.delete('/{ids}', response_model=ResponseBaseModel)
async def delete_equipment_type(
    ids: str,
    db: AsyncSession = Depends(get_db)
):
    """
    删除设备类型
    """
    batch_ids = [int(id) for id in ids.split(',')]
    await EquipmentTypeService.delete_equipment_type_services(db, batch_ids)
    return ResponseUtil.success(msg='删除成功')
