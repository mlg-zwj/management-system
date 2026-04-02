from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession

from exceptions.exception import ServiceException, ServiceWarning
from module_admin.dao.delay_agreement_dao import DelayAgreementDao
from module_admin.dao.design_change_dao import DesignChangeDao
from module_admin.dao.outsource_package_order_dao import OutsourcePackageOrderDao
from module_admin.dao.outsource_order_dao import OutsourceOrderDao, OutsourceTrackingDao
from module_admin.dao.project_dao import ProjectDao
from module_admin.dao.quality_agreement_dao import QualityAgreementDao
from module_admin.entity.do.outsource_package_order_do import OutsourcePackageOrder
from module_admin.entity.vo.delay_agreement_vo import DelayAgreementQueryModel
from module_admin.entity.vo.design_change_vo import DesignChangePageQueryModel
from module_admin.entity.vo.outsource_package_order_vo import OutsourcePackageOrderModel
from module_admin.entity.vo.outsource_order_vo import OutsourceOrderPageQueryModel
from module_admin.entity.vo.project_vo import ProjectModel
from module_admin.entity.vo.quality_agreement_vo import QualityAgreementQueryModel


class OutsourcePackageOrderService:
    @classmethod
    async def get_outsource_package_by_project_services(
        cls, db: AsyncSession, project_id: int
    ) -> OutsourcePackageOrder | None:
        project = await ProjectDao.get_project_by_id(db, project_id)
        if not project:
            raise ServiceException(message='项目不存在')
        project_model = ProjectModel.model_validate(project)
        if not cls._is_package_project(project_model):
            return None
        package = await OutsourcePackageOrderDao.get_outsource_package_by_project_id(db, project_id)
        if package:
            return package
        return await cls.sync_package_by_project_services(db, project_model, operator_id=None)

    @classmethod
    async def save_outsource_package_by_project_services(
        cls,
        db: AsyncSession,
        project_id: int,
        package_order: OutsourcePackageOrderModel,
        current_user_id: int,
    ) -> OutsourcePackageOrder:
        project = await ProjectDao.get_project_by_id(db, project_id)
        if not project:
            raise ServiceException(message='项目不存在')
        project_model = ProjectModel.model_validate(project)
        if not cls._is_package_project(project_model):
            raise ServiceWarning(message='当前项目不是外部整套承接场景，不能维护承接记录')

        existed = await cls.sync_package_by_project_services(db, project_model, current_user_id)
        package_data = package_order.model_dump(exclude_unset=True, exclude={'id', 'project_id', 'package_no'})
        package_data.update(
            {
                'id': existed.id,
                'project_id': project_model.id,
                'project_no': project_model.project_no,
                'project_name': project_model.project_name,
                'is_outsource_snapshot': project_model.is_outsourcing,
                'outsource_type_snapshot': project_model.outsource_type,
                'updated_by': current_user_id,
                'updated_at': datetime.now(),
            }
        )
        if not package_data.get('package_name'):
            package_data['package_name'] = existed.package_name
        await OutsourcePackageOrderDao.edit_outsource_package_dao(db, package_data)
        await db.commit()
        latest = await OutsourcePackageOrderDao.get_outsource_package_by_project_id(db, project_id)
        if not latest:
            raise ServiceException(message='承接记录保存失败')
        return latest

    @classmethod
    async def sync_package_by_project_services(
        cls, db: AsyncSession, project: ProjectModel, operator_id: int | None
    ) -> OutsourcePackageOrder | None:
        if not cls._is_package_project(project):
            return None

        existed = await OutsourcePackageOrderDao.get_outsource_package_by_project_id(db, project.id)
        package_name = existed.package_name if existed and existed.package_name else f'{project.project_name}-外部整套承接'
        package_data = {
            'package_name': package_name,
            'project_id': project.id,
            'project_no': project.project_no,
            'project_name': project.project_name,
            'is_outsource_snapshot': project.is_outsourcing,
            'outsource_type_snapshot': project.outsource_type,
            'contract_no': project.contract_no,
            'updated_by': operator_id or project.updated_by or project.created_by,
            'updated_at': datetime.now(),
        }

        if existed:
            package_data['id'] = existed.id
            await OutsourcePackageOrderDao.edit_outsource_package_dao(db, package_data)
            return existed

        package_no = await cls.generate_package_no(db)
        create_model = OutsourcePackageOrderModel(
            packageNo=package_no,
            packageName=package_name,
            projectId=project.id,
            projectNo=project.project_no,
            projectName=project.project_name,
            isOutsourceSnapshot=project.is_outsourcing,
            outsourceTypeSnapshot=project.outsource_type,
            contractNo=project.contract_no,
            status=1,
            currentNode='init',
            createdBy=operator_id or project.created_by,
            createdAt=datetime.now(),
            updatedBy=operator_id or project.updated_by or project.created_by,
            updatedAt=datetime.now(),
        )
        return await OutsourcePackageOrderDao.add_outsource_package_dao(db, create_model)

    @classmethod
    async def generate_package_no(cls, db: AsyncSession) -> str:
        today = datetime.now().strftime('%Y%m%d')
        prefix = f'PKG{today}'
        last_no = await OutsourcePackageOrderDao.get_latest_package_no(db, prefix)
        seq = int(last_no[-4:]) + 1 if last_no else 1
        return f'{prefix}{seq:04d}'

    @staticmethod
    def _is_package_project(project: ProjectModel) -> bool:
        return project.is_outsourcing == 1 and project.outsource_type == 'package'

    @classmethod
    async def get_outsource_package_trace_by_project_services(
        cls, db: AsyncSession, project_id: int
    ) -> dict:
        package = await cls.get_outsource_package_by_project_services(db, project_id)
        if not package:
            return {'package': None, 'nodeSummary': [], 'history': []}

        design_changes = await DesignChangeDao.get_design_change_list(
            db, DesignChangePageQueryModel(page_num=1, page_size=1000, project_id=project_id, package_id=package.id), False
        )
        delay_agreements = await DelayAgreementDao.get_delay_agreement_list(
            db, DelayAgreementQueryModel(page_num=1, page_size=1000, project_id=project_id, package_id=package.id), False
        )
        quality_agreements = await QualityAgreementDao.get_quality_agreement_list(
            db, QualityAgreementQueryModel(page_num=1, page_size=1000, project_id=project_id, package_id=package.id), False
        )
        outsource_orders = await OutsourceOrderDao.get_outsource_order_list(
            db, OutsourceOrderPageQueryModel(page_num=1, page_size=1000, project_id=project_id), False
        )

        latest_tracking = []
        for order in outsource_orders:
            tracking_rows = await OutsourceTrackingDao.get_tracking_by_order_id(db, int(order.get('id')))
            latest_tracking.extend(tracking_rows)

        current_node, status = cls._resolve_package_progress(
            package=package,
            design_changes=design_changes,
            delay_agreements=delay_agreements,
            quality_agreements=quality_agreements,
            outsource_orders=outsource_orders,
        )
        if package.current_node != current_node or int(package.status or 0) != status:
            await OutsourcePackageOrderDao.edit_outsource_package_dao(
                db,
                {
                    'id': int(package.id),
                    'current_node': current_node,
                    'status': status,
                    'updated_at': datetime.now(),
                },
            )
            await db.commit()
            package = await OutsourcePackageOrderDao.get_outsource_package_by_project_id(db, project_id)

        history = cls._build_trace_history(
            package=package,
            design_changes=design_changes,
            delay_agreements=delay_agreements,
            quality_agreements=quality_agreements,
            outsource_orders=outsource_orders,
            latest_tracking=latest_tracking,
        )

        node_summary = cls._build_node_summary(
            package=package,
            design_changes=design_changes,
            delay_agreements=delay_agreements,
            quality_agreements=quality_agreements,
            outsource_orders=outsource_orders,
        )

        return {
            'package': OutsourcePackageOrderModel.model_validate(package).model_dump(by_alias=True),
            'nodeSummary': node_summary,
            'history': history,
        }

    @classmethod
    def _resolve_package_progress(
        cls, *, package: OutsourcePackageOrder, design_changes: list, delay_agreements: list, quality_agreements: list, outsource_orders: list
    ) -> tuple[str, int]:
        if outsource_orders:
            active_outsource = [item for item in outsource_orders if int(item.get('status') or 0) in {0, 1, 2}]
            if active_outsource:
                return 'outsource_tracking', 2
            completed_outsource = [item for item in outsource_orders if int(item.get('status') or 0) == 3]
            if completed_outsource:
                return 'closed', 4

        if delay_agreements:
            return 'delay_agreement', 3
        if quality_agreements:
            return 'quality_agreement', 3
        confirmed_design_changes = [item for item in design_changes if int(item.get('status') or 0) in {4, 5}]
        if confirmed_design_changes:
            return 'change_contract', 3
        if package.contract_no:
            return 'purchase_contract', 2
        return 'init', 1

    @classmethod
    def _build_node_summary(
        cls, *, package: OutsourcePackageOrder, design_changes: list, delay_agreements: list, quality_agreements: list, outsource_orders: list
    ) -> list[dict]:
        confirmed_design_changes = [item for item in design_changes if int(item.get('status') or 0) in {4, 5}]
        active_outsource = [item for item in outsource_orders if int(item.get('status') or 0) in {0, 1, 2}]
        completed_outsource = [item for item in outsource_orders if int(item.get('status') or 0) == 3]
        return [
            {'node': 'init', 'label': '承接初始化', 'status': 'done'},
            {'node': 'purchase_contract', 'label': '采购合同', 'status': 'done' if package.contract_no else 'pending'},
            {'node': 'change_contract', 'label': '设变合同', 'status': 'done' if confirmed_design_changes else 'pending'},
            {'node': 'quality_agreement', 'label': '质量协议', 'status': 'done' if quality_agreements else 'pending'},
            {'node': 'delay_agreement', 'label': '延期协议', 'status': 'done' if delay_agreements else 'pending'},
            {
                'node': 'outsource_tracking',
                'label': '委外跟踪',
                'status': 'done' if completed_outsource else ('in_progress' if active_outsource else 'pending'),
            },
            {'node': 'closed', 'label': '归档完成', 'status': 'done' if package.current_node == 'closed' else 'pending'},
        ]

    @classmethod
    def _build_trace_history(
        cls, *, package: OutsourcePackageOrder, design_changes: list, delay_agreements: list, quality_agreements: list, outsource_orders: list, latest_tracking: list
    ) -> list[dict]:
        history = [
            {
                'type': 'package',
                'title': f'承接单 {package.package_no} 创建',
                'time': package.created_at,
                'content': package.package_name,
            }
        ]
        for item in design_changes:
            history.append(
                {
                    'type': 'design_change',
                    'title': f'设变 {item.get("changeNo")}',
                    'time': item.get('confirmDate') or item.get('applyDate') or item.get('createdAt'),
                    'content': item.get('changeName'),
                }
            )
        for item in quality_agreements:
            history.append(
                {
                    'type': 'quality_agreement',
                    'title': f'质量协议 {item.get("agreementNo")}',
                    'time': item.get('updatedAt') or item.get('createdAt'),
                    'content': item.get('qualityIssueTitle') or item.get('qualityIssueDesc'),
                }
            )
        for item in delay_agreements:
            history.append(
                {
                    'type': 'delay_agreement',
                    'title': f'延期协议 {item.get("agreementNo")}',
                    'time': item.get('updatedAt') or item.get('createdAt'),
                    'content': item.get('delayReason'),
                }
            )
        for item in outsource_orders:
            history.append(
                {
                    'type': 'outsource_order',
                    'title': f'委外单 {item.get("orderNo")}',
                    'time': item.get('updatedAt') or item.get('createdAt'),
                    'content': f'{item.get("partName") or "-"} / {item.get("operationName") or "-"}',
                }
            )
        for item in latest_tracking:
            history.append(
                {
                    'type': 'tracking',
                    'title': f'委外跟踪 {item.tracker_name or ""}'.strip(),
                    'time': item.tracking_time,
                    'content': item.tracking_content,
                }
            )
        history.sort(key=lambda item: item.get('time') or datetime.min, reverse=True)
        return history
