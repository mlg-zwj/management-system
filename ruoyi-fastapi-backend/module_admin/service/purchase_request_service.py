from datetime import datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_admin.dao.purchase_request_dao import PurchaseRequestDao
from module_admin.dao.purchase_request_detail_dao import PurchaseRequestDetailDao
from module_admin.dao.purchase_request_split_group_dao import PurchaseRequestSplitGroupDao
from module_admin.entity.do.purchase_request_do import PurchaseRequest
from module_admin.entity.vo.purchase_request_vo import (
    PurchaseRequestModel,
    PurchaseRequestPageQueryModel,
    DeletePurchaseRequestModel,
)
from module_admin.service.message_center_service import MessageCenterService
from module_admin.service.purchase_request_detail_service import PurchaseRequestDetailService


class PurchaseRequestService:
    """
    采购申请单服务层
    """

    PROCUREMENT_META_LABELS = {
        'mold': '\u6a21\u5177',
        'trial_material': '\u8bd5\u6a21\u6599',
        'fixed_asset': '\u56fa\u5b9a\u8d44\u4ea7',
        'office_supply': '\u529e\u516c\u7528\u54c1',
        'service': '\u670d\u52a1',
        'misc': '\u6742\u9879',
        'packaging_material': '\u5305\u88c5\u7269\u6599',
        'hardware_standard': '五金',
        'steel_plate': '钢料',
        'auxiliary': '辅料',
        'project_custom': '项目非标',
        'outsource_supply': '委外供料',
    }

    DECISION_STATUS_LABELS = {
        'pending': '待决策',
        'partial_confirmed': '部分确认',
        'confirmed': '已确认',
        'cancelled': '已取消',
    }

    @classmethod
    def _label_procurement_meta(cls, value: str | None) -> str | None:
        if not value:
            return None
        normalized = str(value).strip().lower()
        if not normalized:
            return None
        return cls.PROCUREMENT_META_LABELS.get(normalized, value)

    @classmethod
    def _join_summary_values(cls, values: list[str]) -> str | None:
        summary_values: list[str] = []
        for value in values:
            text = str(value or '').strip()
            if text and text not in summary_values:
                summary_values.append(text)
        if not summary_values:
            return None
        if len(summary_values) <= 3:
            return '、'.join(summary_values)
        return f"{'、'.join(summary_values[:3])}等{len(summary_values)}项"

    @classmethod
    def _build_request_summary(cls, request_row: dict, request_details: list) -> dict:
        detail_count = len(request_details)
        confirmed_detail_count = sum(
            1 for detail in request_details if int(getattr(detail, 'supplier_confirmed_flag', 0) or 0) == 1
        )

        material_category_values: list[str] = []
        procurement_strategy_values: list[str] = []
        final_supplier_values: list[str] = []
        for detail in request_details:
            material_category = PurchaseRequestDetailService._normalize_material_category(
                getattr(detail, 'material_category', None)
            )
            procurement_strategy = PurchaseRequestDetailService._normalize_procurement_strategy(
                getattr(detail, 'procurement_strategy', None)
            )
            category_label = cls._label_procurement_meta(material_category)
            strategy_label = cls._label_procurement_meta(procurement_strategy)
            if category_label:
                material_category_values.append(category_label)
            if strategy_label:
                procurement_strategy_values.append(strategy_label)
            if int(getattr(detail, 'supplier_confirmed_flag', 0) or 0) == 1:
                supplier_name = str(getattr(detail, 'supplier_name', '') or '').strip()
                if supplier_name:
                    final_supplier_values.append(supplier_name)

        request_status = int(request_row.get('status') or 0)
        if request_status == 4:
            decision_status = 'cancelled'
        elif detail_count == 0 or confirmed_detail_count == 0:
            decision_status = 'pending'
        elif confirmed_detail_count < detail_count:
            decision_status = 'partial_confirmed'
        else:
            decision_status = 'confirmed'

        return {
            'materialCategorySummary': cls._join_summary_values(material_category_values) or '-',
            'procurementStrategySummary': cls._join_summary_values(procurement_strategy_values) or '-',
            'decisionStatus': decision_status,
            'decisionStatusLabel': cls.DECISION_STATUS_LABELS.get(decision_status, decision_status),
            'finalSupplierSummary': cls._join_summary_values(final_supplier_values) or '待确认',
            'detailCount': detail_count,
            'confirmedDetailCount': confirmed_detail_count,
        }

    @classmethod
    async def _enrich_purchase_request_rows(cls, db: AsyncSession, rows: list[dict]) -> list[dict]:
        request_ids = [int(item.get('id')) for item in rows if item.get('id') is not None]
        detail_map: dict[int, list] = {request_id: [] for request_id in request_ids}
        detail_list = await PurchaseRequestDetailDao.get_purchase_request_detail_list_by_request_ids(db, request_ids)
        for detail in detail_list:
            request_id = int(getattr(detail, 'request_id', 0) or 0)
            if request_id <= 0:
                continue
            detail_map.setdefault(request_id, []).append(detail)

        enriched_rows: list[dict] = []
        for row in rows:
            request_id = int(row.get('id') or 0)
            enriched_rows.append(
                {
                    **row,
                    **cls._build_request_summary(row, detail_map.get(request_id, [])),
                }
            )
        return enriched_rows

    @classmethod
    async def get_purchase_request_list_services(
        cls, db: AsyncSession, query_object: PurchaseRequestPageQueryModel, is_page: bool = False
    ) -> PageModel | list[PurchaseRequestModel]:
        purchase_request_list_result = await PurchaseRequestDao.get_purchase_request_list(db, query_object, is_page)
        if isinstance(purchase_request_list_result, PageModel):
            purchase_request_list_result.rows = await cls._enrich_purchase_request_rows(
                db, list(purchase_request_list_result.rows or [])
            )
        elif isinstance(purchase_request_list_result, list):
            purchase_request_list_result = await cls._enrich_purchase_request_rows(db, purchase_request_list_result)
        return purchase_request_list_result

    @classmethod
    async def add_purchase_request_services(cls, db: AsyncSession, purchase_request: PurchaseRequestModel) -> int:
        if not purchase_request.request_no:
            purchase_request.request_no = await cls.generate_request_no(db)
        if purchase_request.status is None:
            purchase_request.status = 0
        db_purchase_request = await PurchaseRequestDao.add_purchase_request_dao(db, purchase_request)
        purchase_request_id = db_purchase_request.id
        operator_name = purchase_request.applicant_name or str(purchase_request.created_by or '系统')
        await MessageCenterService.create_business_trace(
            db,
            title=f'采购申请发起-{db_purchase_request.request_no}',
            content=f'{operator_name} 发起了采购申请 {db_purchase_request.request_no}，当前状态为待审批。',
            module_name='采购申请',
            business_type='purchase_request',
            business_id=int(purchase_request_id),
            business_no=db_purchase_request.request_no,
            operator_name=operator_name,
            operation_type='submit',
            operation_type_label='发起申请',
            operation_status='pending',
            operation_status_label='待审批',
            message_type='approval',
            action_code='approve_purchase_request',
        )
        await db.commit()
        return purchase_request_id

    @classmethod
    async def generate_request_no(cls, db: AsyncSession) -> str:
        prefix = datetime.now().strftime('PR%Y%m%d%H%M%S')
        result = await db.execute(
            select(PurchaseRequest.request_no)
            .where(PurchaseRequest.request_no.like(f'{prefix}%'))
            .order_by(PurchaseRequest.request_no.desc())
            .limit(1)
        )
        last_no = result.scalar()
        if not last_no:
            return prefix

        suffix = last_no.replace(prefix, '', 1)
        if suffix.isdigit():
            return f'{prefix}{int(suffix) + 1:02d}'
        return f'{prefix}01'

    @classmethod
    async def edit_purchase_request_services(cls, db: AsyncSession, purchase_request: PurchaseRequestModel) -> None:
        purchase_request_dict = purchase_request.model_dump(exclude_unset=True, exclude={'created_at', 'updated_at'})
        await PurchaseRequestDao.edit_purchase_request_dao(db, purchase_request_dict)
        await db.commit()

    @classmethod
    async def delete_purchase_request_services(cls, db: AsyncSession, delete_purchase_request: DeletePurchaseRequestModel) -> None:
        purchase_request_id_list = delete_purchase_request.ids.split(',') if delete_purchase_request.ids else []
        if purchase_request_id_list:
            request_ids = [int(purchase_request_id) for purchase_request_id in purchase_request_id_list]
            detail_ids: list[int] = []
            bom_ids: set[int] = set()
            for request_id in request_ids:
                purchase_request = await PurchaseRequestDao.get_purchase_request_by_id(db, request_id)
                if not purchase_request:
                    raise ValueError(f'采购申请不存在: {request_id}')
                current_status = int(getattr(purchase_request, 'status', 0) or 0)
                if current_status not in {0, 4}:
                    raise ValueError('只有待审批或已取消状态的采购申请允许删除')
                detail_list = await PurchaseRequestDetailDao.get_purchase_request_detail_list_by_request_id(db, request_id)
                detail_ids.extend([detail.id for detail in detail_list if detail.id is not None])
                bom_ids.update(int(detail.bom_id) for detail in detail_list if detail.bom_id is not None)
            await PurchaseRequestDetailService.assert_no_related_order_details(db, detail_ids)
            if detail_ids:
                await PurchaseRequestDetailService.cleanup_stage4_artifacts_for_details(db, detail_ids)
                await PurchaseRequestDetailDao.delete_purchase_request_detail_dao(db, detail_ids)
            await PurchaseRequestSplitGroupDao.delete_groups_by_request_ids(db, request_ids)
            await PurchaseRequestDao.delete_purchase_request_dao(db, request_ids)
            await PurchaseRequestDetailService._sync_bom_purchase_state(db, bom_ids)
            await db.commit()

    @classmethod
    async def get_purchase_request_detail_services(cls, db: AsyncSession, purchase_request_id: int) -> PurchaseRequest | None:
        purchase_request = await PurchaseRequestDao.get_purchase_request_by_id(db, purchase_request_id)
        return purchase_request

    @classmethod
    async def approve_purchase_request_services(
        cls, db: AsyncSession, purchase_request_id: int, approval_id: int, approval_name: str
    ) -> None:
        purchase_request = await PurchaseRequestDao.get_purchase_request_by_id(db, purchase_request_id)
        if not purchase_request:
            raise ValueError('采购申请不存在')
        if purchase_request.status != 0:
            raise ValueError('只有待审批状态的采购申请才能审批')
        update_dict = {
            'id': purchase_request_id,
            'status': 1,
            'approval_id': approval_id,
            'approval_name': approval_name,
            'approval_time': datetime.now()
        }
        await PurchaseRequestDao.edit_purchase_request_dao(db, update_dict)
        operator_name = approval_name or str(approval_id)
        await MessageCenterService.create_business_trace(
            db,
            title=f'采购申请审批通过-{purchase_request.request_no}',
            content=f'{operator_name} 审批通过了采购申请 {purchase_request.request_no}。',
            module_name='采购申请',
            business_type='purchase_request',
            business_id=int(purchase_request_id),
            business_no=purchase_request.request_no,
            operator_name=operator_name,
            operation_type='approve',
            operation_type_label='审批通过',
            operation_status='approved',
            operation_status_label='已审批',
            message_type='approval',
        )
        await db.commit()

    @classmethod
    async def cancel_purchase_request_services(
        cls, db: AsyncSession, purchase_request_id: int, operator_name: str | None = None
    ) -> None:
        purchase_request = await PurchaseRequestDao.get_purchase_request_by_id(db, purchase_request_id)
        if not purchase_request:
            raise ValueError('采购申请不存在')
        if purchase_request.status not in [0, 1]:
            raise ValueError('只有待审批或已审批状态的采购申请才能取消')
        update_dict = {
            'id': purchase_request_id,
            'status': 4
        }
        await PurchaseRequestDao.edit_purchase_request_dao(db, update_dict)
        detail_list = await PurchaseRequestDetailDao.get_purchase_request_detail_list_by_request_id(db, purchase_request_id)
        bom_ids = {int(detail.bom_id) for detail in detail_list if detail.bom_id is not None}
        await PurchaseRequestDetailService._sync_bom_purchase_state(db, bom_ids)
        trace_operator = operator_name or purchase_request.applicant_name or str(purchase_request.created_by or '系统')
        await MessageCenterService.create_business_trace(
            db,
            title=f'采购申请已取消-{purchase_request.request_no}',
            content=f'{trace_operator} 取消了采购申请 {purchase_request.request_no}。',
            module_name='采购申请',
            business_type='purchase_request',
            business_id=int(purchase_request_id),
            business_no=purchase_request.request_no,
            operator_name=trace_operator,
            operation_type='cancel',
            operation_type_label='取消申请',
            operation_status='cancelled',
            operation_status_label='已取消',
            message_type='business',
        )
        await db.commit()

    @classmethod
    async def sync_status_by_detail_services(cls, db: AsyncSession, purchase_request_ids: set[int] | list[int]) -> None:
        request_ids = {int(request_id) for request_id in purchase_request_ids if request_id is not None}
        for request_id in request_ids:
            purchase_request = await PurchaseRequestDao.get_purchase_request_by_id(db, request_id)
            if not purchase_request:
                continue

            current_status = int(purchase_request.status or 0)
            if current_status in (0, 4):
                continue

            detail_list = await PurchaseRequestDetailDao.get_purchase_request_detail_list_by_request_id(db, request_id)
            if not detail_list:
                next_status = 1
            else:
                detail_statuses = [int(detail.status or 0) for detail in detail_list]
                if detail_statuses and all(status >= 4 for status in detail_statuses):
                    next_status = 3
                elif any(status > 0 for status in detail_statuses):
                    next_status = 2
                else:
                    next_status = 1

            if current_status != next_status:
                await PurchaseRequestDao.edit_purchase_request_dao(
                    db,
                    {
                        'id': request_id,
                        'status': next_status
                    }
                )

    @classmethod
    async def mark_as_ordered_services(cls, db: AsyncSession, purchase_request_id: int) -> None:
        await cls.sync_status_by_detail_services(db, {purchase_request_id})
        await db.commit()
