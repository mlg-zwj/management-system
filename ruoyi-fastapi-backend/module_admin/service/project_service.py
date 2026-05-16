import io
from datetime import datetime

import pandas as pd
from fastapi import UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from exceptions.exception import ModelValidatorException
from module_admin.dao.mold_dao import MoldDao
from module_admin.dao.outsource_package_order_dao import OutsourcePackageOrderDao
from module_admin.dao.project_dao import ProjectDao
from module_admin.entity.do.project_do import Project
from module_admin.service.message_center_service import MessageCenterService
from module_admin.service.mold_service import MoldService
from module_admin.service.outsource_package_order_service import OutsourcePackageOrderService
from module_admin.service.project_node_service import ProjectNodeService
from module_admin.entity.vo.project_vo import (
    DeleteProjectModel,
    ProjectExportModel,
    ProjectModel,
    ProjectPageQueryModel,
)
from utils.common_util import CamelCaseUtil
from utils.excel_util import ExcelUtil


class ProjectService:
    PROJECT_TYPE_TO_MOLD_TYPE = {
        1: '新模开发',
        2: '备模制作',
        3: '模具改模',
        4: '其他',
    }
    """
    项目管理模块服务层
    """

    @classmethod
    async def get_project_list_services(
        cls, db: AsyncSession, query_object: ProjectPageQueryModel, is_page: bool = False
    ) -> PageModel | list[ProjectModel]:
        """
        获取项目列表信息
        """
        project_list_result = await ProjectDao.get_project_list(db, query_object, is_page)
        return project_list_result

    @classmethod
    async def add_project_services(cls, db: AsyncSession, project: ProjectModel) -> None:
        """
        新增项目信息
        """
        cls._normalize_outsource_fields(project)
        db_project = await ProjectDao.add_project_dao(db, project)
        await ProjectNodeService.ensure_default_project_nodes_services(
            db, getattr(db_project, 'id', None), project.created_by
        )
        await cls._sync_mold_types_for_project(db, getattr(db_project, 'id', None), project.project_type)
        await OutsourcePackageOrderService.sync_package_by_project_services(
            db, ProjectModel.model_validate(db_project), project.created_by
        )
        await db.commit()

    @classmethod
    async def edit_project_services(cls, db: AsyncSession, project: ProjectModel) -> None:
        """
        编辑项目信息
        """
        old_project = await ProjectDao.get_project_by_id(db, project.id)
        cls._normalize_outsource_fields(project)
        project_dict = project.model_dump(exclude_unset=True, exclude={'created_at', 'updated_at'})
        if 'is_outsourcing' in project_dict or 'outsource_type' in project_dict:
            project_dict['outsource_type'] = project.outsource_type
        await ProjectDao.edit_project_dao(db, project_dict)
        db_project = await ProjectDao.get_project_by_id(db, project.id)
        if db_project:
            await cls._sync_mold_types_for_project(
                db,
                getattr(db_project, 'id', None),
                getattr(db_project, 'project_type', None),
            )
            await cls._handle_project_status_notice(db, old_project, db_project, project.updated_by)
            await OutsourcePackageOrderService.sync_package_by_project_services(
                db, ProjectModel.model_validate(db_project), project.updated_by
            )
        await db.commit()

    @classmethod
    async def _handle_project_status_notice(
        cls, db: AsyncSession, old_project: Project | None, new_project: Project, operator_id: int | None
    ) -> None:
        old_status = int(getattr(old_project, 'status', 0) or 0) if old_project else None
        new_status = int(getattr(new_project, 'status', 0) or 0)
        if old_status == new_status:
            return

        title = None
        content = None
        remark = '通知对象：业务、采购、生产、仓储'
        if new_status == 3:
            title = f'项目暂停通知-{new_project.project_no}'
            content = (
                f'项目 {new_project.project_no} / {new_project.project_name} 已被暂停。'
                '请业务、采购、生产、仓储相关环节暂停继续处理并复核在途事项。'
            )
        elif new_status == 4:
            title = f'项目终止通知-{new_project.project_no}'
            content = (
                f'项目 {new_project.project_no} / {new_project.project_name} 已被终止。'
                '请相关环节停止后续处理，并提示业务部门核算真实成本。'
            )

        if title and content:
            await MessageCenterService.create_notice(
                db,
                title=title,
                content=content,
                create_by=str(operator_id or 'system'),
                remark=remark,
            )

    @classmethod
    async def delete_project_services(cls, db: AsyncSession, delete_project: DeleteProjectModel) -> None:
        """
        删除项目信息
        """
        project_id_list = delete_project.ids.split(',') if delete_project.ids else []
        if project_id_list:
            project_ids = [int(project_id) for project_id in project_id_list]
            await cls._cascade_delete_project_ids(db, project_ids)
            await db.commit()

    @classmethod
    async def _cascade_delete_project_ids(cls, db: AsyncSession, project_ids: list[int]) -> None:
        molds = await MoldDao.get_molds_by_project_ids(db, project_ids)
        mold_ids = [int(mold.id) for mold in molds if getattr(mold, 'id', None) is not None]

        if mold_ids:
            await MoldService.cascade_delete_molds(db, mold_ids)
        await MoldDao.delete_mold_amounts_by_relation_ids(db, project_ids=project_ids, mold_ids=mold_ids)

        await OutsourcePackageOrderDao.delete_outsource_packages_by_project_ids(db, project_ids)
        await ProjectDao.delete_project_dao(db, project_ids)

    @classmethod
    async def get_project_detail_services(cls, db: AsyncSession, project_id: int) -> Project | None:
        """
        获取项目详细信息
        """
        project = await ProjectDao.get_project_by_id(db, project_id)
        return project

    @classmethod
    async def get_project_export_data_services(
        cls, db: AsyncSession, query_object: ProjectExportModel
    ) -> list[dict]:
        """
        根据导出范围获取项目导出数据
        """
        export_scope = query_object.export_scope or 'all'
        if export_scope == 'page':
            page_result = await ProjectDao.get_project_list(db, query_object, is_page=True)
            return [cls._normalize_project_item(item) for item in page_result.rows]

        if export_scope == 'selected':
            return [cls._normalize_project_item(item) for item in await ProjectDao.get_project_list(db, query_object, False)]

        query_object.ids = None
        return [cls._normalize_project_item(item) for item in await ProjectDao.get_project_list(db, query_object, False)]

    @classmethod
    async def export_project_list_services(cls, project_list: list[dict]) -> bytes:
        """
        导出项目列表
        """
        mapping_dict = {
            'projectNo': '项目编号',
            'projectName': '项目名称',
            'contractNo': '合同编号',
            'projectTypeText': '项目类型',
            'isOutsourcingText': '是否外协',
            'outsourceTypeText': '委外类型',
            'statusText': '状态',
            'startDateText': '计划开始日期',
            'endDateText': '计划完成日期',
            'actualStartDateText': '实际开始日期',
            'actualEndDateText': '实际完成日期',
            'remark': '备注',
        }
        export_rows = []
        for item in project_list:
            export_rows.append(
                {
                    'projectNo': item.get('projectNo'),
                    'projectName': item.get('projectName'),
                    'contractNo': item.get('contractNo'),
                    'projectTypeText': cls._project_type_label(item.get('projectType')),
                    'isOutsourcingText': cls._outsourcing_text(item.get('isOutsourcing')),
                    'outsourceTypeText': cls._outsource_type_text(item.get('outsourceType')),
                    'statusText': cls._status_text(item.get('status')),
                    'startDateText': cls._date_text(item.get('startDate')),
                    'endDateText': cls._date_text(item.get('endDate')),
                    'actualStartDateText': cls._date_text(item.get('actualStartDate')),
                    'actualEndDateText': cls._date_text(item.get('actualEndDate')),
                    'remark': item.get('remark'),
                }
            )
        return ExcelUtil.export_list2excel(export_rows, mapping_dict)

    @classmethod
    async def import_project_excel_services(
        cls,
        db: AsyncSession,
        file: UploadFile,
        current_user_id: int,
    ) -> dict:
        """
        导入项目Excel
        """
        contents = await file.read()
        await file.close()
        df = pd.read_excel(io.BytesIO(contents), dtype=object)
        df = df.where(pd.notnull(df), None)
        if df.empty:
            return {'totalCount': 0, 'createCount': 0, 'updateCount': 0}

        df.rename(columns=cls._header_mapping(), inplace=True)
        create_count = 0
        update_count = 0

        for index, row in df.iterrows():
            row_dict = row.to_dict()
            project_no = cls._clean(row_dict.get('project_no'))
            project_name = cls._clean(row_dict.get('project_name'))
            contract_no = cls._clean(row_dict.get('contract_no'))
            project_type = cls._normalize_project_type(row_dict.get('project_type'))
            status = cls._parse_status(row_dict.get('status'))

            if not project_no:
                raise ValueError(f'第 {index + 2} 行缺少项目编号')
            if not project_name:
                raise ValueError(f'第 {index + 2} 行缺少项目名称')
            if not contract_no:
                raise ValueError(f'第 {index + 2} 行缺少合同编号')
            if project_type is None:
                raise ValueError(f'第 {index + 2} 行项目类型无效')
            if status is None:
                raise ValueError(f'第 {index + 2} 行状态无效')

            project_data = ProjectModel(
                projectNo=project_no,
                projectName=project_name,
                contractNo=contract_no,
                projectType=project_type,
                isOutsourcing=cls._parse_outsourcing(row_dict.get('is_outsourcing')),
                outsourceType=cls._parse_outsource_type(row_dict.get('outsource_type')),
                status=status,
                startDate=cls._parse_datetime(row_dict.get('start_date')),
                endDate=cls._parse_datetime(row_dict.get('end_date')),
                actualStartDate=cls._parse_datetime(row_dict.get('actual_start_date') or row_dict.get('production_end_date')),
                actualEndDate=cls._parse_datetime(row_dict.get('actual_end_date')),
                remark=cls._clean(row_dict.get('remark')),
                updatedBy=current_user_id,
                updatedAt=datetime.now(),
            )
            cls._normalize_outsource_fields(project_data)

            exists_project = await ProjectDao.get_project_by_project_no(db, project_no)
            if exists_project:
                payload = project_data.model_dump(
                    by_alias=False,
                    exclude_unset=True,
                    exclude={'created_at', 'updated_at'},
                )
                payload['id'] = exists_project.id
                await ProjectDao.edit_project_dao(db, payload)
                await cls._sync_mold_types_for_project(db, exists_project.id, project_type)
                update_count += 1
            else:
                project_data.created_by = current_user_id
                project_data.created_at = datetime.now()
                db_project = await ProjectDao.add_project_dao(db, project_data)
                await ProjectNodeService.ensure_default_project_nodes_services(
                    db, getattr(db_project, 'id', None), current_user_id
                )
                await cls._sync_mold_types_for_project(db, getattr(db_project, 'id', None), project_type)
                create_count += 1

        await db.commit()
        return {
            'totalCount': len(df.index),
            'createCount': create_count,
            'updateCount': update_count,
        }

    @staticmethod
    def _normalize_project_item(item: dict | Project) -> dict:
        return CamelCaseUtil.transform_result(item)

    @staticmethod
    def _header_mapping() -> dict:
        return {
            '项目编号': 'project_no',
            'projectNo': 'project_no',
            'project_no': 'project_no',
            '项目名称': 'project_name',
            'projectName': 'project_name',
            'project_name': 'project_name',
            '合同编号': 'contract_no',
            'contractNo': 'contract_no',
            'contract_no': 'contract_no',
            '项目类型': 'project_type',
            'projectType': 'project_type',
            'project_type': 'project_type',
            '是否外协': 'is_outsourcing',
            'isOutsourcing': 'is_outsourcing',
            'is_outsourcing': 'is_outsourcing',
            '委外类型': 'outsource_type',
            'outsourceType': 'outsource_type',
            'outsource_type': 'outsource_type',
            '状态': 'status',
            '计划开始日期': 'start_date',
            '开始日期': 'start_date',
            'startDate': 'start_date',
            'start_date': 'start_date',
            '计划完成日期': 'end_date',
            '完成日期': 'end_date',
            'endDate': 'end_date',
            'end_date': 'end_date',
            '实际开始日期': 'actual_start_date',
            'actualStartDate': 'actual_start_date',
            'actual_start_date': 'actual_start_date',
            '生产完成日期': 'production_end_date',
            'productionEndDate': 'production_end_date',
            'production_end_date': 'production_end_date',
            '实际完成日期': 'actual_end_date',
            'actualEndDate': 'actual_end_date',
            'actual_end_date': 'actual_end_date',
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
    def _normalize_project_type(cls, value) -> int | None:
        text = cls._clean(value)
        if text is None:
            return None
        mapping = {
            '1': 1,
            '1.0': 1,
            '新模开发': 1,
            '新模': 1,
            '2': 2,
            '2.0': 2,
            '备模制作': 2,
            '备模': 2,
            '3': 3,
            '3.0': 3,
            '模具改模': 3,
            '改模': 3,
            '项目变更': 3,
            '内部修改': 3,
            '4': 4,
            '4.0': 4,
            '其他': 4,
        }
        return mapping.get(text)

    @staticmethod
    def _project_type_label(value: int | str | None) -> str:
        mapping = {1: '新模开发', 2: '备模制作', 3: '模具改模', 4: '其他'}
        return mapping.get(int(value), '-') if value not in (None, '') else '-'

    @classmethod
    def _parse_project_type(cls, value) -> int | None:
        if value in (None, ''):
            return None
        mapping = {
            '1': 1,
            '1.0': 1,
            '新模开发': 1,
            '新模': 1,
            '2': 2,
            '2.0': 2,
            '备模制作': 2,
            '备模': 2,
            '3': 3,
            '3.0': 3,
            '模具改模': 3,
            '改模': 3,
            '项目变更': 3,
            '内部修改': 3,
            '4': 4,
            '4.0': 4,
            '其他': 4,
        }
        text = cls._clean(value)
        return mapping.get(text)

    @classmethod
    def _parse_status(cls, value) -> int | None:
        if value in (None, ''):
            return None
        mapping = {
            '1': 1,
            '1.0': 1,
            '未开始': 1,
            '2': 2,
            '2.0': 2,
            '进行中': 2,
            '3': 3,
            '3.0': 3,
            '已暂停': 3,
            '4': 4,
            '4.0': 4,
            '已取消': 4,
            '5': 5,
            '5.0': 5,
            '已完成': 5,
        }
        text = cls._clean(value)
        return mapping.get(text)

    @classmethod
    def _parse_outsourcing(cls, value) -> int:
        if value in (None, ''):
            return 0
        mapping = {
            '0': 0,
            '0.0': 0,
            '否': 0,
            '1': 1,
            '1.0': 1,
            '是': 1,
        }
        text = cls._clean(value)
        return mapping.get(text, 0)

    @classmethod
    def _parse_outsource_type(cls, value) -> str | None:
        text = cls._clean(value)
        if not text:
            return None
        mapping = {
            'normal': 'normal',
            '普通委外': 'normal',
            'package': 'package',
            '外部整套承接': 'package',
        }
        return mapping.get(text)

    @staticmethod
    def _parse_datetime(value):
        if value in (None, ''):
            return None
        dt = pd.to_datetime(value, errors='coerce')
        if pd.isna(dt):
            return None
        return dt.to_pydatetime()

    @staticmethod
    def _project_type_text(value: int | str | None) -> str:
        mapping = {1: '新模开发', 2: '备模制作', 3: '模具改模', 4: '其他'}
        return mapping.get(int(value), '-') if value not in (None, '') else '-'

    @staticmethod
    def _outsourcing_text(value: int | str | None) -> str:
        mapping = {0: '否', 1: '是'}
        return mapping.get(int(value), '否') if value not in (None, '') else '否'

    @staticmethod
    def _outsource_type_text(value: str | None) -> str:
        mapping = {'normal': '普通委外', 'package': '外部整套承接'}
        return mapping.get(value, '-') if value else '-'

    @staticmethod
    def _normalize_outsource_fields(project: ProjectModel) -> None:
        if project.is_outsourcing == 1 and not project.outsource_type:
            raise ModelValidatorException(message='是否委外为“是”时，委外类型不能为空')
        if project.is_outsourcing != 1:
            project.outsource_type = None

    @staticmethod
    def _status_text(value: int | str | None) -> str:
        mapping = {1: '未开始', 2: '进行中', 3: '已暂停', 4: '已取消', 5: '已完成'}
        return mapping.get(int(value), '-') if value not in (None, '') else '-'

    @staticmethod
    def _date_text(value) -> str:
        if not value:
            return ''
        if isinstance(value, str):
            return value[:10]
        if isinstance(value, datetime):
            return value.strftime('%Y-%m-%d')
        return str(value)

    @classmethod
    async def _sync_mold_types_for_project(
        cls, db: AsyncSession, project_id: int | None, project_type: int | None
    ) -> None:
        if project_id is None:
            return
        await MoldDao.sync_mold_type_by_project_id(
            db,
            int(project_id),
            cls.PROJECT_TYPE_TO_MOLD_TYPE.get(project_type),
        )
