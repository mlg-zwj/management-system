from datetime import date, datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_admin.dao.design_change_dao import DesignChangeDao
from module_admin.dao.contract_dao import ContractDao
from module_admin.entity.do.design_change_do import DesignChange
from module_admin.entity.vo.contract_vo import ContractChangeModel
from module_admin.entity.do.part_do import Part
from module_admin.entity.do.work_order_do import WorkOrder
from module_admin.entity.vo.design_change_vo import (
    DesignChangeModel,
    DesignChangePageQueryModel,
    DeleteDesignChangeModel,
    DesignChangeReviewModel,
    DesignChangeConfirmModel,
)


class DesignChangeService:
    """
    设变管理模块服务层
    """

    @classmethod
    async def get_design_change_list_services(
        cls, db: AsyncSession, query_object: DesignChangePageQueryModel, is_page: bool = False
    ) -> PageModel | list[DesignChangeModel]:
        """
        获取设变申请列表信息
        """
        design_change_list_result = await DesignChangeDao.get_design_change_list(db, query_object, is_page)
        return design_change_list_result

    @classmethod
    async def add_design_change_services(cls, db: AsyncSession, design_change: DesignChangeModel) -> None:
        """
        新增设变申请信息
        """
        await DesignChangeDao.add_design_change_dao(db, design_change)
        await db.commit()

    @classmethod
    async def edit_design_change_services(cls, db: AsyncSession, design_change: DesignChangeModel) -> None:
        """
        编辑设变申请信息
        """
        design_change_dict = design_change.model_dump(exclude_unset=True, exclude={'created_at', 'updated_at'})
        await DesignChangeDao.edit_design_change_dao(db, design_change_dict)
        await db.commit()

    @classmethod
    async def delete_design_change_services(cls, db: AsyncSession, delete_design_change: DeleteDesignChangeModel) -> None:
        """
        删除设变申请信息
        """
        design_change_id_list = delete_design_change.ids.split(',') if delete_design_change.ids else []
        if design_change_id_list:
            await DesignChangeDao.delete_design_change_dao(db, [int(design_change_id) for design_change_id in design_change_id_list])
            await db.commit()

    @classmethod
    async def get_design_change_detail_services(cls, db: AsyncSession, design_change_id: int) -> DesignChange | None:
        """
        获取设变申请详细信息
        """
        design_change = await DesignChangeDao.get_design_change_by_id(db, design_change_id)
        return design_change

    @classmethod
    async def submit_design_change_services(cls, db: AsyncSession, design_change_id: int) -> None:
        """
        提交设变申请（状态从草稿变为待评审）
        """
        await DesignChangeDao.update_design_change_status(db, design_change_id, 2)
        await db.commit()

    @classmethod
    async def review_design_change_services(cls, db: AsyncSession, review: DesignChangeReviewModel, reviewer_id: int) -> None:
        """
        评审设变申请
        """
        if review.review_result == 1:
            await DesignChangeDao.update_design_change_status(
                db, review.id, 3, 
                reviewer_id=reviewer_id, 
                review_date=date.today(), 
                review_comment=review.review_comment
            )
        else:
            await DesignChangeDao.update_design_change_status(
                db, review.id, 6,
                reviewer_id=reviewer_id,
                review_date=date.today(),
                review_comment=review.review_comment
            )
        await db.commit()

    @classmethod
    async def confirm_design_change_services(
        cls, db: AsyncSession, confirm: DesignChangeConfirmModel, confirmer_id: int, confirmer_name: str
    ) -> None:
        """
        确认设变申请
        """
        design_change = await DesignChangeDao.get_design_change_by_id(db, confirm.id)
        if not design_change:
            return
        if confirm.confirm_result == 1:
            extra_fields = {
                'confirmer_id': confirmer_id,
                'confirm_date': date.today(),
            }
            if design_change.contract_id and not getattr(design_change, 'generated_contract_change_id', None):
                contract_change = await ContractDao.add_contract_change_dao(
                    db,
                    ContractChangeModel(
                        contract_id=design_change.contract_id,
                        change_type=2,
                        change_reason=f'{design_change.change_name or "设变"}：{design_change.reason or ""}'.strip('：'),
                        change_amount=design_change.estimated_cost,
                        change_date=datetime.now(),
                        created_by=confirmer_id,
                        created_by_name=confirmer_name,
                        created_at=datetime.now(),
                    ),
                )
                extra_fields['generated_contract_change_id'] = contract_change.id
            await DesignChangeDao.update_design_change_status(
                db, confirm.id, 4, **extra_fields
            )
        else:
            await DesignChangeDao.update_design_change_status(
                db, confirm.id, 6,
                confirmer_id=confirmer_id,
                confirm_date=date.today()
            )
        await db.commit()

    @classmethod
    async def analyze_impact_services(
        cls, db: AsyncSession,
        mold_id: int | None = None,
        part_id: int | None = None,
        process_id: int | None = None,
        contract_id: int | None = None
    ) -> dict[str, Any]:
        """
        分析设变影响范围
        
        :param mold_id: 模具ID
        :param part_id: 零件ID
        :param process_id: 工艺ID
        :param contract_id: 合同ID
        :return: 影响分析结果
        """
        result = {
            'affected_parts': [],
            'affected_work_orders': [],
            'affected_processes': [],
            'summary': {
                'total_parts': 0,
                'total_work_orders': 0,
                'total_processes': 0,
                'warning_message': ''
            }
        }
        
        if mold_id:
            parts = await db.execute(
                select(Part).where(Part.mold_id == mold_id, Part.is_deleted == 0)
            )
            result['affected_parts'] = [
                {'id': p.id, 'part_no': p.part_no, 'part_name': p.part_name, 'status': p.status}
                for p in parts.scalars().all()
            ]
            
            work_orders = await db.execute(
                select(WorkOrder).where(WorkOrder.mold_id == mold_id, WorkOrder.status.in_([0, 1, 2]), WorkOrder.is_deleted == 0)
            )
            result['affected_work_orders'] = [
                {'id': w.id, 'order_no': w.order_no, 'part_name': w.part_name, 'operation_name': w.operation_name, 'status': w.status, 'progress': w.progress}
                for w in work_orders.scalars().all()
            ]
        
        if part_id:
            work_orders = await db.execute(
                select(WorkOrder).where(WorkOrder.part_id == part_id, WorkOrder.status.in_([0, 1, 2]), WorkOrder.is_deleted == 0)
            )
            result['affected_work_orders'] = [
                {'id': w.id, 'order_no': w.order_no, 'part_name': w.part_name, 'operation_name': w.operation_name, 'status': w.status, 'progress': w.progress}
                for w in work_orders.scalars().all()
            ]
            
            part = await db.execute(select(Part).where(Part.id == part_id))
            part_data = part.scalars().first()
            if part_data and part_data.mold_id:
                sibling_parts = await db.execute(
                    select(Part).where(Part.mold_id == part_data.mold_id, Part.id != part_id, Part.is_deleted == 0)
                )
                result['affected_parts'] = [
                    {'id': p.id, 'part_no': p.part_no, 'part_name': p.part_name, 'status': p.status, 'relation': '同模具零件'}
                    for p in sibling_parts.scalars().all()
                ]
        
        result['summary']['total_parts'] = len(result['affected_parts'])
        result['summary']['total_work_orders'] = len(result['affected_work_orders'])
        
        if result['summary']['total_work_orders'] > 0:
            result['summary']['warning_message'] = f"警告：发现 {result['summary']['total_work_orders']} 个进行中的工单将受到影响！"
        
        return result
