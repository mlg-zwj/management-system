"""
委外加工 — 加工方管理 Controller
"""
from typing import Annotated

from fastapi import Path, Query, Response
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from common.aspect.db_seesion import DBSessionDependency
from common.aspect.pre_auth import CurrentUserDependency, PreAuthDependency
from module_admin.entity.vo.user_vo import CurrentUserModel
from common.router import APIRouterPro
from common.vo import DataResponseModel, PageResponseModel, ResponseBaseModel
from module_entrust.entity.vo.entrust_vo import SupplierCreate, SupplierUpdate, SupplierQuery
from module_entrust.entity.do.entrust_do import EntrustCategoryProcessMapping
from module_entrust.service.supplier_service import SupplierService
from module_entrust.service.contract_service import ContractService
from utils.response_util import ResponseUtil

supplier_controller = APIRouterPro(
    prefix='/entrust/supplier',
    order_num=11,
    tags=['委外管理-加工方管理'],
    dependencies=[PreAuthDependency()],
)


# --- 加工方视角：当前用户关联的加工方信息（必须在 /{supplier_id} 之前注册） ---

@supplier_controller.get(
    '/current/profile',
    summary='获取当前登录加工方的信息',
    response_model=DataResponseModel,
)
async def get_current_supplier(
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
):
    """根据当前登录用户的 user_id 查询关联的加工方信息"""
    user_id = current_user.user.user_id if current_user.user else None
    partner_id = current_user.user.partner_id if current_user.user else None
    supplier = await SupplierService.resolve_supplier_for_user(query_db, user_id, partner_id)
    if not supplier:
        return ResponseUtil.failure(msg='当前用户未关联加工方')
    return ResponseUtil.success(data={
        'id': supplier.id,
        'name': supplier.name,
        'contact_name': supplier.contact_name,
        'contact_phone': supplier.contact_phone,
        'province': supplier.province,
        'city': supplier.city,
        'address': supplier.address,
        'status': supplier.status,
    })


@supplier_controller.get(
    '/list',
    summary='获取加工方列表',
    response_model=PageResponseModel,
)
async def get_supplier_list(
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    name: str = Query(default=None, description='名称'),
    supplier_type: str = Query(default=None, description='类型：processor/material/other'),
    category: str = Query(default=None, description='分类'),
    status: str = Query(default=None, description='状态'),
    page_num: int = Query(default=1, ge=1),
    page_size: int = Query(default=10, ge=1, le=100),
):
    query = SupplierQuery(name=name, supplier_type=supplier_type, category=category, status=status, page_num=page_num, page_size=page_size)
    rows, total = await SupplierService.get_supplier_list(query_db, query)
    return ResponseUtil.success(rows=[r.model_dump() for r in rows], dict_content={'total': total})


@supplier_controller.get(
    '/{supplier_id}',
    summary='获取加工方详情',
    response_model=DataResponseModel,
)
async def get_supplier_detail(
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    supplier_id: int = Path(..., description='加工方ID'),
):
    result = await SupplierService.get_supplier_detail(query_db, supplier_id)
    if not result:
        return ResponseUtil.failure(msg='加工方不存在')
    return ResponseUtil.success(data=result.model_dump())


@supplier_controller.post(
    '',
    summary='创建加工方',
    response_model=DataResponseModel,
)
async def create_supplier(
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
    data: SupplierCreate,
):
    # 只有超级管理员能创建关联账号
    if 'admin' not in (current_user.roles or []):
        data.link_username = None
        data.link_password = None

    if data.send_contract and not (data.contact_email or '').strip():
        return ResponseUtil.failure(msg='勾选发送合同时必须填写联系邮箱')

    send_contract = data.send_contract
    user_id = current_user.user.user_id if current_user.user else 0
    result = await SupplierService.create_supplier(query_db, data, user_id)

    response_data = result.model_dump()
    if not send_contract:
        return ResponseUtil.success(data=response_data, msg='创建成功')

    contract_result = await ContractService.send_onboarding_contract(
        db=query_db,
        supplier_id=result.id,
        created_by=user_id,
    )
    response_data['contract_send'] = contract_result

    if contract_result['success']:
        msg = '创建成功，框架合同已发送至 ' + (data.contact_email or '')
        if contract_result.get('missing_fields'):
            msg += f"（合同中有 {len(contract_result['missing_fields'])} 项待确认字段）"
        return ResponseUtil.success(data=response_data, msg=msg)

    return ResponseUtil.success(
        data=response_data,
        msg=f"加工方已创建，但合同发送失败：{contract_result['message']}",
    )


