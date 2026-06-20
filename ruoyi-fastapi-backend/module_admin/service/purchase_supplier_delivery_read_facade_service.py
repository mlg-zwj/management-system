from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_admin.entity.do.purchase_supplier_delivery_do import PurchaseSupplierDelivery
from module_admin.entity.vo.material_inbound_vo import MaterialInboundPageQueryModel
from module_admin.entity.vo.purchase_order_vo import PurchaseOrderPageQueryModel
from module_admin.entity.vo.purchase_supplier_delivery_vo import (
    PurchaseSupplierDeliveryExceptionPageQueryModel,
    PurchaseSupplierDeliveryModel,
    PurchaseSupplierDeliveryPageQueryModel,
    SupplierDeliveryAvailableDetailQueryModel,
)
from module_admin.service.purchase_supplier_delivery_availability_service import (
    PurchaseSupplierDeliveryAvailabilityService,
)
from module_admin.service.purchase_supplier_delivery_order_service import PurchaseSupplierDeliveryOrderService
from module_admin.service.purchase_supplier_delivery_exception_service import PurchaseSupplierDeliveryExceptionService
from module_admin.service.purchase_supplier_delivery_query_service import PurchaseSupplierDeliveryQueryService


class PurchaseSupplierDeliveryReadFacadeService:
    """供应商发货只读展示入口，统一承接主 facade 的查询 wrapper。"""

    @classmethod
    async def get_supplier_available_delivery_plan_services(
        cls,
        db,
        partner_id: int,
        query,
        *,
        delivery_service=None,
    ):
        return await PurchaseSupplierDeliveryAvailabilityService.get_supplier_available_delivery_plan_services(
            db,
            partner_id,
            query,
        )

    @classmethod
    async def get_supplier_available_delivery_destination_services(
        cls,
        db: AsyncSession,
        partner_id: int,
        query: SupplierDeliveryAvailableDetailQueryModel,
        *,
        delivery_service=None,
    ) -> list[dict]:
        return await PurchaseSupplierDeliveryAvailabilityService.get_supplier_available_delivery_destination_services(
            db,
            partner_id,
            query,
            delivery_service=delivery_service,
        )

    @classmethod
    async def get_supplier_available_delivery_detail_services(
        cls,
        db: AsyncSession,
        partner_id: int,
        query: SupplierDeliveryAvailableDetailQueryModel,
        *,
        delivery_service=None,
    ) -> list[dict]:
        return await PurchaseSupplierDeliveryAvailabilityService.get_supplier_available_delivery_detail_services(
            db,
            partner_id,
            query,
            delivery_service=delivery_service,
        )

    @classmethod
    async def get_supplier_order_list_services(
        cls,
        db: AsyncSession,
        query_object: PurchaseOrderPageQueryModel,
        partner_id: int,
        is_page: bool = False,
        *,
        delivery_service=None,
    ) -> PageModel:
        return await PurchaseSupplierDeliveryOrderService.get_supplier_order_list_services(
            db,
            query_object,
            partner_id,
            is_page,
            delivery_service=delivery_service,
        )

    @classmethod
    async def get_supplier_order_detail_services(
        cls,
        db: AsyncSession,
        order_id: int,
        partner_id: int,
        *,
        delivery_service=None,
    ) -> dict:
        return await PurchaseSupplierDeliveryOrderService.get_supplier_order_detail_services(
            db,
            order_id,
            partner_id,
            delivery_service=delivery_service,
        )

    @classmethod
    async def get_delivery_list_services(
        cls,
        db: AsyncSession,
        query_object: PurchaseSupplierDeliveryPageQueryModel,
        is_page: bool = False,
        *,
        delivery_service=None,
    ) -> PageModel | list[PurchaseSupplierDeliveryModel]:
        return await PurchaseSupplierDeliveryQueryService.get_delivery_list_services(
            db,
            query_object,
            is_page,
            delivery_service=delivery_service,
        )

    @classmethod
    async def get_delivery_detail_services(
        cls,
        db: AsyncSession,
        delivery_id: int,
        partner_id: int | None = None,
        *,
        delivery_service=None,
    ) -> PurchaseSupplierDelivery | None:
        return await PurchaseSupplierDeliveryQueryService.get_delivery_detail_services(
            db,
            delivery_id,
            partner_id,
            delivery_service=delivery_service,
        )

    @classmethod
    async def get_delivery_exception_list_services(
        cls,
        db: AsyncSession,
        query_object: PurchaseSupplierDeliveryExceptionPageQueryModel,
        is_page: bool = False,
        *,
        delivery_service=None,
    ) -> PageModel | list[dict]:
        return await PurchaseSupplierDeliveryExceptionService.get_delivery_exception_list_services(
            db,
            query_object,
            is_page,
            delivery_service=delivery_service,
        )

    @classmethod
    async def get_supplier_delivery_detail_services(
        cls,
        db: AsyncSession,
        delivery_id: int,
        partner_id: int,
        *,
        delivery_service=None,
    ) -> PurchaseSupplierDelivery | None:
        return await PurchaseSupplierDeliveryQueryService.get_supplier_delivery_detail_services(
            db,
            delivery_id,
            partner_id,
            delivery_service=delivery_service,
        )

    @classmethod
    async def get_supplier_inbound_list_services(
        cls,
        db: AsyncSession,
        query_object: MaterialInboundPageQueryModel,
        partner_id: int,
        is_page: bool = False,
        *,
        delivery_service=None,
    ) -> PageModel:
        return await PurchaseSupplierDeliveryQueryService.get_supplier_inbound_list_services(
            db,
            query_object,
            partner_id,
            is_page,
            delivery_service=delivery_service,
        )
