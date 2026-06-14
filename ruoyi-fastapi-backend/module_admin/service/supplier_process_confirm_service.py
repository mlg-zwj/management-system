from datetime import datetime
from typing import Any

from sqlalchemy import case, func, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_admin.dao.outsource_order_dao import OutsourceOrderDao
from module_admin.dao.purchase_order_dao import PurchaseOrderDao
from module_admin.dao.supplier_process_confirm_dao import SupplierProcessConfirmDao
from module_admin.entity.do.material_inbound_detail_do import MaterialInboundDetail
from module_admin.entity.do.material_inbound_do import MaterialInbound
from module_admin.entity.do.purchase_direct_delivery_do import PurchaseDirectDelivery
from module_admin.entity.do.purchase_order_do import PurchaseOrder
from module_admin.entity.vo.supplier_process_confirm_vo import (
    SupplierProcessCancelExecuteModel,
    SupplierProcessConfirmCreateModel,
    SupplierProcessConfirmModel,
    SupplierProcessConfirmPageQueryModel,
    SupplierProcessConfirmSubmitModel,
)
from module_admin.service.message_center_service import MessageCenterService
from module_admin.service.notification_recipient_service import NotificationRecipientService


class SupplierProcessConfirmService:
    """Business service for supplier processing-state confirmations."""

    SOURCE_PURCHASE_ORDER = 'purchase_order'
    SOURCE_OUTSOURCING_ORDER = 'outsourcing_order'
    OP_CANCEL = 'cancel'
    OP_RETURN = 'return'
    OP_CHANGE_SUPPLIER = 'change_supplier'
    STATUS_PENDING = 'pending'
    STATUS_CONFIRMED = 'confirmed'
    RESULT_PROCESSED = 'processed'
    RESULT_NOT_PROCESSED = 'not_processed'
    RECEIVE_MODE_COMPANY_WAREHOUSE = 'company_warehouse'
    RECEIVE_MODE_DIRECT_TO_OUTSOURCE = 'direct_to_outsource'
    DIRECT_DELIVERY_SHIPPING = 'shipping'
    DIRECT_DELIVERY_CANCELLED = 'cancelled'
    SUPPLIER_CONFIRM_PENDING = 0
    PURCHASE_CANCELLED_STATUS = 4
    OUTSOURCE_CANCELLED_STATUS = 4

    VALID_SOURCE_TYPES = {SOURCE_PURCHASE_ORDER, SOURCE_OUTSOURCING_ORDER}
    VALID_OPERATION_TYPES = {OP_CANCEL, OP_RETURN, OP_CHANGE_SUPPLIER}
    VALID_RESULTS = {RESULT_PROCESSED, RESULT_NOT_PROCESSED}

    @staticmethod
    def _clean_text(value: Any) -> str:
        return str(value or '').strip()

    @classmethod
    def _normalize_source_type(cls, value: str | None) -> str:
        source_type = cls._clean_text(value)
        aliases = {
            'outsourcing_order': cls.SOURCE_OUTSOURCING_ORDER,
            'outsource_order': cls.SOURCE_OUTSOURCING_ORDER,
        }
        source_type = aliases.get(source_type, source_type)
        if source_type not in cls.VALID_SOURCE_TYPES:
            raise ValueError('来源类型不支持')
        return source_type

    @classmethod
    def _normalize_operation_type(cls, value: str | None) -> str:
        operation_type = cls._clean_text(value)
        if operation_type not in cls.VALID_OPERATION_TYPES:
            raise ValueError('操作类型不支持')
        return operation_type

    @classmethod
    def _normalize_processed_result(cls, value: str | None) -> str:
        processed_result = cls._clean_text(value)
        if processed_result not in cls.VALID_RESULTS:
            raise ValueError('加工确认结果不支持')
        return processed_result

    @classmethod
    async def generate_confirm_no(cls, db: AsyncSession) -> str:
        today = datetime.now().strftime('%Y%m%d')
        prefix = f'SPC{today}'
        count = await SupplierProcessConfirmDao.count_today(db, prefix)
        return f'{prefix}{count + 1:04d}'

    @classmethod
    async def _resolve_source_snapshot(
        cls,
        db: AsyncSession,
        source_type: str,
        source_id: int,
    ) -> dict[str, Any]:
        if source_type == cls.SOURCE_PURCHASE_ORDER:
            order = await PurchaseOrderDao.get_purchase_order_by_id(db, source_id)
            if not order:
                raise ValueError('采购订单不存在')
            if int(order.get('is_deleted') or 0) == 1:
                raise ValueError('采购订单已删除')
            if int(order.get('status') or 0) == cls.PURCHASE_CANCELLED_STATUS:
                raise ValueError('采购订单已撤单')
            supplier_id = order.get('partner_id')
            if supplier_id is None:
                raise ValueError('采购订单未维护供应商，不能发起确认')
            return {
                'source_no': order.get('order_no'),
                'supplier_id': int(supplier_id),
                'supplier_name': order.get('partner_name'),
                'status': order.get('status'),
            }

        outsource_order = await OutsourceOrderDao.get_outsource_order_by_id(db, source_id)
        if not outsource_order:
            raise ValueError('委外单不存在')
        if int(getattr(outsource_order, 'status', 0) or 0) == cls.OUTSOURCE_CANCELLED_STATUS:
            raise ValueError('委外单已撤单')
        supplier_id = getattr(outsource_order, 'supplier_id', None)
        if supplier_id is None:
            raise ValueError('委外单未维护供应商，不能发起确认')
        return {
            'source_no': getattr(outsource_order, 'order_no', None),
            'supplier_id': int(supplier_id),
            'supplier_name': getattr(outsource_order, 'supplier_name', None),
            'status': getattr(outsource_order, 'status', None),
        }

    @classmethod
    async def create_confirm_services(
        cls,
        db: AsyncSession,
        payload: SupplierProcessConfirmCreateModel,
        request_by: int | None,
        request_by_name: str | None,
    ) -> SupplierProcessConfirmModel:
        source_type = cls._normalize_source_type(payload.source_type)
        operation_type = cls._normalize_operation_type(payload.operation_type)
        source_id = int(payload.source_id)
        if source_id <= 0:
            raise ValueError('来源单据 ID 无效')
        if source_type == cls.SOURCE_PURCHASE_ORDER and operation_type == cls.OP_CHANGE_SUPPLIER:
            raise ValueError('采购单不支持换供应商确认')
        if source_type == cls.SOURCE_OUTSOURCING_ORDER and operation_type == cls.OP_RETURN:
            raise ValueError('委外单第一阶段不支持退单确认')

        source = await cls._resolve_source_snapshot(db, source_type, source_id)
        pending = await SupplierProcessConfirmDao.get_pending_by_source_operation(
            db, source_type, source_id, operation_type
        )
        if pending:
            raise ValueError('同一单据同一操作类型已存在待供应商确认任务')

        confirm = SupplierProcessConfirmModel(
            confirm_no=await cls.generate_confirm_no(db),
            source_type=source_type,
            source_id=source_id,
            source_no=source.get('source_no'),
            operation_type=operation_type,
            supplier_id=source.get('supplier_id'),
            supplier_name=source.get('supplier_name'),
            confirm_status=cls.STATUS_PENDING,
            request_reason=payload.request_reason,
            request_by=request_by,
            request_by_name=request_by_name,
            request_time=datetime.now(),
        )
        result = await SupplierProcessConfirmDao.add(db, confirm)
        await cls._create_process_confirm_request_notice(db, result)
        await db.commit()
        return SupplierProcessConfirmModel.model_validate(result)

    @classmethod
    async def get_confirm_list_services(
        cls,
        db: AsyncSession,
        query_object: SupplierProcessConfirmPageQueryModel,
        is_page: bool = False,
    ) -> PageModel | list[SupplierProcessConfirmModel]:
        result = await SupplierProcessConfirmDao.get_list(db, query_object, is_page)
        if is_page:
            return PageModel(
                rows=[SupplierProcessConfirmModel.model_validate(row) for row in result.rows],
                total=result.total,
                pageNum=query_object.page_num,
                pageSize=query_object.page_size,
                hasNext=result.has_next,
            )
        return [SupplierProcessConfirmModel.model_validate(row) for row in result]

    @classmethod
    async def confirm_services(
        cls,
        db: AsyncSession,
        payload: SupplierProcessConfirmSubmitModel,
        supplier_id: int,
        confirm_by: int | None,
        confirm_by_name: str | None,
    ) -> SupplierProcessConfirmModel:
        confirm = await SupplierProcessConfirmDao.get_by_id(db, payload.confirm_id)
        if not confirm:
            raise ValueError('供应商确认任务不存在')
        if int(getattr(confirm, 'supplier_id', 0) or 0) != int(supplier_id):
            raise ValueError('无权确认该任务')
        if getattr(confirm, 'confirm_status', None) != cls.STATUS_PENDING:
            raise ValueError('该任务已确认，不能重复提交')

        processed_result = cls._normalize_processed_result(payload.processed_result)
        await SupplierProcessConfirmDao.edit(
            db,
            {
                'id': int(confirm.id),
                'confirm_status': cls.STATUS_CONFIRMED,
                'processed_result': processed_result,
                'supplier_remark': payload.supplier_remark,
                'confirm_by': confirm_by,
                'confirm_by_name': confirm_by_name,
                'confirm_time': datetime.now(),
                'update_time': datetime.now(),
            },
        )
        await cls._create_process_confirm_feedback_notice(db, confirm, processed_result, confirm_by_name)
        await db.commit()
        updated = await SupplierProcessConfirmDao.get_by_id(db, payload.confirm_id)
        return SupplierProcessConfirmModel.model_validate(updated)

    @classmethod
    async def _create_process_confirm_request_notice(
        cls,
        db: AsyncSession,
        confirm: Any,
    ) -> None:
        supplier_id = getattr(confirm, 'supplier_id', None)
        if getattr(confirm, 'source_type', None) == cls.SOURCE_OUTSOURCING_ORDER:
            recipient_ids = await NotificationRecipientService.resolve_processor_partner_user_ids(db, supplier_id)
            if not recipient_ids:
                recipient_ids = await NotificationRecipientService.resolve_supplier_partner_user_ids(db, supplier_id)
        else:
            recipient_ids = await NotificationRecipientService.resolve_supplier_partner_user_ids(db, supplier_id)
        if not recipient_ids:
            return

        confirm_no = getattr(confirm, 'confirm_no', None) or '-'
        source_no = getattr(confirm, 'source_no', None) or '-'
        supplier_name = getattr(confirm, 'supplier_name', None) or '供应商'
        operation_label = cls._operation_type_label(getattr(confirm, 'operation_type', None))
        await MessageCenterService.create_targeted_business_notice(
            db,
            title=f'加工状态确认待处理 {confirm_no}',
            content=f'{supplier_name} 需确认来源单 {source_no} 的{operation_label}处理状态，请反馈是否已加工。',
            module_name='供应商加工确认',
            business_type='supplier_process_confirm',
            business_id=int(getattr(confirm, 'id')),
            business_no=confirm_no,
            operator_name=getattr(confirm, 'request_by_name', None) or '系统',
            operation_type='process_confirm_request',
            operation_type_label='发起加工确认',
            operation_status=cls.STATUS_PENDING,
            operation_status_label='待供应商确认',
            recipient_user_ids=recipient_ids,
            message_type='business',
            action_label='处理确认',
            route_path='/supplier/processConfirm/index',
            route_query={
                'confirmId': str(getattr(confirm, 'id', '') or ''),
                'confirmNo': confirm_no,
                'autoOpen': '1',
                'from': 'message',
            },
        )

    @classmethod
    async def _create_process_confirm_feedback_notice(
        cls,
        db: AsyncSession,
        confirm: Any,
        processed_result: str,
        confirm_by_name: str | None,
    ) -> None:
        recipient_ids = NotificationRecipientService.normalize_user_ids([getattr(confirm, 'request_by', None)])
        if not recipient_ids:
            return

        confirm_no = getattr(confirm, 'confirm_no', None) or '-'
        source_no = getattr(confirm, 'source_no', None) or '-'
        supplier_name = getattr(confirm, 'supplier_name', None) or '供应商'
        result_label = cls._processed_result_label(processed_result)
        await MessageCenterService.create_targeted_business_notice(
            db,
            title=f'加工状态确认已反馈 {confirm_no}',
            content=f'{supplier_name} 已反馈来源单 {source_no} 的加工状态：{result_label}。',
            module_name='供应商加工确认',
            business_type='supplier_process_confirm',
            business_id=int(getattr(confirm, 'id')),
            business_no=confirm_no,
            operator_name=confirm_by_name or supplier_name,
            operation_type='process_confirm_feedback',
            operation_type_label='供应商反馈',
            operation_status=processed_result,
            operation_status_label=result_label,
            recipient_user_ids=recipient_ids,
            message_type='business',
            action_label='查看反馈',
        )

    @classmethod
    def _operation_type_label(cls, operation_type: str | None) -> str:
        return {
            cls.OP_CANCEL: '撤单',
            cls.OP_RETURN: '退单',
            cls.OP_CHANGE_SUPPLIER: '换供应商',
        }.get(cls._clean_text(operation_type), '加工确认')

    @classmethod
    def _processed_result_label(cls, processed_result: str | None) -> str:
        return {
            cls.RESULT_PROCESSED: '已加工',
            cls.RESULT_NOT_PROCESSED: '未加工',
        }.get(cls._clean_text(processed_result), '已反馈')

    @classmethod
    async def _assert_confirm_allows_operation(
        cls,
        db: AsyncSession,
        payload: SupplierProcessCancelExecuteModel,
    ):
        source_type = cls._normalize_source_type(payload.source_type)
        source_id = int(payload.source_id)
        confirm = await SupplierProcessConfirmDao.get_by_id(db, payload.confirm_id)
        if not confirm:
            raise ValueError('供应商确认任务不存在')
        if getattr(confirm, 'source_type', None) != source_type or int(getattr(confirm, 'source_id', 0) or 0) != source_id:
            raise ValueError('供应商确认任务与来源单据不匹配')
        if getattr(confirm, 'confirm_status', None) != cls.STATUS_CONFIRMED:
            raise ValueError('供应商尚未确认，不允许继续操作')
        if getattr(confirm, 'processed_result', None) == cls.RESULT_PROCESSED:
            raise ValueError('供应商已加工，不允许撤单/退单')
        if getattr(confirm, 'processed_result', None) != cls.RESULT_NOT_PROCESSED:
            raise ValueError('供应商确认结果无效')
        return source_type, source_id, confirm

    @classmethod
    async def _execute_pending_supplier_purchase_cancel(
        cls,
        db: AsyncSession,
        source_id: int,
        updated_by: int | None,
    ) -> dict[str, Any] | None:
        order = await PurchaseOrderDao.get_purchase_order_by_id(db, source_id)
        if not order:
            raise ValueError('采购订单不存在')
        if int(order.get('is_deleted') or 0) == 1:
            raise ValueError('采购订单已删除')
        if int(order.get('status') or 0) == cls.PURCHASE_CANCELLED_STATUS:
            raise ValueError('采购订单已撤单')
        if int(order.get('supplier_confirm_status') or 0) != cls.SUPPLIER_CONFIRM_PENDING:
            return None

        await PurchaseOrderDao.edit_purchase_order_dao(
            db,
            {
                'id': source_id,
                'status': cls.PURCHASE_CANCELLED_STATUS,
                'updated_by': updated_by,
                'updated_at': datetime.now(),
                'remark': cls._build_pending_supplier_cancel_remark(order),
            },
        )
        await db.commit()
        return {
            'sourceType': cls.SOURCE_PURCHASE_ORDER,
            'sourceId': source_id,
            'status': cls.PURCHASE_CANCELLED_STATUS,
            'directCancel': True,
        }

    @classmethod
    async def _has_outsource_inbound(cls, db: AsyncSession, outsource_order_id: int) -> bool:
        count = await db.scalar(
            select(func.count())
            .select_from(MaterialInboundDetail)
            .join(MaterialInbound, MaterialInbound.id == MaterialInboundDetail.inbound_id)
            .where(
                MaterialInboundDetail.outsource_order_id == int(outsource_order_id),
                MaterialInbound.status == 1,
                MaterialInbound.is_deleted == 0,
            )
        )
        return int(count or 0) > 0

    @classmethod
    def _outsource_direct_delivery_match_conditions(cls, outsource_order) -> list:
        conditions = []
        if getattr(outsource_order, 'project_id', None) is not None:
            conditions.append(PurchaseDirectDelivery.purchase_order_id.in_(
                select(PurchaseOrder.id).where(PurchaseOrder.project_id == int(outsource_order.project_id))
            ))
        if cls._clean_text(getattr(outsource_order, 'project_no', None)):
            conditions.append(PurchaseDirectDelivery.purchase_order_id.in_(
                select(PurchaseOrder.id).where(PurchaseOrder.project_no == cls._clean_text(outsource_order.project_no))
            ))
        if getattr(outsource_order, 'mold_id', None) is not None:
            conditions.append(PurchaseDirectDelivery.mold_id == int(outsource_order.mold_id))
        if cls._clean_text(getattr(outsource_order, 'mold_no', None)):
            conditions.append(PurchaseDirectDelivery.mold_no == cls._clean_text(outsource_order.mold_no))
        if getattr(outsource_order, 'part_id', None) is not None:
            conditions.append(PurchaseDirectDelivery.part_id == int(outsource_order.part_id))
        if cls._clean_text(getattr(outsource_order, 'part_name', None)):
            conditions.append(PurchaseDirectDelivery.part_name == cls._clean_text(outsource_order.part_name))
        return conditions

    @classmethod
    async def _find_related_direct_delivery_purchase_order_ids(
        cls,
        db: AsyncSession,
        outsource_order,
    ) -> tuple[list[int], list[int]]:
        supplier_id = getattr(outsource_order, 'supplier_id', None)
        if supplier_id is None:
            return [], []

        match_conditions = cls._outsource_direct_delivery_match_conditions(outsource_order)
        source_no = cls._clean_text(getattr(outsource_order, 'source_no', None))
        if source_no:
            match_conditions.append(PurchaseDirectDelivery.purchase_order_no == source_no)
        if not match_conditions:
            return [], []

        result = await db.execute(
            select(PurchaseDirectDelivery.id, PurchaseDirectDelivery.purchase_order_id)
            .join(PurchaseOrder, PurchaseOrder.id == PurchaseDirectDelivery.purchase_order_id)
            .where(
                PurchaseDirectDelivery.outsource_processor_id == int(supplier_id),
                PurchaseDirectDelivery.status == cls.DIRECT_DELIVERY_SHIPPING,
                PurchaseDirectDelivery.supplier_delivery_time.is_(None),
                func.coalesce(PurchaseDirectDelivery.is_deleted, 0) != 1,
                PurchaseOrder.receive_mode == cls.RECEIVE_MODE_DIRECT_TO_OUTSOURCE,
                PurchaseOrder.receive_party_id == int(supplier_id),
                func.coalesce(PurchaseOrder.is_deleted, 0) != 1,
                or_(*match_conditions),
            )
        )
        rows = result.all()
        direct_delivery_ids = sorted({int(row.id) for row in rows if row.id is not None})
        order_ids = sorted({int(row.purchase_order_id) for row in rows if row.purchase_order_id is not None})
        return order_ids, direct_delivery_ids

    @classmethod
    async def _change_related_direct_purchase_to_company_warehouse(
        cls,
        db: AsyncSession,
        outsource_order,
        confirm,
        updated_by: int | None,
    ) -> list[int]:
        order_ids, direct_delivery_ids = await cls._find_related_direct_delivery_purchase_order_ids(db, outsource_order)
        if not order_ids:
            return []

        now = datetime.now()
        reason = cls._build_direct_delivery_change_remark(confirm, outsource_order)
        await db.execute(
            update(PurchaseOrder)
            .where(PurchaseOrder.id.in_(order_ids))
            .values(
                receive_mode=cls.RECEIVE_MODE_COMPANY_WAREHOUSE,
                receive_party_type='company',
                receive_party_id=None,
                receive_party_name=None,
                updated_by=updated_by,
                updated_at=now,
                remark=case(
                    (
                        func.coalesce(func.nullif(func.trim(PurchaseOrder.remark), ''), '') != '',
                        func.concat(PurchaseOrder.remark, '；', reason),
                    ),
                    else_=reason,
                ),
            )
        )
        if direct_delivery_ids:
            await db.execute(
                update(PurchaseDirectDelivery)
                .where(PurchaseDirectDelivery.id.in_(direct_delivery_ids))
                .values(
                    status=cls.DIRECT_DELIVERY_CANCELLED,
                    updated_by=updated_by,
                    updated_at=now,
                    remark=case(
                        (
                            func.coalesce(func.nullif(func.trim(PurchaseDirectDelivery.remark), ''), '') != '',
                            func.concat(PurchaseDirectDelivery.remark, '；', reason),
                        ),
                        else_=reason,
                    ),
                )
            )
        return order_ids

    @classmethod
    async def execute_cancel_services(
        cls,
        db: AsyncSession,
        payload: SupplierProcessCancelExecuteModel,
        updated_by: int | None,
    ) -> dict[str, Any]:
        source_type = cls._normalize_source_type(payload.source_type)
        source_id = int(payload.source_id)
        if source_type == cls.SOURCE_PURCHASE_ORDER and not payload.confirm_id:
            direct_result = await cls._execute_pending_supplier_purchase_cancel(db, source_id, updated_by)
            if direct_result:
                return direct_result
            raise ValueError('供应商已接单或已处理，必须先发起供应商加工确认')

        source_type, source_id, confirm = await cls._assert_confirm_allows_operation(db, payload)
        operation_type = getattr(confirm, 'operation_type', None)
        if operation_type not in {cls.OP_CANCEL, cls.OP_CHANGE_SUPPLIER}:
            raise ValueError('当前确认任务不是撤单/换供应商任务')

        if source_type == cls.SOURCE_PURCHASE_ORDER:
            await PurchaseOrderDao.edit_purchase_order_dao(
                db,
                {
                    'id': source_id,
                    'status': cls.PURCHASE_CANCELLED_STATUS,
                    'updated_by': updated_by,
                    'updated_at': datetime.now(),
                    'remark': cls._build_cancel_remark(confirm),
                },
            )
            await db.commit()
            return {'sourceType': source_type, 'sourceId': source_id, 'status': cls.PURCHASE_CANCELLED_STATUS}

        if await cls._has_outsource_inbound(db, source_id):
            raise ValueError('委外单已入库，不能直接撤单，请走退单/退货流程')
        outsource_order = await OutsourceOrderDao.get_outsource_order_by_id(db, source_id)
        changed_purchase_order_ids = await cls._change_related_direct_purchase_to_company_warehouse(
            db,
            outsource_order,
            confirm,
            updated_by,
        )
        await OutsourceOrderDao.update_status_dao(db, source_id, cls.OUTSOURCE_CANCELLED_STATUS, int(updated_by or 0))
        await db.commit()
        return {
            'sourceType': source_type,
            'sourceId': source_id,
            'status': cls.OUTSOURCE_CANCELLED_STATUS,
            'changedDirectPurchaseOrderIds': changed_purchase_order_ids,
        }

    @classmethod
    def _build_cancel_remark(cls, confirm) -> str:
        parts = ['供应商确认未加工后撤单']
        if getattr(confirm, 'request_reason', None):
            parts.append(f'原因：{confirm.request_reason}')
        return '；'.join(parts)

    @classmethod
    def _build_pending_supplier_cancel_remark(cls, order) -> str:
        old_remark = cls._clean_text(order.get('remark') if isinstance(order, dict) else getattr(order, 'remark', None))
        new_remark = '供应商待接单，内部直接撤单'
        return f'{old_remark}；{new_remark}' if old_remark else new_remark

    @classmethod
    def _build_direct_delivery_change_remark(cls, confirm, outsource_order) -> str:
        source_no = cls._clean_text(getattr(outsource_order, 'order_no', None))
        reason = cls._clean_text(getattr(confirm, 'request_reason', None))
        parts = [f'委外撤单，采购直送改送本公司仓库']
        if source_no:
            parts.append(f'委外单：{source_no}')
        if reason:
            parts.append(f'原因：{reason}')
        return '；'.join(parts)
