from datetime import datetime
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from exceptions.exception import ServiceException
from module_admin.dao.production_exception_dao import ProductionExceptionDao
from module_admin.entity.vo.production_exception_vo import (
    ProductionExceptionActionModel,
    ProductionExceptionListQueryModel,
    ProductionExceptionModel,
    ProductionExceptionSaveModel,
)


class ProductionExceptionService:
    LEVELS = {'urgent', 'important', 'normal'}
    ACTIONS = {'process', 'progress', 'close'}

    @staticmethod
    def _clean_text(value: str | None) -> str:
        return (value or '').strip()

    @classmethod
    def _build_result(cls, row) -> dict[str, Any]:
        return ProductionExceptionModel.model_validate(row).model_dump(by_alias=True)

    @classmethod
    async def get_production_exception_list_services(
        cls, db: AsyncSession, query: ProductionExceptionListQueryModel
    ) -> list[dict[str, Any]]:
        rows = await ProductionExceptionDao.get_production_exception_list(db, query)
        return [cls._build_result(item) for item in rows]

    @classmethod
    async def get_production_exception_detail_services(cls, db: AsyncSession, exception_id: int) -> dict[str, Any]:
        row = await ProductionExceptionDao.get_production_exception_by_id(db, exception_id)
        if not row:
            raise ServiceException(message='生产异常记录不存在')
        return cls._build_result(row)

    @classmethod
    async def add_production_exception_services(
        cls, db: AsyncSession, payload: ProductionExceptionSaveModel
    ) -> dict[str, Any]:
        exception_type = cls._clean_text(payload.type)
        if not exception_type:
            raise ServiceException(message='异常类型不能为空')

        description = cls._clean_text(payload.description)
        if not description:
            raise ServiceException(message='异常描述不能为空')

        level = cls._clean_text(payload.level).lower() or 'normal'
        if level not in cls.LEVELS:
            raise ServiceException(message='异常等级不合法')

        now = datetime.now()
        model = ProductionExceptionModel(
            type=exception_type,
            level=level,
            affected_resource=cls._clean_text(payload.affected_resource) or None,
            description=description,
            est_hours=payload.est_hours,
            status='open',
            source='manual',
            created_at=now,
            lastmodified=now,
        )
        row = await ProductionExceptionDao.add_production_exception_dao(db, model)
        new_exception_id = row.id
        await db.commit()

        latest = await ProductionExceptionDao.get_production_exception_by_id(db, new_exception_id)
        if not latest:
            raise ServiceException(message='生产异常记录不存在')
        return cls._build_result(latest)

    @classmethod
    async def action_production_exception_services(
        cls,
        db: AsyncSession,
        payload: ProductionExceptionActionModel,
        current_user_name: str | None = None,
    ) -> dict[str, Any]:
        action = cls._clean_text(payload.action).lower()
        if action not in cls.ACTIONS:
            raise ServiceException(message='动作仅支持 process、progress、close')

        row = await ProductionExceptionDao.get_production_exception_by_id(db, payload.id)
        if not row:
            raise ServiceException(message='生产异常记录不存在')

        handler = cls._clean_text(payload.handler) or row.handler or cls._clean_text(current_user_name) or '系统'
        resolution = cls._clean_text(payload.resolution)
        if not resolution:
            resolution = '已处理完成' if action == 'close' else '处理中'

        update_payload = {
            'handler': handler,
            'resolution': resolution,
        }
        if action == 'close':
            update_payload['status'] = 'closed'
            update_payload['closed_at'] = datetime.now()
        else:
            update_payload['status'] = 'processing'
            update_payload['closed_at'] = None

        await ProductionExceptionDao.edit_production_exception_dao(db, payload.id, update_payload)
        await db.commit()

        latest = await ProductionExceptionDao.get_production_exception_by_id(db, payload.id)
        if not latest:
            raise ServiceException(message='生产异常记录不存在')
        return cls._build_result(latest)
