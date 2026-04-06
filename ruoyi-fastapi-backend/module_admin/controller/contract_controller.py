from datetime import datetime
from pathlib import Path as FilePath
from typing import Annotated
from urllib.parse import unquote, urlparse

from fastapi import Form, Path, Query, Request, Response
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from common.annotation.log_annotation import Log
from common.aspect.db_seesion import DBSessionDependency
from common.aspect.interface_auth import UserInterfaceAuthDependency
from common.aspect.pre_auth import CurrentUserDependency, PreAuthDependency
from common.enums import BusinessType
from common.router import APIRouterPro
from common.vo import DataResponseModel, DynamicResponseModel, PageResponseModel, ResponseBaseModel
from config.env import AppConfig, UploadConfig
from module_admin.entity.do.contract_do import Contract
from module_admin.entity.vo.contract_vo import (
    ContractChangeModel,
    ContractExportModel,
    ContractModel,
    ContractPageQueryModel,
    ContractPaymentPlanModel,
    DeleteContractModel,
    PaymentRecordModel,
)
from module_admin.entity.vo.user_vo import CurrentUserModel
from module_admin.service.contract_service import ContractService
from utils.common_util import bytes2file_response
from utils.log_util import logger
from utils.response_util import ResponseUtil

PROJECT_ROOT = FilePath(__file__).resolve().parents[3]
INPUT_DIR = PROJECT_ROOT / 'input'
OUTPUT_DIR = PROJECT_ROOT / 'output'


def resolve_contract_excel_attachment(filename: str) -> FilePath | None:
    normalized_name = FilePath(filename or '').name
    if not normalized_name:
        return None

    direct_candidates = [
        OUTPUT_DIR / normalized_name,
        INPUT_DIR / normalized_name,
    ]
    for candidate in direct_candidates:
        if candidate.exists() and candidate.is_file():
            return candidate

    fuzzy_patterns = [
        f'*_{normalized_name}',
        f'*{normalized_name}',
    ]
    for root in (OUTPUT_DIR, INPUT_DIR):
        for pattern in fuzzy_patterns:
            matched = sorted(root.glob(pattern), key=lambda item: item.stat().st_mtime, reverse=True)
            if matched:
                return matched[0]

    stem = FilePath(normalized_name).stem
    suffix = FilePath(normalized_name).suffix
    contract_match = None
    if '合同分析结果_' in stem:
        contract_match = stem.split('合同分析结果_', 1)[-1]
        contract_match = contract_match.split('_', 1)[0].strip()
    if contract_match:
        contract_patterns = [
            f'*合同分析结果*{contract_match}*{suffix}',
            f'*{contract_match}*{suffix}',
        ]
        for root in (OUTPUT_DIR, INPUT_DIR):
            for pattern in contract_patterns:
                matched = sorted(root.glob(pattern), key=lambda item: item.stat().st_mtime, reverse=True)
                if matched:
                    return matched[0]

    return None


def resolve_contract_attachment_path(resource: str) -> tuple[str, FilePath | None]:
    normalized = unquote(resource or '').strip()
    if not normalized:
        return normalized, None

    parsed = urlparse(normalized)
    resource_path = parsed.path or normalized
    app_root = (AppConfig.app_root_path or '').rstrip('/')
    if app_root and resource_path.startswith(f'{app_root}/'):
        resource_path = resource_path[len(app_root) :]
    elif app_root and resource_path == app_root:
        resource_path = '/'

    upload_root = (PROJECT_ROOT / UploadConfig.UPLOAD_PATH).resolve()

    if resource_path.startswith(f'{UploadConfig.UPLOAD_PREFIX}/'):
        relative_path = resource_path[len(UploadConfig.UPLOAD_PREFIX) :].lstrip('/\\')
        candidate = upload_root / relative_path
        return normalized, candidate if candidate.exists() else None

    if resource_path.startswith('/system/contract/pdf/excel/'):
        candidate = resolve_contract_excel_attachment(FilePath(resource_path).name)
        return normalized, candidate

    if resource_path.startswith('/system/contract/pdf/source/'):
        candidate = INPUT_DIR / FilePath(resource_path).name
        return normalized, candidate if candidate.exists() else None

    candidate = FilePath(normalized)
    if candidate.is_absolute():
        return normalized, candidate if candidate.exists() else None

    relative_candidate = resource_path.lstrip('/\\')
    for root in (upload_root, INPUT_DIR, OUTPUT_DIR, PROJECT_ROOT):
        probe = root / relative_candidate
        if probe.exists():
            return normalized, probe

    return normalized, None

