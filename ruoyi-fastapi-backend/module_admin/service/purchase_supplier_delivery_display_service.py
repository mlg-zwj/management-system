from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from module_admin.dao.part_dao import PartDao
from module_admin.dao.purchase_request_detail_dao import PurchaseRequestDetailDao
from module_admin.entity.do.material_inbound_detail_do import MaterialInboundDetail
from module_admin.entity.do.material_inbound_do import MaterialInbound
from module_admin.entity.do.purchase_order_detail_do import PurchaseOrderDetail
from module_admin.entity.do.purchase_supplier_delivery_do import (
    PurchaseSupplierDelivery,
    PurchaseSupplierDeliveryDetail,
)
from module_admin.entity.do.purchase_supplier_return_do import PurchaseSupplierReturn, PurchaseSupplierReturnDetail
from module_admin.entity.vo.purchase_supplier_delivery_vo import PurchaseSupplierDeliveryDetailModel
from module_admin.service.purchase_supplier_delivery_tracking_service import PurchaseSupplierDeliveryTrackingService


class PurchaseSupplierDeliveryDisplayService:
    """供应商发货列表、详情和入库入口的显示补全。"""

    @staticmethod
    def _clean_text(value: str | None) -> str:
        return str(value or '').strip()

    @classmethod
    def build_delivery_order_summary(cls, order_nos: list[str | None]) -> str | None:
        normalized_order_nos: list[str] = []
        seen_order_nos: set[str] = set()
        for order_no in order_nos:
            normalized_order_no = cls._clean_text(order_no)
            if not normalized_order_no or normalized_order_no in seen_order_nos:
                continue
            seen_order_nos.add(normalized_order_no)
            normalized_order_nos.append(normalized_order_no)
        if not normalized_order_nos:
            return None
        if len(normalized_order_nos) == 1:
            return normalized_order_nos[0]
        return f'{normalized_order_nos[0]} 等{len(normalized_order_nos)}单'

    @classmethod
    async def get_delivery_tracking_map(
        cls, db: AsyncSession, delivery_ids: list[int]
    ) -> dict[int, dict[str, float | str | None]]:
        normalized_delivery_ids = sorted({int(delivery_id) for delivery_id in delivery_ids if delivery_id is not None})
        if not normalized_delivery_ids:
            return {}
        rows = (
            await db.execute(
                select(
                    PurchaseSupplierDelivery.id.label('id'),
                    PurchaseSupplierDelivery.received_qty.label('received_qty'),
                    PurchaseSupplierDelivery.return_qty.label('return_qty'),
                    PurchaseSupplierDelivery.status.label('status'),
                    PurchaseSupplierDelivery.arrival_status.label('arrival_status'),
                ).where(
                    PurchaseSupplierDelivery.id.in_(normalized_delivery_ids),
                    func.coalesce(PurchaseSupplierDelivery.is_deleted, 0) != 1,
                )
            )
        ).mappings().all()
        return {
            int(row.get('id')): {
                'received_qty': float(row.get('received_qty') or 0),
                'return_qty': float(row.get('return_qty') or 0),
                'status': row.get('status'),
                'arrival_status': row.get('arrival_status'),
            }
            for row in rows
            if row.get('id') is not None
        }

    @staticmethod
    def merge_display_values(values: list[str | None]) -> str | None:
        merged_values: list[str] = []
        seen_values: set[str] = set()
        for value in values:
            normalized_value = str(value or '').strip()
            if not normalized_value or normalized_value in seen_values:
                continue
            seen_values.add(normalized_value)
            merged_values.append(normalized_value)
        return ', '.join(merged_values) if merged_values else None

    @classmethod
    async def get_part_no_map(cls, db: AsyncSession, part_ids: set[int]) -> dict[int, str | None]:
        normalized_part_ids = sorted({int(part_id) for part_id in part_ids if part_id is not None})
        if not normalized_part_ids:
            return {}
        part_list = await PartDao.get_part_list_by_ids(db, normalized_part_ids)
        return {
            int(part.id): part.part_no
            for part in part_list
            if getattr(part, 'id', None) is not None
        }

    @classmethod
    async def get_request_detail_board_part_code_map(
        cls, db: AsyncSession, request_detail_ids: set[int] | list[int]
    ) -> dict[int, str | None]:
        normalized_request_detail_ids = sorted({int(item) for item in request_detail_ids if item is not None})
        if not normalized_request_detail_ids:
            return {}
        request_detail_list = await PurchaseRequestDetailDao.get_purchase_request_detail_by_ids(db, normalized_request_detail_ids)
        return {
            int(detail.id): str(getattr(detail, 'board_part_code', None) or '').strip() or None
            for detail in request_detail_list
            if getattr(detail, 'id', None) is not None
        }

    @classmethod
    async def get_order_display_map(cls, db: AsyncSession, order_ids: list[int]) -> dict[int, dict[str, str | None]]:
        normalized_order_ids = sorted({int(order_id) for order_id in order_ids if order_id is not None})
        if not normalized_order_ids:
            return {}
        order_rows = (
            await db.execute(
                select(
                    PurchaseOrderDetail.order_id.label('owner_id'),
                    PurchaseOrderDetail.mold_no.label('mold_no'),
                    PurchaseOrderDetail.part_id.label('part_id'),
                    PurchaseOrderDetail.request_detail_id.label('request_detail_id'),
                )
                .where(PurchaseOrderDetail.order_id.in_(normalized_order_ids))
                .order_by(PurchaseOrderDetail.id.asc())
            )
        ).mappings().all()
        part_no_map = await cls.get_part_no_map(
            db,
            {
                int(row.get('part_id'))
                for row in order_rows
                if row.get('part_id') is not None
            },
        )
        board_part_code_by_request_detail_id = await cls.get_request_detail_board_part_code_map(
            db,
            {
                int(row.get('request_detail_id'))
                for row in order_rows
                if row.get('request_detail_id') is not None
            },
        )
        display_by_order_id: dict[int, dict[str, list[str | None]]] = {}
        for row in order_rows:
            owner_id = row.get('owner_id')
            if owner_id is None:
                continue
            order_display = display_by_order_id.setdefault(int(owner_id), {'mold_values': [], 'part_values': []})
            order_display['mold_values'].append(row.get('mold_no'))
            part_no = part_no_map.get(int(row.get('part_id'))) if row.get('part_id') is not None else None
            if not part_no and row.get('request_detail_id') is not None:
                part_no = board_part_code_by_request_detail_id.get(int(row.get('request_detail_id')))
            order_display['part_values'].append(part_no)
        return {
            order_id: {
                'mold_no': cls.merge_display_values(display.get('mold_values', [])),
                'part_no': cls.merge_display_values(display.get('part_values', [])),
            }
            for order_id, display in display_by_order_id.items()
        }

    @classmethod
    async def get_delivery_display_map(cls, db: AsyncSession, delivery_ids: list[int]) -> dict[int, dict[str, str | None]]:
        normalized_delivery_ids = sorted({int(delivery_id) for delivery_id in delivery_ids if delivery_id is not None})
        if not normalized_delivery_ids:
            return {}
        delivery_rows = (
            await db.execute(
                select(
                    PurchaseSupplierDeliveryDetail.delivery_id.label('owner_id'),
                    PurchaseSupplierDeliveryDetail.mold_no.label('detail_mold_no'),
                    PurchaseSupplierDeliveryDetail.material_no.label('detail_material_no'),
                    PurchaseSupplierDeliveryDetail.part_no.label('detail_part_no'),
                    PurchaseOrderDetail.mold_no.label('order_mold_no'),
                    PurchaseOrderDetail.material_no.label('order_material_no'),
                    PurchaseOrderDetail.part_id.label('part_id'),
                )
                .select_from(PurchaseSupplierDeliveryDetail)
                .outerjoin(
                    PurchaseOrderDetail,
                    PurchaseOrderDetail.id == PurchaseSupplierDeliveryDetail.purchase_order_detail_id,
                )
                .where(PurchaseSupplierDeliveryDetail.delivery_id.in_(normalized_delivery_ids))
                .order_by(PurchaseSupplierDeliveryDetail.id.asc())
            )
        ).mappings().all()
        part_no_map = await cls.get_part_no_map(
            db,
            {
                int(row.get('part_id'))
                for row in delivery_rows
                if row.get('part_id') is not None
            },
        )
        display_by_delivery_id: dict[int, dict[str, list[str | None]]] = {}
        for row in delivery_rows:
            owner_id = row.get('owner_id')
            if owner_id is None:
                continue
            delivery_display = display_by_delivery_id.setdefault(
                int(owner_id),
                {'mold_values': [], 'material_values': [], 'part_values': []},
            )
            delivery_display['mold_values'].append(row.get('detail_mold_no') or row.get('order_mold_no'))
            delivery_display['material_values'].append(row.get('detail_material_no') or row.get('order_material_no'))
            delivery_display['part_values'].append(
                row.get('detail_part_no')
                or (part_no_map.get(int(row.get('part_id'))) if row.get('part_id') is not None else None)
            )
        return {
            delivery_id: {
                'mold_no': cls.merge_display_values(display.get('mold_values', [])),
                'material_no': cls.merge_display_values(display.get('material_values', [])),
                'part_no': cls.merge_display_values(display.get('part_values', [])),
            }
            for delivery_id, display in display_by_delivery_id.items()
        }

    @classmethod
    async def get_inbound_display_map(cls, db: AsyncSession, inbound_ids: list[int]) -> dict[int, dict[str, str | None]]:
        normalized_inbound_ids = sorted({int(inbound_id) for inbound_id in inbound_ids if inbound_id is not None})
        if not normalized_inbound_ids:
            return {}
        inbound_rows = (
            await db.execute(
                select(
                    MaterialInboundDetail.inbound_id.label('owner_id'),
                    MaterialInboundDetail.mold_no.label('mold_no'),
                    MaterialInboundDetail.part_id.label('part_id'),
                    MaterialInboundDetail.supplier_delivery_detail_id.label('supplier_delivery_detail_id'),
                    PurchaseOrderDetail.request_detail_id.label('request_detail_id'),
                    PurchaseSupplierDeliveryDetail.part_no.label('delivery_part_no'),
                )
                .select_from(MaterialInboundDetail)
                .outerjoin(PurchaseOrderDetail, PurchaseOrderDetail.id == MaterialInboundDetail.order_detail_id)
                .outerjoin(
                    PurchaseSupplierDeliveryDetail,
                    PurchaseSupplierDeliveryDetail.id == MaterialInboundDetail.supplier_delivery_detail_id,
                )
                .where(MaterialInboundDetail.inbound_id.in_(normalized_inbound_ids))
                .order_by(MaterialInboundDetail.id.asc())
            )
        ).mappings().all()
        part_no_map = await cls.get_part_no_map(
            db,
            {
                int(row.get('part_id'))
                for row in inbound_rows
                if row.get('part_id') is not None
            },
        )
        board_part_code_by_request_detail_id = await cls.get_request_detail_board_part_code_map(
            db,
            {
                int(row.get('request_detail_id'))
                for row in inbound_rows
                if row.get('request_detail_id') is not None
            },
        )
        display_by_inbound_id: dict[int, dict[str, list[str | None]]] = {}
        for row in inbound_rows:
            owner_id = row.get('owner_id')
            if owner_id is None:
                continue
            inbound_display = display_by_inbound_id.setdefault(int(owner_id), {'mold_values': [], 'part_values': []})
            inbound_display['mold_values'].append(row.get('mold_no'))
            part_no = part_no_map.get(int(row.get('part_id'))) if row.get('part_id') is not None else None
            if not part_no:
                part_no = row.get('delivery_part_no')
            if not part_no and row.get('request_detail_id') is not None:
                part_no = board_part_code_by_request_detail_id.get(int(row.get('request_detail_id')))
            inbound_display['part_values'].append(part_no)
        return {
            inbound_id: {
                'mold_no': cls.merge_display_values(display.get('mold_values', [])),
                'part_no': cls.merge_display_values(display.get('part_values', [])),
            }
            for inbound_id, display in display_by_inbound_id.items()
        }

    @classmethod
    async def enrich_delivery_detail_list(
        cls, db: AsyncSession, detail_list: list[PurchaseSupplierDeliveryDetail]
    ) -> list[PurchaseSupplierDeliveryDetailModel]:
        if not detail_list:
            return []
        order_detail_ids = sorted(
            {
                int(detail.purchase_order_detail_id)
                for detail in detail_list
                if detail.purchase_order_detail_id is not None
            }
        )
        order_detail_map: dict[int, PurchaseOrderDetail] = {}
        part_ids: set[int] = set()
        if order_detail_ids:
            order_detail_rows = (
                await db.execute(select(PurchaseOrderDetail).where(PurchaseOrderDetail.id.in_(order_detail_ids)))
            ).scalars().all()
            order_detail_map = {
                int(order_detail.id): order_detail
                for order_detail in order_detail_rows
                if getattr(order_detail, 'id', None) is not None
            }
            part_ids = {
                int(order_detail.part_id)
                for order_detail in order_detail_rows
                if getattr(order_detail, 'part_id', None) is not None
            }
        occupied_quantity_by_order_detail_id: dict[int, float] = {}
        if order_detail_ids:
            return_summary_subquery = (
                select(
                    PurchaseSupplierReturnDetail.inbound_detail_id.label('inbound_detail_id'),
                    func.coalesce(func.sum(PurchaseSupplierReturnDetail.return_qty), 0).label('return_qty'),
                )
                .select_from(PurchaseSupplierReturnDetail)
                .join(PurchaseSupplierReturn, PurchaseSupplierReturn.id == PurchaseSupplierReturnDetail.return_id)
                .where(
                    PurchaseSupplierReturn.is_deleted == 0,
                    PurchaseSupplierReturn.status != 'cancelled',
                )
                .group_by(PurchaseSupplierReturnDetail.inbound_detail_id)
                .subquery()
            )
            occupied_rows = (
                await db.execute(
                    select(
                        MaterialInboundDetail.order_detail_id.label('order_detail_id'),
                        (
                            func.coalesce(func.sum(MaterialInboundDetail.inbound_quantity), 0)
                            - func.coalesce(func.sum(return_summary_subquery.c.return_qty), 0)
                        ).label('occupied_quantity'),
                    )
                    .select_from(MaterialInboundDetail)
                    .join(MaterialInbound, MaterialInbound.id == MaterialInboundDetail.inbound_id)
                    .outerjoin(
                        return_summary_subquery,
                        return_summary_subquery.c.inbound_detail_id == MaterialInboundDetail.id,
                    )
                    .where(
                        MaterialInboundDetail.order_detail_id.in_(order_detail_ids),
                        func.coalesce(MaterialInbound.status, 0) == 1,
                        func.coalesce(MaterialInbound.is_deleted, 0) != 1,
                    )
                    .group_by(MaterialInboundDetail.order_detail_id)
                )
            ).mappings().all()
            occupied_quantity_by_order_detail_id = {
                int(row.get('order_detail_id')): float(row.get('occupied_quantity') or 0)
                for row in occupied_rows
                if row.get('order_detail_id') is not None
            }
        part_no_map = await cls.get_part_no_map(db, part_ids)
        enriched_detail_list: list[PurchaseSupplierDeliveryDetailModel] = []
        for detail in detail_list:
            detail_model = PurchaseSupplierDeliveryDetailModel.model_validate(detail, from_attributes=True)
            order_detail = (
                order_detail_map.get(int(detail.purchase_order_detail_id))
                if detail.purchase_order_detail_id is not None
                else None
            )
            if not detail_model.mold_no and order_detail is not None:
                detail_model.mold_no = order_detail.mold_no
            if not detail_model.material_mark and order_detail is not None:
                detail_model.material_mark = getattr(order_detail, 'material_mark', None)
            if not detail_model.part_no and order_detail is not None and order_detail.part_id is not None:
                detail_model.part_no = part_no_map.get(int(order_detail.part_id))
            pending_snapshot = PurchaseSupplierDeliveryTrackingService.build_delivery_pending_snapshot(detail_model)
            detail_model.arrival_confirmed_qty = pending_snapshot.get('arrival_confirmed_qty')
            detail_model.arrival_exception_qty = pending_snapshot.get('arrival_exception_qty')
            detail_model.pending_arrival_qty = pending_snapshot.get('pending_arrival_qty')
            detail_pending_inbound_qty = float(pending_snapshot.get('pending_inbound_qty') or 0)
            if order_detail is not None:
                order_detail_id = int(order_detail.id)
                order_quantity = float(getattr(order_detail, 'quantity', 0) or 0)
                occupied_quantity = occupied_quantity_by_order_detail_id.get(order_detail_id, 0)
                order_remaining_quantity = max(order_quantity - occupied_quantity, 0)
                detail_pending_inbound_qty = min(detail_pending_inbound_qty, order_remaining_quantity)
            detail_model.pending_inbound_qty = round(detail_pending_inbound_qty, 3)
            enriched_detail_list.append(detail_model)
        return enriched_detail_list
