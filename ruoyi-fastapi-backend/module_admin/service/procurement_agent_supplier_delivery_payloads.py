from __future__ import annotations

from typing import Any

from exceptions.exception import ServiceException
from module_admin.entity.vo.purchase_supplier_delivery_vo import (
    PurchaseSupplierDeliveryDetailModel,
    PurchaseSupplierDeliveryModel,
)
from module_admin.service import procurement_agent_action_payloads as payloads


def payload_delivery_text(payload: Any) -> str | None:
    if not isinstance(payload, dict):
        return None
    for key in (
        'deliveryDate',
        'delivery_date',
        'promisedDeliveryDate',
        'promised_delivery_date',
        'supplierDeliveryDate',
        'supplier_delivery_date',
        'quoteDeliveryDate',
        'quote_delivery_date',
        'expectedDeliveryDate',
        'expected_delivery_date',
        'deliveryDueAt',
        'delivery_due_at',
        'expectedDate',
        'expected_date',
        'requiredDeliveryDate',
        'required_delivery_date',
        'deliveryDeadline',
        'delivery_deadline',
    ):
        value = payloads.text(payload.get(key))
        if value:
            return value
    for key in ('reply', 'quote', 'selectedQuote', 'awardPayload', 'erpPayload', 'payload', 'order'):
        value = payload_delivery_text(payload.get(key))
        if value:
            return value
    return None


def remove_delivery_fields(payload: dict[str, Any]) -> None:
    for key in (
        'deliveryDate',
        'delivery_date',
        'promisedDeliveryDate',
        'promised_delivery_date',
        'supplierDeliveryDate',
        'supplier_delivery_date',
        'quoteDeliveryDate',
        'quote_delivery_date',
        'deliveryDays',
        'delivery_days',
        'leadTimeDays',
        'lead_time_days',
        'expectedDate',
        'expected_date',
    ):
        payload.pop(key, None)


def delivery_model_from_supplier_reply(
    payload: dict[str, Any],
    *,
    order_id: int,
    default_receive_mode: str,
) -> PurchaseSupplierDeliveryModel:
    delivery_source = payloads.first_dict(
        payload,
        'delivery',
        'shipment',
        'ship',
        'reply.delivery',
        'reply.shipment',
        'reply.ship',
    ) or payload
    detail_values = payloads.first_list(
        delivery_source,
        'detailList',
        'detail_list',
        'details',
        'lines',
        'items',
    ) or payloads.first_list(
        payload,
        'detailList',
        'detail_list',
        'deliveryDetails',
        'delivery_details',
        'shipment.detailList',
        'shipment.details',
        'reply.detailList',
        'reply.deliveryDetails',
        'reply.delivery.detailList',
        'reply.delivery.details',
    )
    if not detail_values:
        raise ServiceException(message='供应商发货必须包含发货明细 detailList')

    receive_mode = (
        payloads.clean_text(
            payloads.first_path(
                delivery_source,
                'receiveMode',
                'receive_mode',
                'destination.receiveMode',
                'destination.receive_mode',
            )
        )
        or default_receive_mode
    )
    receive_site_id = payloads.as_int(
        payloads.first_path(
            delivery_source,
            'receiveSiteId',
            'receive_site_id',
            'destination.receiveSiteId',
            'destination.receive_site_id',
        )
    )
    detail_list: list[PurchaseSupplierDeliveryDetailModel] = []
    for item in detail_values:
        if not isinstance(item, dict):
            raise ServiceException(message='供应商发货明细格式不正确')
        detail_order_id = payloads.as_int(
            payloads.value(item, 'orderId', 'order_id', 'purchaseOrderId', 'purchase_order_id')
        )
        order_detail_id = payloads.as_int(
            payloads.value(
                item,
                'purchaseOrderDetailId',
                'purchase_order_detail_id',
                'orderDetailId',
                'order_detail_id',
                'detailId',
                'detail_id',
                'id',
            )
        )
        delivery_qty = payloads.number(
            payloads.value(item, 'deliveryQty', 'delivery_qty', 'shipQty', 'ship_qty', 'quantity', 'qty')
        )
        if order_detail_id is None:
            raise ServiceException(message='供应商发货明细缺少采购订单明细ID')
        if delivery_qty is None or delivery_qty <= 0:
            raise ServiceException(message='供应商发货明细数量必须大于0')
        detail_list.append(
            PurchaseSupplierDeliveryDetailModel(
                purchase_order_id=detail_order_id or order_id,
                purchase_order_detail_id=order_detail_id,
                receive_mode=payloads.clean_text(
                    payloads.value(item, 'receiveMode', 'receive_mode')
                )
                or receive_mode,
                receive_site_id=payloads.as_int(
                    payloads.value(item, 'receiveSiteId', 'receive_site_id')
                )
                or receive_site_id,
                source_direct_delivery_id=payloads.as_int(
                    payloads.value(
                        item,
                        'sourceDirectDeliveryId',
                        'source_direct_delivery_id',
                        'directDeliveryId',
                        'direct_delivery_id',
                    )
                ),
                delivery_qty=delivery_qty,
                remark=payloads.text(payloads.value(item, 'remark', 'message')),
            )
        )

    return PurchaseSupplierDeliveryModel(
        delivery_no=payloads.text(
            payloads.value(delivery_source, 'deliveryNo', 'delivery_no', 'shipmentNo', 'shipment_no')
        ),
        purchase_order_id=order_id,
        logistics_no=payloads.text(
            payloads.value(delivery_source, 'logisticsNo', 'logistics_no', 'trackingNo', 'tracking_no')
        ),
        delivery_time=payloads.parse_datetime(
            payloads.value(delivery_source, 'deliveryTime', 'delivery_time', 'shippedAt', 'shipped_at')
        ),
        expected_arrival_time=payloads.parse_datetime(
            payloads.value(delivery_source, 'expectedArrivalTime', 'expected_arrival_time', 'arrivalEta', 'arrival_eta')
        ),
        receive_mode=receive_mode,
        receive_site_id=receive_site_id,
        receive_site_name=payloads.text(
            payloads.first_path(delivery_source, 'receiveSiteName', 'receive_site_name', 'destination.receiveSiteName')
        ),
        receive_site_type=payloads.text(
            payloads.first_path(delivery_source, 'receiveSiteType', 'receive_site_type', 'destination.receiveSiteType')
        ),
        receiver_partner_id=payloads.as_int(
            payloads.first_path(
                delivery_source,
                'receiverPartnerId',
                'receiver_partner_id',
                'destination.receiverPartnerId',
            )
        ),
        receiver_partner_name=payloads.text(
            payloads.first_path(
                delivery_source,
                'receiverPartnerName',
                'receiver_partner_name',
                'destination.receiverPartnerName',
            )
        ),
        receiver_address=payloads.text(
            payloads.first_path(delivery_source, 'receiverAddress', 'receiver_address', 'destination.receiverAddress')
        ),
        remark=payloads.text(payloads.value(delivery_source, 'remark', 'message', 'note')),
        detail_list=detail_list,
    )
