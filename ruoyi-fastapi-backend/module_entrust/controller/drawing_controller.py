"""
委外加工 — 图纸管理 Controller
"""
import os
from typing import Annotated, Optional

from fastapi import HTTPException, Path, Query
from fastapi.responses import FileResponse, StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from common.aspect.db_seesion import DBSessionDependency
from common.aspect.pre_auth import CurrentUserDependency, PreAuthDependency
from common.router import APIRouterPro
from common.vo import DataResponseModel, PageResponseModel
from module_admin.entity.vo.user_vo import CurrentUserModel
from module_entrust.entity.vo.entrust_vo import (
    DrawingLookupRequest, DrawingSplitRequest, DrawingPreviewResponse,
)
from module_entrust.service import drawing_service
from utils.response_util import ResponseUtil

drawing_controller = APIRouterPro(
    prefix='/entrust/drawing',
    order_num=13,
    tags=['委外管理-图纸管理'],
    dependencies=[
        PreAuthDependency(
            exclude_routes=[
                {'path': '/entrust/drawing/preview-file/{drawing_id}', 'methods': ['GET']},
            ]
        )
    ],
)


@drawing_controller.get(
    '/list',
    summary='图纸列表',
    response_model=PageResponseModel,
)
async def list_drawings(
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
    mold_code: Optional[str] = Query(default=None, description='模具编号'),
    part_code: Optional[str] = Query(default=None, description='零件编号'),
    project_no: Optional[str] = Query(default=None, description='项目编号'),
    page_num: int = Query(default=1, description='页码'),
    page_size: int = Query(default=20, description='每页条数'),
    for_processor: bool = Query(default=False, description='加工方视角：默认仅相关询价模具'),
):
    uid = current_user.user.user_id if current_user.user else 0
    if for_processor:
        rows, total = await drawing_service.list_drawings_for_processor(
            query_db, user_id=uid,
            mold_code=mold_code, part_code=part_code, project_no=project_no,
            page=page_num, page_size=page_size,
        )
    else:
        rows, total = await drawing_service.list_drawings(
            query_db,
            mold_code=mold_code,
            part_code=part_code,
            project_no=project_no,
            page=page_num,
            page_size=page_size,
        )
    data = []
    for r in rows:
        item = {
            'id': r.id,
            'moldCode': r.mold_code,
            'partCode': r.part_code,
            'fileName': r.file_name,
            'filePath': r.file_path,
            'fileSizeKb': r.file_size_kb,
            'version': r.version,
            'isLatest': r.is_latest,
            'sourceType': r.source_type,
            'file3d': r.file_3d,
            'splitAt': r.split_at.isoformat() if r.split_at else None,
            'status': r.status,
            'remark': r.remark,
            'createdAt': r.created_at.isoformat() if r.created_at else None,
        }
        data.append(item)
    return ResponseUtil.success(data=data, dict_content={'total': total, 'page_num': page_num, 'page_size': page_size})


@drawing_controller.get(
    '/mold-codes',
    summary='图纸库模具编号列表',
    response_model=DataResponseModel,
)
async def get_drawing_mold_codes(
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    project_no: Optional[str] = Query(default=None, description='项目编号，可选'),
):
    mold_codes = await drawing_service.list_mold_codes(query_db, project_no=project_no)
    return ResponseUtil.success(data=mold_codes)


@drawing_controller.get(
    '/project-options',
    summary='图纸查看-委外项目下拉',
    response_model=DataResponseModel,
)
async def get_drawing_project_options(
    query_db: Annotated[AsyncSession, DBSessionDependency()],
):
    options = await drawing_service.list_project_options(query_db)
    return ResponseUtil.success(data=options)


@drawing_controller.get(
    '/part-codes',
    summary='图纸库零件编号列表',
    response_model=DataResponseModel,
)
async def get_drawing_part_codes(
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    mold_code: Optional[str] = Query(default=None, description='模具编号，可选'),
    project_no: Optional[str] = Query(default=None, description='项目编号，可选'),
):
    part_codes = await drawing_service.list_part_codes(
        query_db, mold_code=mold_code, project_no=project_no,
    )
    return ResponseUtil.success(data=part_codes)


@drawing_controller.post(
    '/lookup',
    summary='批量查找图纸（询价时调用）',
    response_model=DataResponseModel,
)
async def lookup_drawings(
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    req: DrawingLookupRequest,
):
    results = await drawing_service.lookup_drawings(
        query_db, req.mold_code, req.part_codes,
    )
    return ResponseUtil.success(data=results)


@drawing_controller.post(
    '/split',
    summary='手动触发拆图',
    response_model=DataResponseModel,
)
async def manual_split(
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    req: DrawingSplitRequest,
):
    try:
        results = await drawing_service.manual_split(
            query_db, req.mold_code, req.part_codes,
        )
        return ResponseUtil.success(data=results)
    except (ValueError, FileNotFoundError) as e:
        return ResponseUtil.failure(msg=str(e))


