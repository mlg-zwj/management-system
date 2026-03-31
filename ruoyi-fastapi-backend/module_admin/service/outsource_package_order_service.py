from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession

from exceptions.exception import ServiceException, ServiceWarning
from module_admin.dao.outsource_package_order_dao import OutsourcePackageOrderDao
from module_admin.dao.project_dao import ProjectDao
from module_admin.entity.do.outsource_package_order_do import OutsourcePackageOrder
from module_admin.entity.vo.outsource_package_order_vo import OutsourcePackageOrderModel
from module_admin.entity.vo.project_vo import ProjectModel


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
