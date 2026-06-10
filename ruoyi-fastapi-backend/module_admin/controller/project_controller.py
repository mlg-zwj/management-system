from datetime import date, datetime
from typing import Annotated

from fastapi import File, Form, Path, Query, Request, Response, UploadFile
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from common.annotation.log_annotation import Log
from common.aspect.db_seesion import DBSessionDependency
from common.aspect.interface_auth import UserInterfaceAuthDependency
from common.aspect.pre_auth import CurrentUserDependency, PreAuthDependency
from common.enums import BusinessType
from common.constant import with_exception_form_read_perms
from common.router import APIRouterPro
from common.vo import DataResponseModel, DynamicResponseModel, PageResponseModel, ResponseBaseModel
from module_admin.entity.vo.delay_agreement_vo import DelayAgreementModel, DelayAgreementQueryModel
from module_admin.entity.vo.design_change_vo import (
    DesignChangeConfirmModel,
    DesignChangeModel,
    DesignChangePageQueryModel,
    DesignChangeReviewModel,
)
from module_admin.entity.vo.outsource_package_order_vo import OutsourcePackageOrderModel
from module_admin.entity.vo.quality_agreement_vo import QualityAgreementModel, QualityAgreementQueryModel
from module_admin.entity.vo.project_vo import (
    DeleteProjectModel,
    ProjectExportModel,
    ProjectModel,
    ProjectPageQueryModel,
)
from module_admin.entity.vo.user_vo import CurrentUserModel
from module_admin.service.outsource_package_order_service import OutsourcePackageOrderService
from module_admin.service.delay_agreement_service import DelayAgreementService
from module_admin.service.design_change_service import DesignChangeService
from module_admin.service.project_service import ProjectService
from module_admin.service.quality_agreement_service import QualityAgreementService
from utils.common_util import bytes2file_response
from utils.log_util import logger
from utils.response_util import ResponseUtil

project_controller = APIRouterPro(
    prefix='/system/project', order_num=10, tags=['系统管理-项目管理'], dependencies=[PreAuthDependency()]
)


