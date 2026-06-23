from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_admin.dao.purchase_order_dao import PurchaseOrderDao
from module_admin.dao.purchase_order_detail_dao import PurchaseOrderDetailDao
from module_admin.entity.vo.purchase_order_detail_vo import PurchaseOrderDetailModel
from module_admin.entity.vo.purchase_order_vo import PurchaseOrderModel, PurchaseOrderPageQueryModel
from module_admin.service.purchase_order_execution_snapshot_service import PurchaseOrderExecutionSnapshotService


class PurchaseOrderReadFacadeService:
    """采购订单只读展示入口，隔离列表和详情查询组装。"""

    @classmethod
    async def _enrich_order_execution_rows(cls, db: AsyncSession, rows: list[dict], *, order_service=None) -> list[dict]:
        service = order_service or PurchaseOrderExecutionSnapshotService
        return await service._enrich_order_execution_rows(db, rows)

    @classmethod
    async def _fill_detail_inbound_metrics(
        cls,
        db: AsyncSession,
        detail_list: list,
        *,
        order_service=None,
    ) -> list[PurchaseOrderDetailModel]:
        service = order_service or PurchaseOrderExecutionSnapshotService
        return await service._fill_detail_inbound_metrics(db, detail_list)

    @classmethod
    async def get_purchase_order_list_services(
        cls,
        db: AsyncSession,
        query_object: PurchaseOrderPageQueryModel,
        is_page: bool = False,
        *,
        order_service=None,
    ) -> PageModel | list[PurchaseOrderModel]:
        purchase_order_list_result = await PurchaseOrderDao.get_purchase_order_list(db, query_object, is_page)
        if isinstance(purchase_order_list_result, PageModel):
            purchase_order_list_result.rows = await cls._enrich_order_execution_rows(
                db,
                list(purchase_order_list_result.rows or []),
                order_service=order_service,
            )
        elif isinstance(purchase_order_list_result, list):
            purchase_order_list_result = await cls._enrich_order_execution_rows(
                db,
                purchase_order_list_result,
                order_service=order_service,
            )
        return purchase_order_list_result

    @classmethod
    async def get_purchase_order_detail_services(
        cls,
        db: AsyncSession,
        purchase_order_id: int,
        *,
        order_service=None,
    ) -> dict | None:
        purchase_order = await PurchaseOrderDao.get_purchase_order_by_id(db, purchase_order_id)
        if purchase_order:
            enriched_orders = await cls._enrich_order_execution_rows(
                db,
                [purchase_order],
                order_service=order_service,
            )
            purchase_order = enriched_orders[0]
            detail_list = await PurchaseOrderDetailDao.get_purchase_order_detail_list_by_order_id(db, purchase_order_id)
            purchase_order['detail_list'] = await cls._fill_detail_inbound_metrics(
                db,
                detail_list,
                order_service=order_service,
            )
        return purchase_order

    @classmethod
    async def get_purchase_order_detail_list_services(
        cls,
        db: AsyncSession,
        order_id: int,
        *,
        order_service=None,
    ) -> list[PurchaseOrderDetailModel]:
        detail_list = await PurchaseOrderDetailDao.get_purchase_order_detail_list_by_order_id(db, order_id)
        return await cls._fill_detail_inbound_metrics(
            db,
            detail_list,
            order_service=order_service,
        )