@drawing_controller.get(
    '/preview/{mold_code}',
    summary='预览原图中有哪些可拆的零件编号',
    response_model=DataResponseModel,
)
async def preview_assembly(
    mold_code: str = Path(..., description='模具编号'),
):
    result = await drawing_service.preview_assembly(mold_code)
    return ResponseUtil.success(data=result)


@drawing_controller.get(
    '/preview-file/{drawing_id}',
    summary='预览图纸（返回 DXF，DWG 自动转换）',
)
async def preview_drawing_file(
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    drawing_id: int = Path(..., description='图纸ID'),
):
    drawing = await drawing_service.get_drawing_by_id(query_db, drawing_id)
    if not drawing or drawing.status != 'available':
        raise HTTPException(status_code=404, detail='图纸不存在或不可用')

    abs_path = drawing_service._drawing_abs_path(drawing)
    ext = os.path.splitext(abs_path)[1].lower()
    if ext in {'.png', '.jpg', '.jpeg'}:
        if not os.path.exists(abs_path):
            raise HTTPException(status_code=404, detail='图纸文件不存在')
        media_type = 'image/png' if ext == '.png' else 'image/jpeg'
        return FileResponse(
            path=abs_path,
            filename=drawing.file_name,
            media_type=media_type,
        )

    abs_path, file_err = await drawing_service.ensure_drawing_file(query_db, drawing)
    if file_err or not abs_path:
        raise HTTPException(status_code=400, detail=file_err or '图纸文件不存在')

    dxf_path, err = drawing_service.resolve_preview_dxf_path(drawing, abs_path)
    if err or not dxf_path:
        raise HTTPException(status_code=400, detail=err or '无法生成预览文件')

    if os.path.getsize(dxf_path) < 64:
        raise HTTPException(status_code=400, detail='预览文件为空，请检查 DWG 转换配置')

    preview_name = os.path.splitext(drawing.file_name or 'drawing')[0] + '.dxf'
    return FileResponse(
        path=dxf_path,
        filename=preview_name,
        media_type='application/dxf',
    )


@drawing_controller.get(
    '/download-batch',
    summary='批量打包下载图纸（zip）',
)
async def download_drawings_batch(
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    ids: str = Query(..., description='图纸ID，逗号分隔'),
    name: str = Query(default='drawings', description='zip 文件名前缀'),
):
    id_list = []
    for part in (ids or '').split(','):
        part = part.strip()
        if part.isdigit():
            id_list.append(int(part))
    if not id_list:
        return ResponseUtil.failure(msg='请指定要下载的图纸')

    content, filename, err = await drawing_service.build_drawings_zip(query_db, id_list, name)
    if err:
        return ResponseUtil.failure(msg=err)

    from urllib.parse import quote
    encoded = quote(filename)
    headers = {
        'Content-Disposition': f"attachment; filename*=UTF-8''{encoded}",
    }
    return StreamingResponse(
        iter([content]),
        media_type='application/zip',
        headers=headers,
    )


@drawing_controller.get(
    '/download/{drawing_id}',
    summary='下载图纸文件',
)
async def download_drawing(
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    drawing_id: int = Path(..., description='图纸ID'),
):
    drawing = await drawing_service.get_drawing_by_id(query_db, drawing_id)
    if not drawing or drawing.status != 'available':
        return ResponseUtil.failure(msg='图纸不存在或不可用')

    abs_path, file_err = await drawing_service.ensure_drawing_file(query_db, drawing)
    if file_err or not abs_path:
        return ResponseUtil.failure(msg=file_err or '图纸文件不存在')

    return FileResponse(
        path=abs_path,
        filename=drawing.file_name,
        media_type='application/octet-stream',
    )


@drawing_controller.delete(
    '/{drawing_id}',
    summary='删除图纸',
    response_model=DataResponseModel,
)
async def delete_drawing(
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    drawing_id: int = Path(..., description='图纸ID'),
):
    ok = await drawing_service.delete_drawing(query_db, drawing_id)
    if ok:
        return ResponseUtil.success(msg='删除成功')
    return ResponseUtil.failure(msg='图纸不存在')


@drawing_controller.get(
    '/download-3d/{drawing_id}',
    summary='下载3D图纸文件（PRT）',
)
async def download_3d_drawing(
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    drawing_id: int = Path(..., description='图纸ID'),
):
    drawing = await drawing_service.get_drawing_by_id(query_db, drawing_id)
    if not drawing or drawing.status != 'available':
        return ResponseUtil.failure(msg='图纸不存在或不可用')

    if not drawing.file_3d:
        return ResponseUtil.failure(msg='该图纸无3D文件')

    abs_path = os.path.join(
        os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))),
        drawing.file_3d,
    )
    if not os.path.exists(abs_path):
        return ResponseUtil.failure(msg='3D文件不存在')

    filename = os.path.basename(abs_path)
    return FileResponse(
        path=abs_path,
        filename=filename,
        media_type='application/octet-stream',
    )
