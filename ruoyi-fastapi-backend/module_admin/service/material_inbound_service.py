from datetime import datetime

from sqlalchemy import delete, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_admin.dao.material_dao import MaterialDao
from module_admin.dao.material_inbound_dao import MaterialInboundDao
from module_admin.dao.material_inbound_detail_dao import MaterialInboundDetailDao
from module_admin.dao.partner_dao import PartnerDao
from module_admin.dao.purchase_order_dao import PurchaseOrderDao
from module_admin.dao.purchase_order_detail_dao import PurchaseOrderDetailDao
from module_admin.entity.do.material_batch_do import MaterialBatch
from module_admin.entity.do.material_inbound_do import MaterialInbound
from module_admin.entity.do.material_inbound_detail_do import MaterialInboundDetail
from module_admin.entity.vo.material_batch_vo import MaterialBatchModel
from module_admin.entity.vo.material_inbound_vo import (
    MaterialInboundModel,
    MaterialInboundPageQueryModel,
    DeleteMaterialInboundModel,
)
from module_admin.entity.vo.material_inbound_detail_vo import MaterialInboundDetailModel
from module_admin.service.message_center_service import MessageCenterService


class MaterialInboundService:
    """
    物料入库单服务层
    """

    @staticmethod
    async def _fill_partner_snapshot(db: AsyncSession, material_inbound: MaterialInboundModel) -> None:
        if not material_inbound.partner_id:
            return
        partner = await PartnerDao.get_partner_by_id(db, material_inbound.partner_id)
        if not partner:
            return
        material_inbound.partner_name = partner.partner_name

    @staticmethod
    async def _fill_purchase_order_snapshot(db: AsyncSession, material_inbound: MaterialInboundModel) -> None:
        if not material_inbound.order_id:
            return
        purchase_order = await PurchaseOrderDao.get_purchase_order_by_id(db, material_inbound.order_id)
        if not purchase_order:
            return
        material_inbound.order_no = purchase_order.get('order_no')
        if not material_inbound.partner_id:
            material_inbound.partner_id = purchase_order.get('partner_id')
        if not material_inbound.partner_name:
            material_inbound.partner_name = purchase_order.get('partner_name')

    @staticmethod
    async def _calculate_total(db: AsyncSession, material_inbound: MaterialInboundModel) -> None:
        if not material_inbound.detail_list:
            material_inbound.total_quantity = 0
            material_inbound.total_amount = 0
            return
        total_quantity = 0.0
        total_amount = 0.0
        for detail in material_inbound.detail_list:
            if detail.inbound_quantity:
                total_quantity += detail.inbound_quantity
            if detail.total_price:
                total_amount += detail.total_price
        material_inbound.total_quantity = total_quantity
        material_inbound.total_amount = total_amount

    @staticmethod
    async def _fill_detail_snapshot(
        db: AsyncSession, detail: MaterialInboundDetailModel, order_detail_cache: dict[int, object]
    ) -> object | None:
        if not detail.order_detail_id:
            return None
        purchase_order_detail = order_detail_cache.get(detail.order_detail_id)
        if purchase_order_detail is None:
            purchase_order_detail = await PurchaseOrderDetailDao.get_purchase_order_detail_by_id(db, detail.order_detail_id)
            if purchase_order_detail:
                order_detail_cache[detail.order_detail_id] = purchase_order_detail
        if not purchase_order_detail:
            return None
        detail.order_quantity = purchase_order_detail.quantity
        detail.bom_id = purchase_order_detail.bom_id
        detail.material_id = purchase_order_detail.material_id
        detail.material_no = purchase_order_detail.material_no
        detail.material_name = purchase_order_detail.material_name
        detail.specification = purchase_order_detail.specification
        detail.unit = purchase_order_detail.unit
        detail.mold_id = purchase_order_detail.mold_id
        detail.mold_no = purchase_order_detail.mold_no
        detail.part_id = purchase_order_detail.part_id
        detail.part_name = purchase_order_detail.part_name
        if detail.unit_price is None:
            detail.unit_price = purchase_order_detail.unit_price
        if detail.total_price is None:
            detail.total_price = float((detail.inbound_quantity or 0) * (detail.unit_price or 0))
        return purchase_order_detail

    @classmethod
    async def _validate_detail_quantities(cls, db: AsyncSession, material_inbound: MaterialInboundModel) -> None:
        if not material_inbound.detail_list:
            return
        order_detail_cache: dict[int, object] = {}
        for detail in material_inbound.detail_list:
            purchase_order_detail = await cls._fill_detail_snapshot(db, detail, order_detail_cache)
            requested_quantity = float(detail.inbound_quantity or 0)
            if requested_quantity < 0:
                raise ValueError('入库数量不能小于0')
            if not purchase_order_detail:
                continue
            total_quantity_result = await db.execute(
                select(func.coalesce(func.sum(MaterialInboundDetail.inbound_quantity), 0)).where(
                    MaterialInboundDetail.order_detail_id == detail.order_detail_id,
                    MaterialInboundDetail.inbound_id != material_inbound.id if material_inbound.id is not None else True,
                )
            )
            other_inbound_quantity = float(total_quantity_result.scalar() or 0)
            order_quantity = float(purchase_order_detail.quantity or 0)
            available_quantity = max(order_quantity - other_inbound_quantity, 0)
            if requested_quantity > available_quantity:
                material_name = purchase_order_detail.material_name or purchase_order_detail.material_no or detail.order_detail_id
                raise ValueError(f'物料[{material_name}]入库数量不能超过剩余可入库数量{available_quantity:g}')

    @classmethod
    async def _sync_purchase_order_tracking(cls, db: AsyncSession, order_detail_ids: set[int]) -> None:
        if not order_detail_ids:
            return
        order_ids: set[int] = set()
        request_detail_ids: set[int] = set()
        bom_ids: set[int] = set()
        for order_detail_id in order_detail_ids:
            purchase_order_detail = await PurchaseOrderDetailDao.get_purchase_order_detail_by_id(db, order_detail_id)
            if not purchase_order_detail:
                continue
            if purchase_order_detail.request_detail_id is not None:
                request_detail_ids.add(int(purchase_order_detail.request_detail_id))
            if purchase_order_detail.bom_id is not None:
                bom_ids.add(int(purchase_order_detail.bom_id))
            inbound_quantity_result = await db.execute(
                select(func.coalesce(func.sum(MaterialInboundDetail.inbound_quantity), 0)).where(
                    MaterialInboundDetail.order_detail_id == order_detail_id
                )
            )
            inbound_quantity = float(inbound_quantity_result.scalar() or 0)
            ordered_quantity = float(purchase_order_detail.quantity or 0)
            if inbound_quantity <= 0:
                detail_status = 0
            elif inbound_quantity < ordered_quantity:
                detail_status = 1
            else:
                detail_status = 2
            await PurchaseOrderDetailDao.edit_purchase_order_detail_dao(
                db,
                {
                    'id': order_detail_id,
                    'inbound_quantity': inbound_quantity,
                    'status': detail_status,
                },
            )
            if purchase_order_detail.order_id is not None:
                order_ids.add(int(purchase_order_detail.order_id))

        for order_id in order_ids:
            purchase_order = await PurchaseOrderDao.get_purchase_order_by_id(db, order_id)
            if not purchase_order or purchase_order.get('status') == 4:
                continue
            detail_list = await PurchaseOrderDetailDao.get_purchase_order_detail_list_by_order_id(db, order_id)
            if not detail_list:
                continue
            detail_statuses = [int(detail.status or 0) for detail in detail_list]
            current_status = int(purchase_order.get('status') or 0)
            if all(status == 0 for status in detail_statuses):
                order_status = 1 if current_status in (1, 2, 3) else current_status
            elif all(status == 2 for status in detail_statuses):
                order_status = 3
            else:
                order_status = 2
            await PurchaseOrderDao.edit_purchase_order_dao(db, {'id': order_id, 'status': order_status})

        if request_detail_ids:
            from module_admin.service.purchase_request_detail_service import PurchaseRequestDetailService

            await PurchaseRequestDetailService.sync_tracking_for_request_details(db, request_detail_ids)
        if bom_ids:
            from module_admin.service.purchase_order_service import PurchaseOrderService

            await PurchaseOrderService._sync_bom_purchase_state(db, bom_ids)

    @staticmethod
    def _generate_detail_batch_no(inbound_no: str, detail_index: int) -> str:
        return f'{inbound_no}-{detail_index + 1:03d}'

    @classmethod
    async def _refresh_material_stock(cls, db: AsyncSession, material_ids: set[int]) -> None:
        for material_id in material_ids:
            total_quantity_result = await db.execute(
                select(func.coalesce(func.sum(MaterialBatch.remaining_quantity), 0)).where(
                    MaterialBatch.material_id == material_id,
                    MaterialBatch.status != 'depleted',
                )
            )
            stock_quantity = float(total_quantity_result.scalar() or 0)
            await MaterialDao.edit(
                db,
                {
                    'id': material_id,
                    'stock_quantity': stock_quantity,
                    'updated_at': datetime.now(),
                },
            )

    @classmethod
    async def _sync_material_batch_and_stock(
        cls,
        db: AsyncSession,
        material_inbound: MaterialInboundModel,
        original_detail_list: list[MaterialInboundDetail] | None = None,
    ) -> set[int]:
        affected_material_ids: set[int] = set()
        for detail in original_detail_list or []:
            if detail.material_id is not None:
                affected_material_ids.add(int(detail.material_id))

        await cls._delete_material_batches_for_inbound(
            db,
            material_inbound.id,
            material_inbound.inbound_no,
            [detail.batch_no for detail in original_detail_list or [] if detail.batch_no],
        )

        if material_inbound.detail_list:
            for index, detail in enumerate(material_inbound.detail_list):
                if detail.inbound_quantity is None or float(detail.inbound_quantity or 0) <= 0:
                    continue
                if detail.material_id is None:
                    continue
                detail.batch_no = detail.batch_no or cls._generate_detail_batch_no(material_inbound.inbound_no, index)
                batch_model = MaterialBatchModel(
                    batch_no=detail.batch_no,
                    material_id=detail.material_id,
                    material_no=detail.material_no,
                    material_name=detail.material_name,
                    specification=detail.specification,
                    unit=detail.unit,
                    quantity=detail.inbound_quantity,
                    remaining_quantity=detail.inbound_quantity,
                    unit_price=detail.unit_price,
                    partner_id=material_inbound.partner_id,
                    partner_name=material_inbound.partner_name,
                    inbound_id=material_inbound.id,
                    inbound_no=material_inbound.inbound_no,
                    production_date=detail.production_date,
                    expiry_date=detail.expiry_date,
                    warehouse=material_inbound.warehouse,
                    status='available',
                    remark=detail.remark or material_inbound.remark,
                )
                db_material_batch = MaterialBatch(
                    **batch_model.model_dump(exclude={'id', 'created_at', 'updated_at'}, exclude_none=True)
                )
                db.add(db_material_batch)
                affected_material_ids.add(int(detail.material_id))

        await db.flush()
        await cls._refresh_material_stock(db, affected_material_ids)
        return affected_material_ids

    @classmethod
    async def _delete_material_batches_for_inbound(
        cls,
        db: AsyncSession,
        inbound_id: int | None = None,
        inbound_no: str | None = None,
        batch_nos: list[str] | None = None,
    ) -> None:
        delete_conditions = []
        if inbound_id is not None:
            delete_conditions.append(MaterialBatch.inbound_id == inbound_id)
        if inbound_no:
            delete_conditions.append(MaterialBatch.inbound_no == inbound_no)
        valid_batch_nos = [batch_no for batch_no in (batch_nos or []) if batch_no]
        if valid_batch_nos:
            delete_conditions.append(MaterialBatch.batch_no.in_(valid_batch_nos))
        if not delete_conditions:
            return
        await db.execute(delete(MaterialBatch).where(or_(*delete_conditions)))

    @classmethod
    async def _clear_related_allocations(
        cls,
        db: AsyncSession,
        inbound_detail_ids: list[int],
        user_id: int | None = None,
    ) -> None:
        if not inbound_detail_ids:
            return
        from module_admin.dao.inbound_allocation_dao import InboundAllocationDao
        from module_admin.service.inbound_allocation_service import InboundAllocationService

        allocations = await InboundAllocationDao.get_allocations_by_inbound_detail_ids(db, inbound_detail_ids)
        if not allocations:
            return
        await InboundAllocationService._rollback_bom_allocations(db, allocations, user_id)
        await InboundAllocationDao.delete_allocation_dao(db, [allocation.id for allocation in allocations if allocation.id is not None])

    @classmethod
    async def get_material_inbound_list_services(
        cls, db: AsyncSession, query_object: MaterialInboundPageQueryModel, is_page: bool = False
    ) -> PageModel | list[MaterialInboundModel]:
        material_inbound_list_result = await MaterialInboundDao.get_material_inbound_list(db, query_object, is_page)
        return material_inbound_list_result

    @classmethod
    async def get_material_inbound_with_detail_services(cls, db: AsyncSession, material_inbound_id: int) -> MaterialInbound | None:
        material_inbound = await MaterialInboundDao.get_material_inbound_by_id(db, material_inbound_id)
        if material_inbound:
            detail_list = await MaterialInboundDetailDao.get_material_inbound_detail_list_by_inbound_id(db, material_inbound_id)
            material_inbound.detail_list = detail_list
        return material_inbound

    @classmethod
    async def add_material_inbound_services(
        cls, db: AsyncSession, material_inbound: MaterialInboundModel, operator_name: str | None = None
    ) -> MaterialInbound:
        from module_admin.service.bom_service import BomService

        if not material_inbound.inbound_no:
            material_inbound.inbound_no = await cls.generate_inbound_no(db)
        await cls._fill_purchase_order_snapshot(db, material_inbound)
        await cls._fill_partner_snapshot(db, material_inbound)
        if material_inbound.inbound_type is None:
            material_inbound.inbound_type = 1
        if material_inbound.status is None:
            material_inbound.status = 0
        if material_inbound.inspect_result is None:
            material_inbound.inspect_result = 0
        if material_inbound.inbound_date is None:
            material_inbound.inbound_date = datetime.now()

        await cls._validate_detail_quantities(db, material_inbound)
        await cls._calculate_total(db, material_inbound)

        db_material_inbound = await MaterialInboundDao.add_material_inbound_dao(db, material_inbound)
        material_inbound.id = db_material_inbound.id
        synced_order_detail_ids: set[int] = set()
        if material_inbound.detail_list:
            for index, detail in enumerate(material_inbound.detail_list):
                detail.inbound_id = db_material_inbound.id
                detail.inbound_no = db_material_inbound.inbound_no
                detail.batch_no = detail.batch_no or cls._generate_detail_batch_no(db_material_inbound.inbound_no, index)
                await MaterialInboundDetailDao.add_material_inbound_detail_dao(db, detail)
                if detail.order_detail_id is not None:
                    synced_order_detail_ids.add(int(detail.order_detail_id))

        affected_material_ids = await cls._sync_material_batch_and_stock(db, material_inbound)
        await BomService.sync_bom_and_mold_material_complete_by_material_ids(
            db,
            affected_material_ids,
            updated_by=material_inbound.created_by,
        )
        await cls._sync_purchase_order_tracking(db, synced_order_detail_ids)
        trace_operator_name = operator_name or str(material_inbound.created_by or '系统')
        created_inbound_id = int(db_material_inbound.id)
        await MessageCenterService.create_business_trace(
            db,
            title=f'入库申请发起-{db_material_inbound.inbound_no}',
            content=f'{trace_operator_name} 发起了入库申请 {db_material_inbound.inbound_no}，当前状态为待审批。',
            module_name='入库申请',
            business_type='material_inbound',
            business_id=created_inbound_id,
            business_no=db_material_inbound.inbound_no,
            operator_name=trace_operator_name,
            operation_type='submit',
            operation_type_label='发起申请',
            operation_status='pending',
            operation_status_label='待审批',
            message_type='approval',
            action_code='approve_material_inbound',
        )
        await db.commit()
        return db_material_inbound

    @classmethod
    async def generate_inbound_no(cls, db: AsyncSession) -> str:
        today = datetime.now().strftime('%Y%m%d')
        prefix = f'IN{today}'
        result = await db.execute(
            select(MaterialInbound.inbound_no)
            .where(MaterialInbound.inbound_no.like(f'{prefix}%'))
            .order_by(MaterialInbound.inbound_no.desc())
            .limit(1)
        )
        last_no = result.scalar()
        if last_no:
            suffix = last_no.replace(prefix, '', 1)
            seq = int(suffix) + 1 if suffix.isdigit() else 1
        else:
            seq = 1
        return f'{prefix}{seq:04d}'

    @classmethod
    async def edit_material_inbound_services(cls, db: AsyncSession, material_inbound: MaterialInboundModel) -> None:
        from module_admin.service.bom_service import BomService

        await cls._fill_purchase_order_snapshot(db, material_inbound)
        await cls._fill_partner_snapshot(db, material_inbound)
        original_detail_list = await MaterialInboundDetailDao.get_material_inbound_detail_list_by_inbound_id(db, material_inbound.id)
        await cls._validate_detail_quantities(db, material_inbound)
        await cls._calculate_total(db, material_inbound)

        material_inbound_dict = material_inbound.model_dump(exclude_unset=True, exclude={'created_at', 'updated_at', 'detail_list'})
        await MaterialInboundDao.edit_material_inbound_dao(db, material_inbound_dict)

        synced_order_detail_ids = {
            int(detail.order_detail_id) for detail in original_detail_list if detail.order_detail_id is not None
        }
        if material_inbound.detail_list is not None:
            await cls._clear_related_allocations(
                db,
                [int(detail.id) for detail in original_detail_list if detail.id is not None],
                material_inbound.updated_by,
            )
            await MaterialInboundDetailDao.delete_material_inbound_detail_by_inbound_id(db, material_inbound.id)
            for index, detail in enumerate(material_inbound.detail_list):
                detail.inbound_id = material_inbound.id
                detail.inbound_no = material_inbound.inbound_no
                detail.batch_no = detail.batch_no or cls._generate_detail_batch_no(material_inbound.inbound_no, index)
                await MaterialInboundDetailDao.add_material_inbound_detail_dao(db, detail)
                if detail.order_detail_id is not None:
                    synced_order_detail_ids.add(int(detail.order_detail_id))

        affected_material_ids = await cls._sync_material_batch_and_stock(db, material_inbound, original_detail_list)
        await BomService.sync_bom_and_mold_material_complete_by_material_ids(
            db,
            affected_material_ids,
            updated_by=material_inbound.updated_by,
        )
        await cls._sync_purchase_order_tracking(db, synced_order_detail_ids)
        await db.commit()

    @classmethod
    async def delete_material_inbound_services(cls, db: AsyncSession, delete_material_inbound: DeleteMaterialInboundModel) -> None:
        from module_admin.service.bom_service import BomService

        material_inbound_id_list = delete_material_inbound.ids.split(',') if delete_material_inbound.ids else []
        if material_inbound_id_list:
            synced_order_detail_ids: set[int] = set()
            original_detail_list: list[MaterialInboundDetail] = []
            for inbound_id in material_inbound_id_list:
                material_inbound = await MaterialInboundDao.get_material_inbound_by_id(db, int(inbound_id))
                detail_list = await MaterialInboundDetailDao.get_material_inbound_detail_list_by_inbound_id(db, int(inbound_id))
                original_detail_list.extend(detail_list)
                await cls._clear_related_allocations(
                    db,
                    [int(detail.id) for detail in detail_list if detail.id is not None],
                )
                for detail in detail_list:
                    if detail.order_detail_id is not None:
                        synced_order_detail_ids.add(int(detail.order_detail_id))
                await MaterialInboundDetailDao.delete_material_inbound_detail_by_inbound_id(db, int(inbound_id))
                await cls._delete_material_batches_for_inbound(
                    db,
                    int(inbound_id),
                    material_inbound.inbound_no if material_inbound else None,
                    [detail.batch_no for detail in detail_list if detail.batch_no],
                )
            await MaterialInboundDao.delete_material_inbound_dao(db, [int(material_inbound_id) for material_inbound_id in material_inbound_id_list])
            await cls._refresh_material_stock(
                db,
                {int(detail.material_id) for detail in original_detail_list if detail.material_id is not None},
            )
            await BomService.sync_bom_and_mold_material_complete_by_material_ids(
                db,
                {int(detail.material_id) for detail in original_detail_list if detail.material_id is not None},
            )
            await cls._sync_purchase_order_tracking(db, synced_order_detail_ids)
            await db.commit()

    @classmethod
    async def get_material_inbound_detail_services(cls, db: AsyncSession, material_inbound_id: int) -> MaterialInbound | None:
        material_inbound = await MaterialInboundDao.get_material_inbound_by_id(db, material_inbound_id)
        return material_inbound

    @classmethod
    async def confirm_material_inbound_services(
        cls, db: AsyncSession, material_inbound_id: int, user_id: int | None = None, user_name: str | None = None
    ) -> None:
        material_inbound = await MaterialInboundDao.get_material_inbound_by_id(db, material_inbound_id)
        if not material_inbound:
            raise ValueError('物料入库单不存在')
        if int(material_inbound.status or 0) != 0:
            raise ValueError('只有待入库状态的入库单才能确认')
        if int(material_inbound.inspect_result or 0) != 1:
            raise ValueError('只有检验结果为合格的入库单才能确认')

        update_dict = {
            'id': material_inbound_id,
            'status': 1,
            'updated_at': datetime.now(),
        }
        if material_inbound.inspect_time is None:
            update_dict['inspect_time'] = datetime.now()
        if user_id is not None:
            update_dict['updated_by'] = user_id
            if material_inbound.inspector_id is None:
                update_dict['inspector_id'] = user_id
        if user_name and not material_inbound.inspector_name:
            update_dict['inspector_name'] = user_name

        await MaterialInboundDao.edit_material_inbound_dao(db, update_dict)
        operator_name = user_name or str(user_id or '系统')
        await MessageCenterService.create_business_trace(
            db,
            title=f'入库申请审批通过-{material_inbound.inbound_no}',
            content=f'{operator_name} 审批通过了入库申请 {material_inbound.inbound_no}，已确认入库。',
            module_name='入库申请',
            business_type='material_inbound',
            business_id=int(material_inbound_id),
            business_no=material_inbound.inbound_no,
            operator_name=operator_name,
            operation_type='approve',
            operation_type_label='审批通过',
            operation_status='approved',
            operation_status_label='已入库',
            message_type='approval',
        )
        await db.commit()
