from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_admin.dao.purchase_request_dao import PurchaseRequestDao
from module_admin.dao.purchase_request_detail_dao import PurchaseRequestDetailDao
from module_admin.entity.do.material_inbound_do import MaterialInbound
from module_admin.entity.do.material_inbound_detail_do import MaterialInboundDetail
from module_admin.entity.do.purchase_direct_delivery_do import PurchaseDirectDelivery
from module_admin.entity.do.purchase_order_detail_do import PurchaseOrderDetail
from module_admin.entity.do.purchase_request_detail_do import PurchaseRequestDetail
from module_admin.entity.vo.purchase_request_detail_vo import (
    PurchaseRequestDetailModel,
    PurchaseRequestDetailPageQueryModel,
    DeletePurchaseRequestDetailModel,
)
from module_admin.service.material_supplier_service import MaterialSupplierService


class PurchaseRequestDetailService:
    """
    采购申请明细服务层
    """

    @classmethod
    async def get_purchase_request_detail_list_services(
        cls, db: AsyncSession, query_object: PurchaseRequestDetailPageQueryModel, is_page: bool = False
    ) -> PageModel | list[PurchaseRequestDetailModel]:
        purchase_request_detail_list_result = await PurchaseRequestDetailDao.get_purchase_request_detail_list(db, query_object, is_page)
        return purchase_request_detail_list_result

    @classmethod
    async def _fill_request_snapshot(cls, db: AsyncSession, purchase_request_detail: PurchaseRequestDetailModel) -> None:
        if not purchase_request_detail.request_id:
            return
        purchase_request = await PurchaseRequestDao.get_purchase_request_by_id(db, purchase_request_detail.request_id)
        if not purchase_request:
            return
        purchase_request_detail.request_no = purchase_request.request_no

    @staticmethod
    async def _fill_supplier_snapshot_by_material(
        db: AsyncSession, material_id: int | None, supplier_id: int | None, supplier_name: str | None
    ) -> tuple[int | None, str | None]:
        if material_id is None:
            return supplier_id, supplier_name
        if supplier_id is not None and supplier_name:
            return supplier_id, supplier_name

        return await MaterialSupplierService.resolve_supplier_for_material(db, material_id, supplier_id, supplier_name)

    @staticmethod
    async def _sync_bom_purchase_state(db: AsyncSession, bom_ids: set[int]) -> None:
        valid_bom_ids = {int(bom_id) for bom_id in bom_ids if bom_id is not None}
        if not valid_bom_ids:
            return
        from module_admin.service.purchase_order_service import PurchaseOrderService

        await PurchaseOrderService._sync_bom_purchase_state(db, valid_bom_ids)

    @classmethod
    async def assert_no_related_order_details(cls, db: AsyncSession, purchase_request_detail_ids: list[int]) -> None:
        if not purchase_request_detail_ids:
            return
        related_count = await db.scalar(
            select(func.count()).select_from(PurchaseOrderDetail).where(
                PurchaseOrderDetail.request_detail_id.in_(purchase_request_detail_ids)
            )
        )
        if (related_count or 0) > 0:
            raise ValueError('采购申请明细已生成采购订单，无法删除或重建')

    @classmethod
    async def sync_tracking_for_request_details(cls, db: AsyncSession, request_detail_ids: set[int]) -> None:
        request_ids: set[int] = set()
        for request_detail_id in request_detail_ids:
            purchase_request_detail = await PurchaseRequestDetailDao.get_purchase_request_detail_by_id(db, request_detail_id)
            if not purchase_request_detail:
                continue
            if purchase_request_detail.request_id is not None:
                request_ids.add(int(purchase_request_detail.request_id))

            ordered_quantity = float(
                await db.scalar(
                    select(func.coalesce(func.sum(PurchaseOrderDetail.quantity), 0)).where(
                        PurchaseOrderDetail.request_detail_id == request_detail_id
                    )
                )
                or 0
            )
            warehouse_inbound_quantity = float(
                await db.scalar(
                    select(
                        func.coalesce(
                            func.sum(func.coalesce(MaterialInboundDetail.qualified_quantity, MaterialInboundDetail.inbound_quantity, 0)),
                            0,
                        )
                    )
                    .select_from(MaterialInboundDetail)
                    .join(MaterialInbound, MaterialInbound.id == MaterialInboundDetail.inbound_id)
                    .join(PurchaseOrderDetail, MaterialInboundDetail.order_detail_id == PurchaseOrderDetail.id)
                    .where(
                        PurchaseOrderDetail.request_detail_id == request_detail_id,
                        func.coalesce(MaterialInbound.status, 0) == 1,
                        func.coalesce(MaterialInbound.is_deleted, 0) != 1,
                    )
                )
                or 0
            )
            direct_inbound_quantity = float(
                await db.scalar(
                    select(func.coalesce(func.sum(PurchaseDirectDelivery.company_confirmed_qty), 0))
                    .select_from(PurchaseDirectDelivery)
                    .join(PurchaseOrderDetail, PurchaseDirectDelivery.purchase_order_detail_id == PurchaseOrderDetail.id)
                    .where(
                        PurchaseOrderDetail.request_detail_id == request_detail_id,
                        PurchaseDirectDelivery.status == 'company_confirmed',
                        func.coalesce(PurchaseDirectDelivery.is_deleted, 0) != 1,
                    )
                )
                or 0
            )
            inbound_quantity = round(warehouse_inbound_quantity + direct_inbound_quantity, 3)
            request_quantity = float(purchase_request_detail.quantity or 0)
            if request_quantity > 0 and inbound_quantity >= request_quantity:
                status = 4
            elif inbound_quantity > 0:
                status = 3
            elif request_quantity > 0 and ordered_quantity >= request_quantity:
                status = 2
            elif ordered_quantity > 0:
                status = 1
            else:
                status = 0

            await PurchaseRequestDetailDao.edit_purchase_request_detail_dao(
                db,
                {
                    'id': request_detail_id,
                    'request_no': purchase_request_detail.request_no,
                    'ordered_quantity': ordered_quantity,
                    'inbound_quantity': inbound_quantity,
                    'status': status,
                },
            )

        if request_ids:
            from module_admin.service.purchase_request_service import PurchaseRequestService

            await PurchaseRequestService.sync_status_by_detail_services(db, request_ids)

    @classmethod
    async def add_purchase_request_detail_services(cls, db: AsyncSession, purchase_request_detail: PurchaseRequestDetailModel) -> None:
        await cls._fill_request_snapshot(db, purchase_request_detail)
        supplier_id, supplier_name = await cls._fill_supplier_snapshot_by_material(
            db,
            purchase_request_detail.material_id,
            purchase_request_detail.supplier_id,
            purchase_request_detail.supplier_name,
        )
        purchase_request_detail.supplier_id = supplier_id
        purchase_request_detail.supplier_name = supplier_name
        purchase_request_detail.ordered_quantity = purchase_request_detail.ordered_quantity or 0
        purchase_request_detail.inbound_quantity = purchase_request_detail.inbound_quantity or 0
        purchase_request_detail.status = purchase_request_detail.status if purchase_request_detail.status is not None else 0
        await PurchaseRequestDetailDao.add_purchase_request_detail_dao(db, purchase_request_detail)
        await cls._sync_bom_purchase_state(db, {purchase_request_detail.bom_id} if purchase_request_detail.bom_id is not None else set())
        await db.commit()

    @classmethod
    async def edit_purchase_request_detail_services(cls, db: AsyncSession, purchase_request_detail: PurchaseRequestDetailModel) -> None:
        original_detail = (
            await PurchaseRequestDetailDao.get_purchase_request_detail_by_id(db, purchase_request_detail.id)
            if purchase_request_detail.id is not None
            else None
        )
        await cls._fill_request_snapshot(db, purchase_request_detail)
        purchase_request_detail_dict = purchase_request_detail.model_dump(exclude_unset=True, exclude={'created_at', 'updated_at'})
        effective_material_id = purchase_request_detail_dict.get('material_id')
        if effective_material_id is None and original_detail and original_detail.material_id is not None:
            effective_material_id = int(original_detail.material_id)
        original_supplier_id = int(original_detail.supplier_id) if original_detail and original_detail.supplier_id is not None else None
        original_supplier_name = original_detail.supplier_name if original_detail else None
        supplier_id, supplier_name = await cls._fill_supplier_snapshot_by_material(
            db,
            effective_material_id,
            purchase_request_detail_dict.get('supplier_id', original_supplier_id),
            purchase_request_detail_dict.get('supplier_name', original_supplier_name),
        )
        if purchase_request_detail_dict.get('supplier_id') is None and supplier_id is not None:
            purchase_request_detail_dict['supplier_id'] = int(supplier_id)
        if not purchase_request_detail_dict.get('supplier_name') and supplier_name:
            purchase_request_detail_dict['supplier_name'] = supplier_name
        await PurchaseRequestDetailDao.edit_purchase_request_detail_dao(db, purchase_request_detail_dict)
        request_detail_ids = {int(purchase_request_detail.id)} if purchase_request_detail.id is not None else set()
        if request_detail_ids:
            await cls.sync_tracking_for_request_details(db, request_detail_ids)
        bom_ids: set[int] = set()
        if original_detail and original_detail.bom_id is not None:
            bom_ids.add(int(original_detail.bom_id))
        if purchase_request_detail.bom_id is not None:
            bom_ids.add(int(purchase_request_detail.bom_id))
        await cls._sync_bom_purchase_state(db, bom_ids)
        await db.commit()

    @classmethod
    async def delete_purchase_request_detail_services(cls, db: AsyncSession, delete_purchase_request_detail: DeletePurchaseRequestDetailModel) -> None:
        purchase_request_detail_id_list = delete_purchase_request_detail.ids.split(',') if delete_purchase_request_detail.ids else []
        if purchase_request_detail_id_list:
            detail_ids = [int(purchase_request_detail_id) for purchase_request_detail_id in purchase_request_detail_id_list]
            await cls.assert_no_related_order_details(db, detail_ids)
            detail_list = await PurchaseRequestDetailDao.get_purchase_request_detail_by_ids(db, detail_ids)
            bom_ids = {int(detail.bom_id) for detail in detail_list if detail.bom_id is not None}
            await PurchaseRequestDetailDao.delete_purchase_request_detail_dao(db, detail_ids)
            await cls._sync_bom_purchase_state(db, bom_ids)
            await db.commit()

    @classmethod
    async def get_purchase_request_detail_detail_services(cls, db: AsyncSession, purchase_request_detail_id: int) -> PurchaseRequestDetail | None:
        purchase_request_detail = await PurchaseRequestDetailDao.get_purchase_request_detail_by_id(db, purchase_request_detail_id)
        return purchase_request_detail