@supplier_controller.put(
    '/{supplier_id}',
    summary='更新加工方',
    response_model=DataResponseModel,
)
async def update_supplier(
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
    supplier_id: int = Path(..., description='加工方ID'),
    data: SupplierUpdate = None,
):
    # 只有超级管理员能创建关联账号
    if 'admin' not in (current_user.roles or []):
        data.link_username = None
        data.link_password = None
    result = await SupplierService.update_supplier(query_db, supplier_id, data)
    if not result:
        return ResponseUtil.failure(msg='加工方不存在')
    return ResponseUtil.success(data=result.model_dump(), msg='更新成功')


@supplier_controller.delete(
    '/{supplier_id}',
    summary='删除加工方',
    response_model=ResponseBaseModel,
)
async def delete_supplier(
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    supplier_id: int = Path(..., description='加工方ID'),
):
    success = await SupplierService.delete_supplier(query_db, supplier_id)
    if not success:
        return ResponseUtil.failure(msg='加工方不存在')
    return ResponseUtil.success(msg='删除成功')


# --- 能力标签 ---

@supplier_controller.get(
    '/{supplier_id}/capabilities',
    summary='获取加工方能力标签',
    response_model=DataResponseModel,
)
async def get_capabilities(
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    supplier_id: int = Path(..., description='加工方ID'),
):
    result = await SupplierService.get_capabilities(query_db, supplier_id)
    return ResponseUtil.success(data=result)


@supplier_controller.put(
    '/{supplier_id}/capabilities',
    summary='设置加工方能力标签',
    response_model=ResponseBaseModel,
)
async def set_capabilities(
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    supplier_id: int = Path(..., description='加工方ID'),
    process_code_ids: list[int] = None,
):
    await SupplierService.set_capabilities(query_db, supplier_id, process_code_ids or [])
    return ResponseUtil.success(msg='更新成功')


# --- 关联用户 ---

class LinkUserRequest(BaseModel):
    user_id: int

@supplier_controller.post(
    '/{supplier_id}/link-user',
    summary='关联加工方登录账号',
    response_model=ResponseBaseModel,
)
async def link_user(
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    supplier_id: int = Path(..., description='加工方ID'),
    data: LinkUserRequest = None,
):
    stmt = select(EntrustSupplier).where(EntrustSupplier.id == supplier_id)
    supplier = (await query_db.execute(stmt)).scalar_one_or_none()
    if not supplier:
        return ResponseUtil.failure(msg='加工方不存在')
    supplier.user_id = data.user_id
    await query_db.flush()
    await query_db.commit()
    return ResponseUtil.success(msg='关联成功')


# --- 分类→工序映射表管理 ---

category_mapping_controller = APIRouterPro(
    prefix='/entrust/category-mapping',
    order_num=12,
    tags=['委外管理-分类工序映射'],
    dependencies=[PreAuthDependency()],
)


class CategoryMappingCreate(BaseModel):
    category_name: str
    process_code_ids: list[int] = []
    remark: str | None = None


class CategoryMappingUpdate(BaseModel):
    category_name: str | None = None
    process_code_ids: list[int] | None = None
    is_active: int | None = None
    remark: str | None = None