@project_controller.get(
    '/list',
    summary='获取项目分页列表接口',
    description='用于获取项目分页列表',
    response_model=PageResponseModel[ProjectModel],
    dependencies=[UserInterfaceAuthDependency(with_exception_form_read_perms('system:project:list'))],
)
async def get_system_project_list(
    request: Request,
    project_page_query: Annotated[ProjectPageQueryModel, Query()],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    project_page_query_result = await ProjectService.get_project_list_services(query_db, project_page_query, is_page=True)
    logger.info('获取项目列表成功')
    return ResponseUtil.success(model_content=project_page_query_result)


@project_controller.post(
    '/export',
    summary='导出项目列表接口',
    description='用于导出符合条件的项目数据',
    response_class=StreamingResponse,
    dependencies=[UserInterfaceAuthDependency('system:project:list')],
)
@Log(title='项目管理', business_type=BusinessType.EXPORT)
async def export_system_project_list(
    request: Request,
    project_export_query: Annotated[ProjectExportModel, Form()],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    project_query_result = await ProjectService.get_project_export_data_services(query_db, project_export_query)
    project_export_result = await ProjectService.export_project_list_services(project_query_result)
    logger.info('导出项目成功')
    return ResponseUtil.streaming(data=bytes2file_response(project_export_result))


@project_controller.post(
    '/import',
    summary='导入项目Excel接口',
    description='用于导入项目Excel数据',
    response_model=DynamicResponseModel,
    dependencies=[UserInterfaceAuthDependency('system:project:add')],
)
@Log(title='项目管理', business_type=BusinessType.IMPORT)
async def import_system_project_excel(
    request: Request,
    file: UploadFile = File(..., description='Excel文件'),
    query_db: Annotated[AsyncSession, DBSessionDependency()] = None,
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()] = None,
) -> Response:
    try:
        result = await ProjectService.import_project_excel_services(
            query_db, file, current_user.user.user_id
        )
        logger.info(f'用户 {current_user.user.user_name} 导入项目Excel成功')
        return ResponseUtil.success(data=result, msg='导入成功')
    except Exception as e:
        await query_db.rollback()
        logger.error(f'导入项目Excel失败: {e}')
        return ResponseUtil.error(msg=f'导入失败: {str(e)}')


@project_controller.post(
    '',
    summary='新增项目接口',
    description='用于新增项目',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('system:project:add')],
)
@Log(title='项目管理', business_type=BusinessType.INSERT)
async def add_system_project(
    request: Request,
    add_project: ProjectModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    add_project.created_by = current_user.user.user_id
    add_project.created_at = datetime.now()
    await ProjectService.add_project_services(query_db, add_project)
    logger.info('新增项目成功')
    return ResponseUtil.success(msg='新增成功')


@project_controller.put(
    '',
    summary='编辑项目接口',
    description='用于编辑项目',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('system:project:edit')],
)
@Log(title='项目管理', business_type=BusinessType.UPDATE)
async def edit_system_project(
    request: Request,
    edit_project: ProjectModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    edit_project.updated_at = datetime.now()
    edit_project.updated_by = current_user.user.user_id
    await ProjectService.edit_project_services(query_db, edit_project)
    logger.info('编辑项目成功')
    return ResponseUtil.success(msg='修改成功')


@project_controller.delete(
    '/{project_ids}',
    summary='删除项目接口',
    description='用于删除项目',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('system:project:remove')],
)
@Log(title='项目管理', business_type=BusinessType.DELETE)
async def delete_system_project(
    request: Request,
    project_ids: Annotated[str, Path(description='需要删除的项目ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    delete_project = DeleteProjectModel(ids=project_ids)
    await ProjectService.delete_project_services(query_db, delete_project)
    logger.info('删除项目成功')
    return ResponseUtil.success(msg='删除成功')


@project_controller.get(
    '/{project_id}',
    summary='获取项目详情接口',
    description='用于获取指定项目的详情信息',
    response_model=DynamicResponseModel[ProjectModel],
    dependencies=[UserInterfaceAuthDependency('system:project:query')],
)
async def query_detail_system_project(
    request: Request,
    project_id: Annotated[int, Path(description='项目ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    detail_project_result = await ProjectService.get_project_detail_services(query_db, project_id)
    logger.info(f'获取project_id为{project_id}的信息成功')
    project_model = ProjectModel.model_validate(detail_project_result) if detail_project_result else None
    return ResponseUtil.success(model_content=project_model)


@project_controller.get(
    '/{project_id}/outsourcePackage',
    summary='获取项目外部整套承接记录',
    description='按项目查询外部整套承接记录',
    response_model=DynamicResponseModel,
    dependencies=[UserInterfaceAuthDependency('system:project:query')],
)
async def query_project_outsource_package(
    request: Request,
    project_id: Annotated[int, Path(description='项目ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    package_result = await OutsourcePackageOrderService.get_outsource_package_by_project_services(query_db, project_id)
    package_model = OutsourcePackageOrderModel.model_validate(package_result) if package_result else None
    return ResponseUtil.success(data=package_model.model_dump(by_alias=True) if package_model else None)


@project_controller.put(
    '/{project_id}/outsourcePackage',
    summary='保存项目外部整套承接记录',
    description='按项目维护外部整套承接记录',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('system:project:edit')],
)
@Log(title='外部整套承接', business_type=BusinessType.UPDATE)
async def edit_project_outsource_package(
    request: Request,
    project_id: Annotated[int, Path(description='项目ID')],
    edit_package: OutsourcePackageOrderModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    await OutsourcePackageOrderService.save_outsource_package_by_project_services(
        query_db, project_id, edit_package, current_user.user.user_id
    )
    return ResponseUtil.success(msg='保存成功')


@project_controller.get(
    '/{project_id}/outsourcePackage/trace',
    summary='获取项目外部整套承接节点跟踪',
    description='按项目查询外部整套承接节点进度、历史轨迹与关键环节串联信息',
    response_model=DataResponseModel[dict],
    dependencies=[UserInterfaceAuthDependency('system:project:query')],
)
async def query_project_outsource_package_trace(
    request: Request,
    project_id: Annotated[int, Path(description='项目ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    result = await OutsourcePackageOrderService.get_outsource_package_trace_by_project_services(query_db, project_id)
    return ResponseUtil.success(data=result)


@project_controller.get(
    '/{project_id}/designChanges',
    summary='获取项目设变记录',
    description='按项目查询外部整套承接相关设变记录',
    response_model=DataResponseModel[list[DesignChangeModel]],
    dependencies=[UserInterfaceAuthDependency('system:project:query')],
)
async def query_project_design_changes(
    request: Request,
    project_id: Annotated[int, Path(description='项目ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    package_result = await OutsourcePackageOrderService.get_outsource_package_by_project_services(query_db, project_id)
    query_model = DesignChangePageQueryModel(pageNum=1, pageSize=1000, projectId=project_id)
    if package_result:
        query_model.package_id = package_result.id
    design_changes = await DesignChangeService.get_design_change_list_services(query_db, query_model, is_page=False)
    return ResponseUtil.success(
        data=[DesignChangeModel.model_validate(item).model_dump(by_alias=True) for item in design_changes]
    )


@project_controller.post(
    '/{project_id}/designChanges',
    summary='新增项目设变记录',
    description='在项目详情中新增设变记录',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('system:project:edit')],
)
@Log(title='项目设变', business_type=BusinessType.INSERT)
async def add_project_design_change(
    request: Request,
    project_id: Annotated[int, Path(description='项目ID')],
    add_design_change: DesignChangeModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    project = await ProjectService.get_project_detail_services(query_db, project_id)
    package_result = await OutsourcePackageOrderService.get_outsource_package_by_project_services(query_db, project_id)
    add_design_change.project_id = project_id
    add_design_change.project_no = project.project_no if project else None
    add_design_change.package_id = package_result.id if package_result else None
    add_design_change.package_no = package_result.package_no if package_result else None
    add_design_change.contract_id = add_design_change.contract_id or (package_result.contract_id if package_result else None)
    add_design_change.contract_no = add_design_change.contract_no or (
        package_result.contract_no if package_result else (project.contract_no if project else None)
    )
    add_design_change.created_by = current_user.user.user_id
    add_design_change.applicant_id = current_user.user.user_id
    add_design_change.applicant_name = current_user.user.nick_name
    add_design_change.created_at = datetime.now()
    add_design_change.status = add_design_change.status or 1
    if not add_design_change.apply_date:
        add_design_change.apply_date = date.today()
    await DesignChangeService.add_design_change_services(query_db, add_design_change)
    return ResponseUtil.success(msg='新增成功')


@project_controller.post(
    '/designChanges/{design_change_id}/submit',
    summary='提交项目设变记录',
    description='在项目详情中提交设变记录',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('system:project:edit')],
)
@Log(title='项目设变', business_type=BusinessType.UPDATE)
async def submit_project_design_change(
    request: Request,
    design_change_id: Annotated[int, Path(description='设变申请ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    await DesignChangeService.submit_design_change_services(query_db, design_change_id)
    return ResponseUtil.success(msg='提交成功')


@project_controller.post(
    '/designChanges/review',
    summary='评审项目设变记录',
    description='在项目详情中评审设变记录',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('system:project:edit')],
)
@Log(title='项目设变', business_type=BusinessType.UPDATE)
async def review_project_design_change(
    request: Request,
    review: DesignChangeReviewModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    await DesignChangeService.review_design_change_services(query_db, review, current_user.user.user_id)
    return ResponseUtil.success(msg='评审成功')


@project_controller.post(
    '/designChanges/confirm',
    summary='确认项目设变记录',
    description='在项目详情中确认设变记录',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('system:project:edit')],
)
@Log(title='项目设变', business_type=BusinessType.UPDATE)
async def confirm_project_design_change(
    request: Request,
    confirm: DesignChangeConfirmModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    await DesignChangeService.confirm_design_change_services(
        query_db, confirm, current_user.user.user_id, current_user.user.nick_name
    )
    return ResponseUtil.success(msg='确认成功')


@project_controller.get(
    '/{project_id}/delayAgreements',
    summary='获取项目延期协议',
    description='按项目查询外部整套承接相关延期协议',
    response_model=DataResponseModel[list[DelayAgreementModel]],
    dependencies=[UserInterfaceAuthDependency('system:project:query')],
)
async def query_project_delay_agreements(
    request: Request,
    project_id: Annotated[int, Path(description='项目ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    package_result = await OutsourcePackageOrderService.get_outsource_package_by_project_services(query_db, project_id)
    query_model = DelayAgreementQueryModel(pageNum=1, pageSize=1000, projectId=project_id)
    if package_result:
        query_model.package_id = package_result.id
    agreements = await DelayAgreementService.get_delay_agreement_list_services(query_db, query_model, is_page=False)
    return ResponseUtil.success(
        data=[DelayAgreementModel.model_validate(item).model_dump(by_alias=True) for item in agreements]
    )


@project_controller.post(
    '/{project_id}/delayAgreements',
    summary='新增项目延期协议',
    description='在项目详情中新增延期协议',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('system:project:edit')],
)
@Log(title='延期协议', business_type=BusinessType.INSERT)
async def add_project_delay_agreement(
    request: Request,
    project_id: Annotated[int, Path(description='项目ID')],
    add_agreement: DelayAgreementModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    project = await ProjectService.get_project_detail_services(query_db, project_id)
    package_result = await OutsourcePackageOrderService.get_outsource_package_by_project_services(query_db, project_id)
    add_agreement.project_id = project_id
    add_agreement.project_name = add_agreement.project_name or (project.project_name if project else None)
    add_agreement.package_id = add_agreement.package_id or (package_result.id if package_result else None)
    add_agreement.package_no = add_agreement.package_no or (package_result.package_no if package_result else None)
    add_agreement.contract_id = add_agreement.contract_id or (package_result.contract_id if package_result else None)
    add_agreement.contract_no = add_agreement.contract_no or (
        package_result.contract_no if package_result else (project.contract_no if project else None)
    )
    add_agreement.created_by = current_user.user.user_id
    add_agreement.created_at = datetime.now()
    if add_agreement.original_date and add_agreement.new_date:
        add_agreement.delay_days = (add_agreement.new_date - add_agreement.original_date).days
    await DelayAgreementService.add_delay_agreement_services(query_db, add_agreement)
    return ResponseUtil.success(msg='新增成功')


@project_controller.put(
    '/{project_id}/delayAgreements',
    summary='修改项目延期协议',
    description='在项目详情中修改延期协议',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('system:project:edit')],
)
@Log(title='延期协议', business_type=BusinessType.UPDATE)
async def edit_project_delay_agreement(
    request: Request,
    project_id: Annotated[int, Path(description='项目ID')],
    edit_agreement: DelayAgreementModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    edit_agreement.updated_by = current_user.user.user_id
    edit_agreement.updated_at = datetime.now()
    await DelayAgreementService.edit_delay_agreement_services(query_db, edit_agreement)
    return ResponseUtil.success(msg='修改成功')


@project_controller.get(
    '/{project_id}/qualityAgreements',
    summary='获取项目质量协议',
    description='按项目查询外部整套承接相关质量协议',
    response_model=DataResponseModel[list[QualityAgreementModel]],
    dependencies=[UserInterfaceAuthDependency('system:project:query')],
)
async def query_project_quality_agreements(
    request: Request,
    project_id: Annotated[int, Path(description='项目ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    package_result = await OutsourcePackageOrderService.get_outsource_package_by_project_services(query_db, project_id)
    query_model = QualityAgreementQueryModel(pageNum=1, pageSize=1000, projectId=project_id)
    if package_result:
        query_model.package_id = package_result.id
    agreements = await QualityAgreementService.get_quality_agreement_list_services(query_db, query_model, is_page=False)
    return ResponseUtil.success(
        data=[QualityAgreementModel.model_validate(item).model_dump(by_alias=True) for item in agreements]
    )


@project_controller.post(
    '/{project_id}/qualityAgreements',
    summary='新增项目质量协议',
    description='在项目详情中新增质量协议',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('system:project:edit')],
)
@Log(title='质量协议', business_type=BusinessType.INSERT)
async def add_project_quality_agreement(
    request: Request,
    project_id: Annotated[int, Path(description='项目ID')],
    add_agreement: QualityAgreementModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    project = await ProjectService.get_project_detail_services(query_db, project_id)
    package_result = await OutsourcePackageOrderService.get_outsource_package_by_project_services(query_db, project_id)
    add_agreement.project_id = project_id
    add_agreement.project_name = add_agreement.project_name or (project.project_name if project else None)
    add_agreement.package_id = add_agreement.package_id or (package_result.id if package_result else None)
    add_agreement.package_no = add_agreement.package_no or (package_result.package_no if package_result else None)
    add_agreement.contract_id = add_agreement.contract_id or (package_result.contract_id if package_result else None)
    add_agreement.contract_no = add_agreement.contract_no or (
        package_result.contract_no if package_result else (project.contract_no if project else None)
    )
    add_agreement.created_by = current_user.user.user_id
    add_agreement.created_at = datetime.now()
    await QualityAgreementService.add_quality_agreement_services(query_db, add_agreement)
    return ResponseUtil.success(msg='新增成功')


@project_controller.put(
    '/{project_id}/qualityAgreements',
    summary='修改项目质量协议',
    description='在项目详情中修改质量协议',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('system:project:edit')],
)
@Log(title='质量协议', business_type=BusinessType.UPDATE)
async def edit_project_quality_agreement(
    request: Request,
    project_id: Annotated[int, Path(description='项目ID')],
    edit_agreement: QualityAgreementModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    edit_agreement.updated_by = current_user.user.user_id
    edit_agreement.updated_at = datetime.now()
    await QualityAgreementService.edit_quality_agreement_services(query_db, edit_agreement)
    return ResponseUtil.success(msg='修改成功')
