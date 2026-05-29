"""
委外上传 — Excel 导入、明细 CRUD、发起询价
"""
from typing import Annotated, Optional

from fastapi import Body, File, Form, Path, Query, UploadFile
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from common.aspect.db_seesion import DBSessionDependency
from common.aspect.pre_auth import CurrentUserDependency, PreAuthDependency
from common.router import APIRouterPro
from common.vo import DataResponseModel, PageResponseModel, ResponseBaseModel
from module_admin.entity.vo.user_vo import CurrentUserModel
from module_entrust.service.upload_service import UploadService
from utils.response_util import ResponseUtil

upload_controller = APIRouterPro(
    prefix='/entrust/upload',
    order_num=13,
    tags=['委外管理-上传委外单'],
    dependencies=[PreAuthDependency()],
)


class UploadLineUpdate(BaseModel):
    mold_no: Optional[str] = None
    part_no: Optional[str] = None
    part_name: Optional[str] = None
    material: Optional[str] = None
    heat_treatment: Optional[str] = None
    accounting_process: Optional[str] = None
    length_val: Optional[float] = None
    width_val: Optional[float] = None
    height_val: Optional[float] = None
    qty: Optional[float] = None
    weight_kg: Optional[float] = None
    unit_price: Optional[float] = None
    heat_treatment_fee: Optional[float] = None
    processing_fee: Optional[float] = None
    total_amount: Optional[float] = None
    remark: Optional[str] = None
    refresh_cost: bool = False


class UploadLineCreate(BaseModel):
    mold_no: str
    part_no: str
    part_name: Optional[str] = None


class CreateInquiryFromBatch(BaseModel):
    project_id: int
    title: str = Field(..., min_length=1, max_length=255)
    deadline: Optional[str] = None
    ensure_drawings: bool = True


@upload_controller.post('/parse', summary='上传Excel并生成委外明细批次', response_model=DataResponseModel)
async def parse_upload(
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
    file: Annotated[UploadFile, File(...)],
    outsource_type: Optional[str] = Form(default=None, description='part|operation（留空则自动从Excel检测）'),
    title: Optional[str] = Form(default=None),
):
    content = await file.read()
    if not file.filename or not file.filename.lower().endswith(('.xlsx', '.xls')):
        return ResponseUtil.failure(msg='请上传 .xlsx 或 .xls 文件')
    try:
        result = await UploadService.parse_and_create_batch(
            query_db,
            content,
            file.filename,
            outsource_type or 'part',
            current_user.user.user_id,
            title=title,
        )
    except ValueError as e:
        return ResponseUtil.failure(msg=str(e))
    except Exception as e:
        return ResponseUtil.failure(msg=f'解析失败: {e}')
    # 自动创建项目、模具、零件（先建项目，拿到 project_id 再拆图）
    batch_id = result['batch']['id']
    try:
        project_id = await UploadService.create_project_from_batch(
            query_db, batch_id, current_user.user.user_id
        )
        result['project_id'] = project_id
        # 后台独立线程拆图，不阻塞主事件循环
        await UploadService.background_ensure_drawings(batch_id, project_id)
    except Exception as e:
        import logging
        logging.getLogger(__name__).error(f'[上传建项目] 失败: {e}', exc_info=True)
    return ResponseUtil.success(data=result)


@upload_controller.get('/list', summary='上传批次列表', response_model=PageResponseModel)
async def list_batches(
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    outsource_type: Optional[str] = Query(default=None),
    page_num: int = Query(default=1, ge=1),
    page_size: int = Query(default=10, ge=1, le=100),
):
    rows, total = await UploadService.get_batch_list(query_db, page_num, page_size, outsource_type)
    return ResponseUtil.success(rows=rows, dict_content={'total': total})


@upload_controller.get('/{batch_id}', summary='批次详情含明细', response_model=DataResponseModel)
async def get_batch(
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    batch_id: int = Path(...),
):
    data = await UploadService.get_batch_detail(query_db, batch_id)
    if not data:
        return ResponseUtil.failure(msg='批次不存在')
    return ResponseUtil.success(data=data)


@upload_controller.delete('/{batch_id}', summary='删除批次', response_model=ResponseBaseModel)
async def delete_batch(
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    batch_id: int = Path(...),
):
    ok = await UploadService.delete_batch(query_db, batch_id)
    if not ok:
        return ResponseUtil.failure(msg='批次不存在')
    return ResponseUtil.success(msg='删除成功')


@upload_controller.post('/{batch_id}/refresh-prices', summary='从91成本库刷新价格', response_model=DataResponseModel)
async def refresh_prices(
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    batch_id: int = Path(...),
):
    try:
        data = await UploadService.refresh_batch_prices(query_db, batch_id)
    except Exception as e:
        import logging
        logging.getLogger(__name__).error('[刷新批次价格] batch=%s: %s', batch_id, e, exc_info=True)
        return ResponseUtil.failure(msg=f'刷新价格失败：{e}')
    return ResponseUtil.success(data=data)


@upload_controller.post('/{batch_id}/ensure-drawings', summary='按明细拆图/挂图纸', response_model=DataResponseModel)
async def ensure_drawings(
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    batch_id: int = Path(...),
):
    data = await UploadService.ensure_drawings_for_batch(query_db, batch_id)
    return ResponseUtil.success(data=data)


@upload_controller.put('/line/{line_id}', summary='修改明细行', response_model=DataResponseModel)
async def update_line(
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    body: Annotated[UploadLineUpdate, Body()],
    line_id: int = Path(...),
):
    data = await UploadService.update_line(query_db, line_id, body.model_dump(exclude_unset=True))
    if not data:
        return ResponseUtil.failure(msg='明细不存在')
    return ResponseUtil.success(data=data)


@upload_controller.post('/{batch_id}/line', summary='新增明细行', response_model=DataResponseModel)
async def add_line(
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    body: Annotated[UploadLineCreate, Body()],
    batch_id: int = Path(...),
):
    try:
        data = await UploadService.add_line(query_db, batch_id, body.model_dump())
    except ValueError as e:
        return ResponseUtil.failure(msg=str(e))
    return ResponseUtil.success(data=data)


@upload_controller.delete('/line/{line_id}', summary='删除明细行', response_model=ResponseBaseModel)
async def delete_line(
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    line_id: int = Path(...),
):
    ok = await UploadService.delete_line(query_db, line_id)
    if not ok:
        return ResponseUtil.failure(msg='明细不存在')
    return ResponseUtil.success(msg='删除成功')


@upload_controller.post('/{batch_id}/create-inquiry', summary='从批次创建询价草稿', response_model=DataResponseModel)
async def create_inquiry(
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
    body: Annotated[CreateInquiryFromBatch, Body()],
    batch_id: int = Path(...),
):
    from datetime import date as date_type

    deadline = None
    if body.deadline:
        deadline = date_type.fromisoformat(body.deadline[:10])

    try:
        inquiry = await UploadService.create_inquiry_from_batch(
            query_db,
            batch_id,
            body.project_id,
            body.title,
            current_user.user.user_id,
            deadline=deadline,
            ensure_drawings=body.ensure_drawings,
        )
    except ValueError as e:
        return ResponseUtil.failure(msg=str(e))
    if not inquiry:
        return ResponseUtil.failure(msg='批次不存在')
    return ResponseUtil.success(data={'inquiryId': inquiry.id, 'projectId': inquiry.project_id})