contract_controller = APIRouterPro(
    prefix='/system/contract', order_num=10, tags=['系统管理-合同管理'], dependencies=[PreAuthDependency()]
)


@contract_controller.get(
    '/list',
    summary='获取合同分页列表接口',
    response_model=PageResponseModel[ContractModel],
    dependencies=[UserInterfaceAuthDependency('system:contract:list')],
)
async def get_system_contract_list(
    request: Request,
    contract_page_query: Annotated[ContractPageQueryModel, Query()],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    result = await ContractService.get_contract_list_services(query_db, contract_page_query, is_page=True)
    logger.info('获取合同列表成功')
    return ResponseUtil.success(model_content=result)


@contract_controller.post(
    '/export',
    summary='导出合同列表接口',
    response_class=StreamingResponse,
    dependencies=[UserInterfaceAuthDependency('system:contract:list')],
)
@Log(title='合同管理', business_type=BusinessType.EXPORT)
async def export_system_contract_list(
    request: Request,
    contract_export_query: Annotated[ContractExportModel, Form()],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    contract_query_result = await ContractService.get_contract_export_data_services(query_db, contract_export_query)
    contract_export_result = await ContractService.export_contract_list_services(contract_query_result)
    logger.info('导出合同列表成功')
    return ResponseUtil.streaming(data=bytes2file_response(contract_export_result))


@contract_controller.post(
    '',
    summary='新增合同接口',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('system:contract:add')],
)
@Log(title='合同管理', business_type=BusinessType.INSERT)
async def add_system_contract(
    request: Request,
    add_contract: ContractModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    add_contract.created_by = current_user.user.user_id
    add_contract.created_by_name = current_user.user.user_name
    add_contract.created_at = datetime.now()
    await ContractService.add_contract_services(query_db, add_contract)
    logger.info('新增合同成功')
    return ResponseUtil.success(msg='新增成功')


@contract_controller.put(
    '',
    summary='修改合同接口',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('system:contract:edit')],
)
@Log(title='合同管理', business_type=BusinessType.UPDATE)
async def edit_system_contract(
    request: Request,
    edit_contract: ContractModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    edit_contract.updated_at = datetime.now()
    await ContractService.edit_contract_services(query_db, edit_contract)
    logger.info('修改合同成功')
    return ResponseUtil.success(msg='修改成功')


@contract_controller.delete(
    '/{contract_id}',
    summary='删除合同接口',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('system:contract:remove')],
)
@Log(title='合同管理', business_type=BusinessType.DELETE)
async def delete_system_contract(
    request: Request,
    contract_id: Annotated[str, Path(description='合同ID，支持单个id或逗号分隔的id集合')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    contract_ids = str(contract_id).replace('，', ',').strip()
    await ContractService.delete_contract_services(query_db, DeleteContractModel(ids=contract_ids))
    logger.info('删除合同成功')
    return ResponseUtil.success(msg='删除成功')


@contract_controller.get(
    '/{contract_id}',
    summary='获取合同详情接口',
    response_model=DynamicResponseModel[ContractModel],
    dependencies=[UserInterfaceAuthDependency('system:contract:query')],
)
async def query_detail_system_contract(
    request: Request,
    contract_id: Annotated[int, Path(description='合同ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    detail_contract_result = await ContractService.get_contract_detail_services(query_db, contract_id)
    contract_model = ContractModel.model_validate(detail_contract_result) if detail_contract_result else None
    logger.info(f'获取contract_id为{contract_id}的合同详情成功')
    return ResponseUtil.success(model_content=contract_model)


@contract_controller.get(
    '/detail/no/{contract_no}',
    summary='根据合同编号获取合同详情接口',
    response_model=DynamicResponseModel[ContractModel],
    dependencies=[UserInterfaceAuthDependency('system:contract:query')],
)
async def query_detail_system_contract_by_no(
    request: Request,
    contract_no: Annotated[str, Path(description='合同编号')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    detail_contract_result = await ContractService.get_contract_detail_by_no_services(query_db, contract_no)
    contract_model = ContractModel.model_validate(detail_contract_result) if detail_contract_result else None
    logger.info(f'获取contract_no为{contract_no}的合同详情成功')
    return ResponseUtil.success(model_content=contract_model)


@contract_controller.get(
    '/attachment/preview',
    summary='预览合同附件接口',
    dependencies=[UserInterfaceAuthDependency('system:contract:query')],
)
async def preview_contract_attachment(
    request: Request,
    resource: Annotated[str, Query(description='附件资源路径')],
) -> Response:
    try:
        import pandas as pd

        normalized, local_path = resolve_contract_attachment_path(resource)
        if not normalized:
            return ResponseUtil.success(data={'type': 'direct', 'url': ''})

        if local_path is None:
            return ResponseUtil.success(data={'type': 'direct', 'url': normalized})

        suffix = local_path.suffix.lower()
        if suffix in {'.xlsx', '.xls'}:
            sheets = {}
            xls = pd.ExcelFile(local_path)
            for sheet_name in xls.sheet_names:
                dataframe = pd.read_excel(local_path, sheet_name=sheet_name, dtype=str).fillna('')
                preview_dataframe = dataframe.head(200)
                sheets[sheet_name] = {
                    'columns': preview_dataframe.columns.tolist(),
                    'data': preview_dataframe.to_dict(orient='records'),
                    'total': len(dataframe),
                    'previewCount': len(preview_dataframe),
                    'truncated': len(dataframe) > len(preview_dataframe),
                }
            return ResponseUtil.success(
                data={
                    'type': 'excel',
                    'name': local_path.name,
                    'sheets': sheets,
                }
            )

        if suffix == '.csv':
            dataframe = pd.read_csv(local_path, dtype=str).fillna('')
            preview_dataframe = dataframe.head(200)
            return ResponseUtil.success(
                data={
                    'type': 'excel',
                    'name': local_path.name,
                    'sheets': {
                        'Sheet1': {
                            'columns': preview_dataframe.columns.tolist(),
                            'data': preview_dataframe.to_dict(orient='records'),
                            'total': len(dataframe),
                            'previewCount': len(preview_dataframe),
                            'truncated': len(dataframe) > len(preview_dataframe),
                        }
                    },
                }
            )

        if suffix in {'.txt', '.log'}:
            content = local_path.read_text(encoding='utf-8', errors='ignore')
            preview_content = content[:20000]
            return ResponseUtil.success(
                data={
                    'type': 'text',
                    'name': local_path.name,
                    'content': preview_content,
                    'truncated': len(content) > len(preview_content),
                }
            )

        return ResponseUtil.success(
            data={
                'type': 'direct',
                'name': local_path.name,
                'url': normalized if normalized.startswith('/') else str(local_path),
            }
        )
    except Exception as e:
        logger.error(f'preview contract attachment failed: {e}')
        return ResponseUtil.error(msg=f'预览附件失败: {str(e)}')


@contract_controller.get(
    '/change/list/{contract_id}',
    summary='获取合同变更列表接口',
    response_model=DataResponseModel[list[ContractChangeModel]],
    dependencies=[UserInterfaceAuthDependency('system:contract:query')],
)
async def get_system_contract_change_list(
    request: Request,
    contract_id: Annotated[int, Path(description='合同ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    change_list_result = await ContractService.get_contract_change_list_services(query_db, contract_id)
    logger.info(f'获取contract_id为{contract_id}的合同变更列表成功')
    return ResponseUtil.success(data=[item.model_dump(by_alias=True) for item in change_list_result])


@contract_controller.get(
    '/change/{change_id}',
    summary='获取合同变更详情接口',
    response_model=DynamicResponseModel[ContractChangeModel],
    dependencies=[UserInterfaceAuthDependency('system:contract:query')],
)
async def get_system_contract_change(
    request: Request,
    change_id: Annotated[int, Path(description='合同变更ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    change_result = await ContractService.get_contract_change_detail_services(query_db, change_id)
    return ResponseUtil.success(model_content=change_result)


@contract_controller.post(
    '/change',
    summary='新增合同变更接口',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('system:contract:edit')],
)
@Log(title='合同变更', business_type=BusinessType.INSERT)
async def add_system_contract_change(
    request: Request,
    add_change: ContractChangeModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    add_change.created_by = current_user.user.user_id
    add_change.created_by_name = current_user.user.user_name
    add_change.created_at = datetime.now()
    await ContractService.add_contract_change_services(query_db, add_change)
    logger.info('新增合同变更成功')
    return ResponseUtil.success(msg='新增成功')


@contract_controller.put(
    '/change',
    summary='修改合同变更接口',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('system:contract:edit')],
)
@Log(title='合同变更', business_type=BusinessType.UPDATE)
async def edit_system_contract_change(
    request: Request,
    edit_change: ContractChangeModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    await ContractService.edit_contract_change_services(query_db, edit_change)
    logger.info('修改合同变更成功')
    return ResponseUtil.success(msg='修改成功')


@contract_controller.delete(
    '/change/{change_id}',
    summary='删除合同变更接口',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('system:contract:remove')],
)
@Log(title='合同变更', business_type=BusinessType.DELETE)
async def delete_system_contract_change(
    request: Request,
    change_id: Annotated[int, Path(description='合同变更ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    await ContractService.delete_contract_change_services(query_db, change_id)
    logger.info('删除合同变更成功')
    return ResponseUtil.success(msg='删除成功')


@contract_controller.get(
    '/paymentPlan/list/{contract_id}',
    summary='获取合同付款计划列表接口',
    response_model=DataResponseModel[list[ContractPaymentPlanModel]],
    dependencies=[UserInterfaceAuthDependency('system:contract:query')],
)
async def get_system_payment_plan_list(
    request: Request,
    contract_id: Annotated[int, Path(description='合同ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    plan_list_result = await ContractService.get_payment_plan_list_services(query_db, contract_id)
    logger.info(f'获取contract_id为{contract_id}的付款计划成功')
    return ResponseUtil.success(data=[item.model_dump(by_alias=True) for item in plan_list_result])


@contract_controller.post(
    '/paymentPlan',
    summary='新增合同付款计划接口',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('system:contract:edit')],
)
@Log(title='付款计划', business_type=BusinessType.INSERT)
async def add_system_payment_plan(
    request: Request,
    add_plan: ContractPaymentPlanModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    add_plan.created_by = current_user.user.user_id
    add_plan.created_at = datetime.now()
    await ContractService.add_payment_plan_services(query_db, add_plan)
    logger.info('新增合同付款计划成功')
    return ResponseUtil.success(msg='新增成功')


@contract_controller.put(
    '/paymentPlan',
    summary='修改合同付款计划接口',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('system:contract:edit')],
)
@Log(title='付款计划', business_type=BusinessType.UPDATE)
async def edit_system_payment_plan(
    request: Request,
    edit_plan: ContractPaymentPlanModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    edit_plan.updated_by = current_user.user.user_id
    edit_plan.updated_at = datetime.now()
    await ContractService.edit_payment_plan_services(query_db, edit_plan)
    logger.info('修改合同付款计划成功')
    return ResponseUtil.success(msg='修改成功')


@contract_controller.delete(
    '/paymentPlan/{plan_id}',
    summary='删除合同付款计划接口',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('system:contract:remove')],
)
@Log(title='付款计划', business_type=BusinessType.DELETE)
async def delete_system_payment_plan(
    request: Request,
    plan_id: Annotated[int, Path(description='付款计划ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    await ContractService.delete_payment_plan_services(query_db, plan_id)
    logger.info('删除合同付款计划成功')
    return ResponseUtil.success(msg='删除成功')


@contract_controller.get(
    '/paymentRecord/list/{contract_id}',
    summary='获取付款记录列表接口',
    response_model=DataResponseModel[list[PaymentRecordModel]],
    dependencies=[UserInterfaceAuthDependency('system:contract:query')],
)
async def get_system_payment_record_list(
    request: Request,
    contract_id: Annotated[int, Path(description='合同ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    record_list_result = await ContractService.get_payment_record_list_services(query_db, contract_id)
    logger.info(f'获取contract_id为{contract_id}的付款记录成功')
    return ResponseUtil.success(data=[item.model_dump(by_alias=True) for item in record_list_result])


@contract_controller.post(
    '/paymentRecord',
    summary='新增付款记录接口',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('system:contract:edit')],
)
@Log(title='付款记录', business_type=BusinessType.INSERT)
async def add_system_payment_record(
    request: Request,
    add_record: PaymentRecordModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    add_record.created_by = current_user.user.user_id
    add_record.created_at = datetime.now()
    await ContractService.add_payment_record_services(query_db, add_record)
    logger.info('新增付款记录成功')
    return ResponseUtil.success(msg='新增成功')


@contract_controller.put(
    '/paymentRecord',
    summary='修改付款记录接口',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('system:contract:edit')],
)
@Log(title='付款记录', business_type=BusinessType.UPDATE)
async def edit_system_payment_record(
    request: Request,
    edit_record: PaymentRecordModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    edit_record.updated_by = current_user.user.user_id
    edit_record.updated_at = datetime.now()
    await ContractService.edit_payment_record_services(query_db, edit_record)
    logger.info('修改付款记录成功')
    return ResponseUtil.success(msg='修改成功')


@contract_controller.delete(
    '/paymentRecord/{record_id}',
    summary='删除付款记录接口',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('system:contract:remove')],
)
@Log(title='付款记录', business_type=BusinessType.DELETE)
async def delete_system_payment_record(
    request: Request,
    record_id: Annotated[int, Path(description='付款记录ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    await ContractService.delete_payment_record_services(query_db, record_id)
    logger.info('删除付款记录成功')
    return ResponseUtil.success(msg='删除成功')