@category_mapping_controller.get(
    '/list',
    summary='获取分类映射列表',
    response_model=DataResponseModel,
)
async def list_category_mapping(
    query_db: Annotated[AsyncSession, DBSessionDependency()],
):
    stmt = select(EntrustCategoryProcessMapping).order_by(EntrustCategoryProcessMapping.id)
    rows = (await query_db.execute(stmt)).scalars().all()
    return ResponseUtil.success(data=[
        {
            'id': r.id,
            'category_name': r.category_name,
            'process_code_ids': r.process_code_ids or [],
            'is_active': r.is_active,
            'remark': r.remark,
            'created_at': str(r.created_at) if r.created_at else None,
            'updated_at': str(r.updated_at) if r.updated_at else None,
        }
        for r in rows
    ])


@category_mapping_controller.post(
    '',
    summary='新增分类映射',
    response_model=DataResponseModel,
)
async def add_category_mapping(
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    data: CategoryMappingCreate,
):
    # 检查重名
    exists = (await query_db.execute(
        select(EntrustCategoryProcessMapping).where(
            EntrustCategoryProcessMapping.category_name == data.category_name
        )
    )).scalar_one_or_none()
    if exists:
        return ResponseUtil.failure(msg=f'分类名称「{data.category_name}」已存在')

    from datetime import datetime
    mapping = EntrustCategoryProcessMapping(
        category_name=data.category_name,
        process_code_ids=data.process_code_ids,
        remark=data.remark,
        created_at=datetime.now(),
        updated_at=datetime.now(),
    )
    query_db.add(mapping)
    await query_db.flush()
    await query_db.commit()
    return ResponseUtil.success(data={'id': mapping.id}, msg='新增成功')


@category_mapping_controller.put(
    '/{mapping_id}',
    summary='修改分类映射',
    response_model=DataResponseModel,
)
async def update_category_mapping(
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    mapping_id: int = Path(..., description='映射ID'),
    data: CategoryMappingUpdate = None,
):
    stmt = select(EntrustCategoryProcessMapping).where(EntrustCategoryProcessMapping.id == mapping_id)
    mapping = (await query_db.execute(stmt)).scalar_one_or_none()
    if not mapping:
        return ResponseUtil.failure(msg='映射记录不存在')

    update_data = data.model_dump(exclude_unset=True)
    if 'category_name' in update_data and update_data['category_name'] != mapping.category_name:
        # 检查新名称是否重复
        exists = (await query_db.execute(
            select(EntrustCategoryProcessMapping).where(
                EntrustCategoryProcessMapping.category_name == update_data['category_name'],
                EntrustCategoryProcessMapping.id != mapping_id,
            )
        )).scalar_one_or_none()
        if exists:
            return ResponseUtil.failure(msg=f'分类名称「{update_data["category_name"]}」已存在')

    for k, v in update_data.items():
        if hasattr(mapping, k):
            setattr(mapping, k, v)

    from datetime import datetime
    mapping.updated_at = datetime.now()
    await query_db.flush()
    await query_db.commit()
    return ResponseUtil.success(msg='修改成功')


@category_mapping_controller.delete(
    '/{mapping_id}',
    summary='删除分类映射',
    response_model=ResponseBaseModel,
)
async def delete_category_mapping(
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    mapping_id: int = Path(..., description='映射ID'),
):
    stmt = select(EntrustCategoryProcessMapping).where(EntrustCategoryProcessMapping.id == mapping_id)
    mapping = (await query_db.execute(stmt)).scalar_one_or_none()
    if not mapping:
        return ResponseUtil.failure(msg='映射记录不存在')
    await query_db.delete(mapping)
    await query_db.flush()
    await query_db.commit()
    return ResponseUtil.success(msg='删除成功')


@category_mapping_controller.post(
    '/sync-all',
    summary='全量同步所有供应商能力',
    response_model=DataResponseModel,
)
async def sync_all_capabilities(
    query_db: Annotated[AsyncSession, DBSessionDependency()],
):
    synced = await SupplierService.sync_all_suppliers_capabilities(query_db)
    return ResponseUtil.success(data={'synced_count': synced}, msg=f'已同步 {synced} 个供应商的能力')
