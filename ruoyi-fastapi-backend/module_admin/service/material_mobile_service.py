from datetime import datetime
from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from config.env import DataBaseConfig
from exceptions.exception import ServiceException
from module_admin.dao.material_dao import MaterialDao
from module_admin.entity.vo.material_inbound_detail_vo import MaterialInboundDetailModel
from module_admin.entity.vo.material_inbound_vo import MaterialInboundModel
from module_admin.entity.vo.material_mobile_vo import (
    MobileBatchOptionQueryModel,
    MobileMaterialInboundSaveModel,
    MobileMaterialOptionQueryModel,
    MobileMaterialOutboundSaveModel,
    MobileRecentRecordQueryModel,
)
from module_admin.service.material_inbound_service import MaterialInboundService


class MaterialMobileService:
    """
    移动端物料出入库服务层
    """
    _outbound_schema_ready = False

    @staticmethod
    def _normalize_limit(limit: int | None, default: int, maximum: int) -> int:
        return max(1, min(int(limit or default), maximum))

    @staticmethod
    def _clean_text(value: str | None) -> str:
        return (value or '').strip()

    @classmethod
    def _parse_datetime_value(cls, value: str | None) -> datetime:
        text_value = cls._clean_text(value)
        if not text_value:
            return datetime.now()
        normalized = text_value.replace('T', ' ').replace('Z', '')
        try:
            if len(normalized) == 10:
                return datetime.strptime(normalized, '%Y-%m-%d')
            return datetime.fromisoformat(normalized)
        except ValueError as exc:
            raise ServiceException(message='日期格式不正确') from exc

    @classmethod
    async def _ensure_outbound_tables(cls, db: AsyncSession) -> None:
        if cls._outbound_schema_ready:
            return
        await cls._ensure_required_table_columns(
            db,
            {
                'material_outbound': {
                    'id',
                    'outbound_no',
                    'warehouse',
                    'total_quantity',
                    'total_amount',
                    'status',
                    'purpose',
                    'remark',
                    'created_by',
                    'created_by_name',
                    'outbound_date',
                    'created_at',
                    'updated_by',
                    'updated_at',
                },
                'material_outbound_detail': {
                    'id',
                    'outbound_id',
                    'outbound_no',
                    'batch_id',
                    'batch_no',
                    'material_id',
                    'material_no',
                    'material_name',
                    'specification',
                    'unit',
                    'warehouse',
                    'available_quantity',
                    'outbound_quantity',
                    'unit_price',
                    'total_price',
                    'remark',
                    'created_at',
                    'updated_at',
                },
            },
        )
        cls._outbound_schema_ready = True

    @classmethod
    async def _ensure_required_table_columns(
        cls,
        db: AsyncSession,
        table_requirements: dict[str, set[str]],
    ) -> None:
        missing_messages: list[str] = []
        for table_name, required_columns in table_requirements.items():
            existing_columns = await cls._get_table_columns(db, table_name)
            if not existing_columns:
                missing_messages.append(f'{table_name}(table missing)')
                continue
            missing_columns = sorted(column for column in required_columns if column not in existing_columns)
            if missing_columns:
                missing_messages.append(f'{table_name}: {", ".join(missing_columns)}')
        if missing_messages:
            raise ServiceException(
                message='当前数据库结构未完成迁移，请先补齐以下表结构后再操作：' + '; '.join(missing_messages)
            )

    @classmethod
    async def _get_table_columns(cls, db: AsyncSession, table_name: str) -> set[str]:
        schema_condition = "table_schema = current_schema()" if DataBaseConfig.db_type == 'postgresql' else "table_schema = DATABASE()"
        rows = (
            await db.execute(
                text(
                    f"""
                    SELECT column_name
                    FROM information_schema.columns
                    WHERE {schema_condition}
                      AND table_name = :table_name
                    """
                ),
                {'table_name': table_name},
            )
        ).all()
        return {
            str(row[0]).strip()
            for row in rows
            if row and row[0] is not None
        }

    @classmethod
    async def _generate_outbound_no(cls, db: AsyncSession) -> str:
        await cls._ensure_outbound_tables(db)
        today = datetime.now().strftime('%Y%m%d')
        prefix = f'OUT{today}'
        result = await db.execute(
            text(
                """
                SELECT outbound_no
                FROM material_outbound
                WHERE outbound_no LIKE :prefix_pattern
                ORDER BY outbound_no DESC
                LIMIT 1
                """
            ),
            {'prefix_pattern': f'{prefix}%'},
        )
        last_no = result.scalar()
        if last_no:
            suffix = str(last_no).replace(prefix, '', 1)
            sequence = int(suffix) + 1 if suffix.isdigit() else 1
        else:
            sequence = 1
        return f'{prefix}{sequence:04d}'

    @classmethod
    async def get_material_options_services(
        cls, db: AsyncSession, query: MobileMaterialOptionQueryModel
    ) -> list[dict[str, Any]]:
        limit = cls._normalize_limit(query.limit, 20, 100)
        keyword = cls._clean_text(query.q).lower()
        rows = (
            await db.execute(
                text(
                    """
                    SELECT
                        id,
                        material_no AS "materialNo",
                        material_name AS "materialName",
                        specification,
                        unit,
                        unit_price AS "unitPrice",
                        stock_quantity AS "stockQuantity",
                        supplier_name AS "supplierName"
                    FROM material
                    WHERE COALESCE(is_deleted, 0) = 0
                      AND (
                            :keyword = ''
                         OR LOWER(material_no) LIKE :keyword_like
                         OR LOWER(material_name) LIKE :keyword_like
                         OR LOWER(COALESCE(specification, '')) LIKE :keyword_like
                      )
                    ORDER BY stock_quantity DESC NULLS LAST, id DESC
                    LIMIT :limit
                    """
                ),
                {
                    'keyword': keyword,
                    'keyword_like': f'%{keyword}%',
                    'limit': limit,
                },
            )
        ).mappings().all()
        return [dict(row) for row in rows]

    @classmethod
    async def get_warehouse_options_services(
        cls, db: AsyncSession, query: MobileMaterialOptionQueryModel
    ) -> list[dict[str, Any]]:
        limit = cls._normalize_limit(query.limit, 20, 100)
        keyword = cls._clean_text(query.q).lower()
        rows = (
            await db.execute(
                text(
                    """
                    SELECT
                        id,
                        warehouse_no AS "warehouseNo",
                        warehouse_name AS "warehouseName",
                        warehouse_type AS "warehouseType"
                    FROM warehouse
                    WHERE COALESCE(is_deleted, 0) = 0
                      AND COALESCE(status, 1) = 1
                      AND (
                            :keyword = ''
                         OR LOWER(warehouse_no) LIKE :keyword_like
                         OR LOWER(warehouse_name) LIKE :keyword_like
                      )
                    ORDER BY id DESC
                    LIMIT :limit
                    """
                ),
                {
                    'keyword': keyword,
                    'keyword_like': f'%{keyword}%',
                    'limit': limit,
                },
            )
        ).mappings().all()
        return [dict(row) for row in rows]

    @classmethod
    async def get_partner_options_services(
        cls, db: AsyncSession, query: MobileMaterialOptionQueryModel, bound_partner_id: int | None = None
    ) -> list[dict[str, Any]]:
        limit = cls._normalize_limit(query.limit, 20, 100)
        keyword = cls._clean_text(query.q).lower()
        partner_id = int(bound_partner_id) if bound_partner_id is not None else query.partner_id
        rows = (
            await db.execute(
                text(
                    """
                    SELECT
                        id,
                        partner_code AS "partnerCode",
                        partner_name AS "partnerName",
                        contact_name AS "contactName",
                        contact_phone AS "contactPhone"
                    FROM partner
                    WHERE COALESCE(is_deleted, 0) = 0
                      AND COALESCE(status, 'active') = 'active'
                      AND (CAST(:partner_id AS BIGINT) IS NULL OR id = CAST(:partner_id AS BIGINT))
                      AND (
                            :keyword = ''
                         OR LOWER(partner_code) LIKE :keyword_like
                         OR LOWER(partner_name) LIKE :keyword_like
                         OR LOWER(COALESCE(contact_name, '')) LIKE :keyword_like
                      )
                    ORDER BY id DESC
                    LIMIT :limit
                    """
                ),
                {
                    'partner_id': partner_id,
                    'keyword': keyword,
                    'keyword_like': f'%{keyword}%',
                    'limit': limit,
                },
            )
        ).mappings().all()
        return [dict(row) for row in rows]

    @classmethod
    async def get_supplier_delivery_options_services(
        cls, db: AsyncSession, query: MobileMaterialOptionQueryModel, bound_partner_id: int | None = None
    ) -> list[dict[str, Any]]:
        limit = cls._normalize_limit(query.limit, 50, 500)
        keyword = cls._clean_text(query.q).lower()
        partner_id = int(bound_partner_id) if bound_partner_id is not None else query.partner_id
        if partner_id is None:
            return []

        rows = (
            await db.execute(
                text(
                    """
                    SELECT
                        id,
                        delivery_no AS "deliveryNo",
                        purchase_order_id AS "purchaseOrderId",
                        purchase_order_no AS "purchaseOrderNo",
                        partner_id AS "partnerId",
                        partner_name AS "partnerName",
                        delivery_qty AS "deliveryQty",
                        received_qty AS "receivedQty",
                        return_qty AS "returnQty",
                        GREATEST(
                            COALESCE(delivery_qty, 0)
                            - COALESCE(received_qty, 0)
                            - COALESCE(return_qty, 0),
                            0
                        ) AS "remainingQty",
                        logistics_no AS "logisticsNo",
                        delivery_time AS "deliveryTime",
                        expected_arrival_time AS "expectedArrivalTime",
                        status
                    FROM purchase_supplier_delivery
                    WHERE COALESCE(is_deleted, 0) = 0
                      AND partner_id = :partner_id
                      AND COALESCE(status, '') IN ('shipping', 'partial_received')
                      AND GREATEST(
                            COALESCE(delivery_qty, 0)
                            - COALESCE(received_qty, 0)
                            - COALESCE(return_qty, 0),
                            0
                          ) > 0
                      AND (
                            :keyword = ''
                         OR LOWER(COALESCE(delivery_no, '')) LIKE :keyword_like
                         OR LOWER(COALESCE(purchase_order_no, '')) LIKE :keyword_like
                         OR LOWER(COALESCE(logistics_no, '')) LIKE :keyword_like
                      )
                    ORDER BY delivery_time DESC NULLS LAST, id DESC
                    LIMIT :limit
                    """
                ),
                {
                    'partner_id': partner_id,
                    'keyword': keyword,
                    'keyword_like': f'%{keyword}%',
                    'limit': limit,
                },
            )
        ).mappings().all()
        return [dict(row) for row in rows]

    @classmethod
    async def get_supplier_delivery_detail_services(
        cls, db: AsyncSession, delivery_id: int, bound_partner_id: int | None = None
    ) -> dict[str, Any] | None:
        header = (
            await db.execute(
                text(
                    """
                    SELECT
                        id,
                        delivery_no AS "deliveryNo",
                        purchase_order_id AS "purchaseOrderId",
                        purchase_order_no AS "purchaseOrderNo",
                        partner_id AS "partnerId",
                        partner_name AS "partnerName",
                        delivery_qty AS "deliveryQty",
                        received_qty AS "receivedQty",
                        return_qty AS "returnQty",
                        logistics_no AS "logisticsNo",
                        delivery_time AS "deliveryTime",
                        expected_arrival_time AS "expectedArrivalTime",
                        status,
                        remark
                    FROM purchase_supplier_delivery
                    WHERE id = :delivery_id
                      AND COALESCE(is_deleted, 0) = 0
                    """
                ),
                {'delivery_id': delivery_id},
            )
        ).mappings().first()
        if not header:
            raise ServiceException(message='供应商发货单不存在')
        if bound_partner_id is not None and int(header.get('partnerId') or 0) != int(bound_partner_id):
            raise ServiceException(message='无权查看其他供应商的发货单')

        rows = (
            await db.execute(
                text(
                    """
                    SELECT
                        psdd.id,
                        psdd.delivery_id AS "deliveryId",
                        psdd.delivery_no AS "deliveryNo",
                        psdd.purchase_order_id AS "purchaseOrderId",
                        psdd.purchase_order_no AS "purchaseOrderNo",
                        psdd.purchase_order_detail_id AS "purchaseOrderDetailId",
                        psdd.purchase_order_id AS "orderId",
                        psdd.purchase_order_no AS "orderNo",
                        psdd.purchase_order_detail_id AS "orderDetailId",
                        psdd.material_id AS "materialId",
                        psdd.material_no AS "materialNo",
                        psdd.material_name AS "materialName",
                        psdd.specification,
                        psdd.unit,
                        psdd.mold_no AS "moldNo",
                        psdd.part_no AS "partNo",
                        COALESCE(psdd.part_no, pod.part_name) AS "partName",
                        pod.mold_id AS "moldId",
                        pod.part_id AS "partId",
                        psdd.delivery_qty AS "deliveryQty",
                        psdd.delivery_qty AS "orderQuantity",
                        psdd.received_qty AS "receivedQty",
                        psdd.received_qty AS "receivedQuantity",
                        psdd.return_qty AS "returnQty",
                        GREATEST(
                            COALESCE(psdd.delivery_qty, 0)
                            - COALESCE(psdd.received_qty, 0)
                            - COALESCE(psdd.return_qty, 0),
                            0
                        ) AS "remainingQuantity",
                        pod.unit_price AS "unitPrice",
                        psdd.remark
                    FROM purchase_supplier_delivery_detail psdd
                    LEFT JOIN purchase_order_detail pod ON pod.id = psdd.purchase_order_detail_id
                    WHERE psdd.delivery_id = :delivery_id
                      AND GREATEST(
                            COALESCE(psdd.delivery_qty, 0)
                            - COALESCE(psdd.received_qty, 0)
                            - COALESCE(psdd.return_qty, 0),
                            0
                          ) > 0
                    ORDER BY psdd.id ASC
                    """
                ),
                {'delivery_id': delivery_id},
            )
        ).mappings().all()

        result = dict(header)
        result['detailList'] = [dict(row) for row in rows]
        return result

    @classmethod
    async def get_purchase_inbound_detail_options_services(
        cls, db: AsyncSession, query: MobileMaterialOptionQueryModel, bound_partner_id: int | None = None
    ) -> list[dict[str, Any]]:
        limit = cls._normalize_limit(query.limit, 50, 200)
        keyword = cls._clean_text(query.q).lower()
        partner_id = int(bound_partner_id) if bound_partner_id is not None else query.partner_id
        if partner_id is None:
            return []

        rows = (
            await db.execute(
                text(
                    """
                    WITH inbound_metrics AS (
                        SELECT
                            mid.order_detail_id,
                            COALESCE(
                                SUM(
                                    CASE
                                        WHEN COALESCE(mi.status, 0) = 1
                                         AND COALESCE(mi.is_deleted, 0) != 1
                                        THEN mid.inbound_quantity
                                        ELSE 0
                                    END
                                ),
                                0
                            ) AS received_quantity,
                            COALESCE(
                                SUM(
                                    CASE
                                        WHEN COALESCE(mi.status, 0) != 2
                                         AND COALESCE(mi.is_deleted, 0) != 1
                                        THEN mid.inbound_quantity
                                        ELSE 0
                                    END
                                ),
                                0
                            ) AS occupied_quantity
                        FROM material_inbound_detail mid
                        JOIN material_inbound mi ON mi.id = mid.inbound_id
                        WHERE mid.order_detail_id IS NOT NULL
                        GROUP BY mid.order_detail_id
                    ),
                    direct_metrics AS (
                        SELECT
                            purchase_order_detail_id AS order_detail_id,
                            COALESCE(
                                SUM(
                                    CASE
                                        WHEN status != 'cancelled'
                                         AND COALESCE(is_deleted, 0) != 1
                                        THEN delivery_qty
                                        ELSE 0
                                    END
                                ),
                                0
                            ) AS direct_occupied_quantity
                        FROM purchase_direct_delivery
                        GROUP BY purchase_order_detail_id
                    )
                    SELECT
                        po.id AS "orderId",
                        po.order_no AS "orderNo",
                        po.partner_id AS "partnerId",
                        po.partner_name AS "partnerName",
                        po.mold_id AS "moldId",
                        po.mold_no AS "moldNo",
                        pod.id AS "orderDetailId",
                        pod.material_id AS "materialId",
                        pod.material_no AS "materialNo",
                        pod.material_name AS "materialName",
                        pod.specification,
                        pod.unit,
                        pod.quantity AS "orderQuantity",
                        COALESCE(im.received_quantity, 0) AS "receivedQuantity",
                        COALESCE(im.occupied_quantity, 0) + COALESCE(dm.direct_occupied_quantity, 0) AS "occupiedQuantity",
                        GREATEST(
                            COALESCE(pod.quantity, 0)
                            - COALESCE(im.occupied_quantity, 0)
                            - COALESCE(dm.direct_occupied_quantity, 0),
                            0
                        ) AS "remainingQuantity",
                        pod.unit_price AS "unitPrice",
                        pod.part_id AS "partId",
                        pod.part_name AS "partName"
                    FROM purchase_order_detail pod
                    JOIN purchase_order po ON po.id = pod.order_id
                    LEFT JOIN inbound_metrics im ON im.order_detail_id = pod.id
                    LEFT JOIN direct_metrics dm ON dm.order_detail_id = pod.id
                    WHERE COALESCE(po.is_deleted, 0) = 0
                      AND po.partner_id = :partner_id
                      AND COALESCE(po.status, 0) IN (1, 2, 3)
                      AND GREATEST(
                            COALESCE(pod.quantity, 0)
                            - COALESCE(im.occupied_quantity, 0)
                            - COALESCE(dm.direct_occupied_quantity, 0),
                            0
                          ) > 0
                      AND (
                            :keyword = ''
                         OR LOWER(COALESCE(po.order_no, '')) LIKE :keyword_like
                         OR LOWER(COALESCE(pod.material_no, '')) LIKE :keyword_like
                         OR LOWER(COALESCE(pod.material_name, '')) LIKE :keyword_like
                         OR LOWER(COALESCE(pod.specification, '')) LIKE :keyword_like
                         OR LOWER(COALESCE(po.mold_no, '')) LIKE :keyword_like
                      )
                    ORDER BY po.id DESC, pod.id ASC
                    LIMIT :limit
                    """
                ),
                {
                    'partner_id': partner_id,
                    'keyword': keyword,
                    'keyword_like': f'%{keyword}%',
                    'limit': limit,
                },
            )
        ).mappings().all()
        return [dict(row) for row in rows]

    @classmethod
    async def get_batch_options_services(
        cls, db: AsyncSession, query: MobileBatchOptionQueryModel
    ) -> list[dict[str, Any]]:
        limit = cls._normalize_limit(query.limit, 20, 100)
        keyword = cls._clean_text(query.q).lower()
        warehouse = cls._clean_text(query.warehouse)
        sql_parts = [
            """
                    SELECT
                        id,
                        batch_no AS "batchNo",
                        material_id AS "materialId",
                        material_no AS "materialNo",
                        material_name AS "materialName",
                        specification,
                        unit,
                        remaining_quantity AS "remainingQuantity",
                        unit_price AS "unitPrice",
                        warehouse,
                        inbound_no AS "inboundNo",
                        partner_name AS "partnerName"
                    FROM material_batch
                    WHERE COALESCE(remaining_quantity, 0) > 0
                      AND COALESCE(status, 'available') != 'depleted'
                      AND (:warehouse = '' OR warehouse = :warehouse)
            """
        ]
        params = {
            'warehouse': warehouse,
            'keyword': keyword,
            'keyword_like': f'%{keyword}%',
            'limit': limit,
        }
        if query.material_id is not None:
            sql_parts.append(' AND material_id = :material_id ')
            params['material_id'] = query.material_id
        sql_parts.append(
            """
                      AND (
                            :keyword = ''
                         OR LOWER(batch_no) LIKE :keyword_like
                         OR LOWER(COALESCE(material_no, '')) LIKE :keyword_like
                         OR LOWER(COALESCE(material_name, '')) LIKE :keyword_like
                         OR LOWER(COALESCE(specification, '')) LIKE :keyword_like
                      )
                    ORDER BY updated_at DESC NULLS LAST, id DESC
                    LIMIT :limit
            """
        )
        rows = (
            await db.execute(
                text(''.join(sql_parts)),
                params,
            )
        ).mappings().all()
        return [dict(row) for row in rows]

    @classmethod
    async def get_recent_inbound_list_services(
        cls, db: AsyncSession, query: MobileRecentRecordQueryModel, bound_partner_id: int | None = None
    ) -> list[dict[str, Any]]:
        limit = cls._normalize_limit(query.limit, 10, 50)
        rows = (
            await db.execute(
                text(
                    """
                    SELECT
                        mi.id,
                        mi.inbound_no AS "recordNo",
                        mi.warehouse,
                        mi.total_quantity AS "totalQuantity",
                        mi.total_amount AS "totalAmount",
                        mi.status,
                        mi.inbound_date AS "recordDate",
                        mi.remark,
                        COALESCE(COUNT(mid.id), 0) AS "itemCount",
                        COALESCE(
                            string_agg(
                                COALESCE(mid.material_name, mid.material_no, '-')
                                || ' x'
                                || trim(to_char(COALESCE(mid.inbound_quantity, 0), 'FM999999990.###')),
                                '、'
                                ORDER BY mid.id
                            ),
                            ''
                        ) AS "detailSummary"
                    FROM material_inbound mi
                    LEFT JOIN material_inbound_detail mid ON mid.inbound_id = mi.id
                    WHERE COALESCE(mi.is_deleted, 0) = 0
                      AND (CAST(:partner_id AS BIGINT) IS NULL OR mi.partner_id = CAST(:partner_id AS BIGINT))
                    GROUP BY mi.id
                    ORDER BY mi.inbound_date DESC NULLS LAST, mi.id DESC
                    LIMIT :limit
                    """
                ),
                {'limit': limit, 'partner_id': bound_partner_id},
            )
        ).mappings().all()
        return [dict(row) for row in rows]

    @classmethod
    async def save_mobile_inbound_services(
        cls,
        db: AsyncSession,
        payload: MobileMaterialInboundSaveModel,
        user_id: int | None,
        user_name: str | None,
        bound_partner_id: int | None = None,
        bound_partner_name: str | None = None,
    ) -> dict[str, Any]:
        warehouse = cls._clean_text(payload.warehouse)
        if not warehouse:
            raise ServiceException(message='入库仓库不能为空')
        if not payload.detail_list:
            raise ServiceException(message='请至少选择一条入库明细')

        detail_list: list[MaterialInboundDetailModel] = []
        is_purchase_inbound = any(
            item.order_detail_id is not None or item.supplier_delivery_detail_id is not None
            for item in payload.detail_list
        )
        if bound_partner_id is not None and not is_purchase_inbound:
            raise ServiceException(message='供应商账号只能按采购订单明细提交入库')

        supplier_name = cls._clean_text(bound_partner_name) or cls._clean_text(payload.partner_name)
        partner_id = int(bound_partner_id) if bound_partner_id is not None else payload.partner_id
        requested_by_delivery_detail: dict[int, float] = {}
        for item in payload.detail_list:
            quantity = float(item.inbound_quantity or 0)
            if quantity <= 0:
                raise ServiceException(message='入库数量必须大于 0')
            if item.supplier_delivery_detail_id is not None:
                delivery_detail = await cls._assert_supplier_delivery_detail_access(
                    db,
                    int(item.supplier_delivery_detail_id),
                    bound_partner_id,
                )
                delivery_detail_id = int(delivery_detail.get('id'))
                requested_by_delivery_detail[delivery_detail_id] = (
                    requested_by_delivery_detail.get(delivery_detail_id, 0) + quantity
                )
                available_quantity = float(delivery_detail.get('remainingQuantity') or 0)
                if requested_by_delivery_detail[delivery_detail_id] > available_quantity:
                    material_name = delivery_detail.get('materialName') or delivery_detail.get('materialNo') or delivery_detail_id
                    raise ServiceException(message=f'物料[{material_name}]入库数量不能超过发货单剩余可入库数量{available_quantity:g}')
                detail_list.append(
                    MaterialInboundDetailModel(
                        order_id=delivery_detail.get('orderId'),
                        order_no=delivery_detail.get('orderNo'),
                        order_detail_id=delivery_detail.get('orderDetailId'),
                        supplier_delivery_id=delivery_detail.get('deliveryId'),
                        supplier_delivery_detail_id=delivery_detail_id,
                        inbound_quantity=quantity,
                        qualified_quantity=0,
                        unqualified_quantity=0,
                        unit_price=item.unit_price,
                        total_price=None,
                        inspect_result=0,
                        remark=cls._clean_text(item.remark) or None,
                    )
                )
                continue
            if item.order_detail_id is not None:
                await cls._assert_order_detail_access(db, int(item.order_detail_id), bound_partner_id)
                detail_list.append(
                    MaterialInboundDetailModel(
                        order_id=item.order_id,
                        order_no=cls._clean_text(item.order_no) or None,
                        order_detail_id=int(item.order_detail_id),
                        inbound_quantity=quantity,
                        qualified_quantity=0,
                        unqualified_quantity=0,
                        unit_price=item.unit_price,
                        total_price=None,
                        inspect_result=0,
                        remark=cls._clean_text(item.remark) or None,
                    )
                )
                continue

            if item.material_id is None:
                raise ServiceException(message='入库明细缺少物料或采购订单来源')
            material = await MaterialDao.get_by_id(db, int(item.material_id))
            if not material:
                raise ServiceException(message=f'物料不存在: {item.material_id}')
            if not supplier_name and material.supplier_name:
                supplier_name = material.supplier_name
            unit_price = float(item.unit_price if item.unit_price is not None else (material.unit_price or 0))
            detail_list.append(
                MaterialInboundDetailModel(
                    material_id=int(material.id),
                    material_no=material.material_no,
                    material_name=material.material_name,
                    specification=material.specification,
                    unit=material.unit,
                    order_quantity=quantity,
                    inbound_quantity=quantity,
                    qualified_quantity=0,
                    unqualified_quantity=0,
                    unit_price=unit_price,
                    total_price=round(quantity * unit_price, 2),
                    inspect_result=0,
                    remark=cls._clean_text(item.remark) or None,
                )
            )

        inbound_model = MaterialInboundModel(
            inbound_type=1 if is_purchase_inbound else 3,
            status=0,
            inbound_date=cls._parse_datetime_value(payload.inbound_date),
            warehouse=warehouse,
            partner_id=partner_id,
            partner_name=supplier_name or None,
            inspect_result=0,
            remark=cls._clean_text(payload.remark) or None,
            created_by=user_id,
            detail_list=detail_list,
        )

        await MaterialInboundService.add_material_inbound_services(db, inbound_model)
        return {
            'success': True,
            'id': inbound_model.id,
            'recordNo': inbound_model.inbound_no,
        }

    @classmethod
    async def _assert_order_detail_access(
        cls, db: AsyncSession, order_detail_id: int, bound_partner_id: int | None
    ) -> None:
        if bound_partner_id is None:
            return
        row = (
            await db.execute(
                text(
                    """
                    SELECT po.partner_id
                    FROM purchase_order_detail pod
                    JOIN purchase_order po ON po.id = pod.order_id
                    WHERE pod.id = :order_detail_id
                    """
                ),
                {'order_detail_id': order_detail_id},
            )
        ).mappings().first()
        if not row:
            raise ServiceException(message=f'采购订单明细不存在: {order_detail_id}')
        if int(row.get('partner_id') or 0) != int(bound_partner_id):
            raise ServiceException(message='无权选择其他供应商的采购订单明细')

    @classmethod
    async def _assert_supplier_delivery_detail_access(
        cls, db: AsyncSession, supplier_delivery_detail_id: int, bound_partner_id: int | None
    ) -> dict[str, Any]:
        row = (
            await db.execute(
                text(
                    """
                    SELECT
                        psdd.id,
                        psdd.delivery_id AS "deliveryId",
                        psd.delivery_no AS "deliveryNo",
                        psd.partner_id AS "partnerId",
                        psd.partner_name AS "partnerName",
                        psdd.purchase_order_id AS "orderId",
                        psdd.purchase_order_no AS "orderNo",
                        psdd.purchase_order_detail_id AS "orderDetailId",
                        psdd.material_no AS "materialNo",
                        psdd.material_name AS "materialName",
                        GREATEST(
                            COALESCE(psdd.delivery_qty, 0)
                            - COALESCE(psdd.received_qty, 0)
                            - COALESCE(psdd.return_qty, 0),
                            0
                        ) AS "remainingQuantity"
                    FROM purchase_supplier_delivery_detail psdd
                    JOIN purchase_supplier_delivery psd ON psd.id = psdd.delivery_id
                    WHERE psdd.id = :supplier_delivery_detail_id
                      AND COALESCE(psd.is_deleted, 0) = 0
                      AND COALESCE(psd.status, '') IN ('shipping', 'partial_received')
                    """
                ),
                {'supplier_delivery_detail_id': supplier_delivery_detail_id},
            )
        ).mappings().first()
        if not row:
            raise ServiceException(message=f'供应商发货明细不存在或不可入库: {supplier_delivery_detail_id}')
        if bound_partner_id is not None and int(row.get('partnerId') or 0) != int(bound_partner_id):
            raise ServiceException(message='无权选择其他供应商的发货明细')
        return dict(row)

    @classmethod
    async def get_recent_outbound_list_services(
        cls, db: AsyncSession, query: MobileRecentRecordQueryModel
    ) -> list[dict[str, Any]]:
        await cls._ensure_outbound_tables(db)
        limit = cls._normalize_limit(query.limit, 10, 50)
        rows = (
            await db.execute(
                text(
                    """
                    SELECT
                        mo.id,
                        mo.outbound_no AS "recordNo",
                        mo.warehouse,
                        mo.total_quantity AS "totalQuantity",
                        mo.total_amount AS "totalAmount",
                        mo.status,
                        COALESCE(mo.outbound_date, mo.created_at) AS "recordDate",
                        mo.purpose,
                        mo.remark,
                        COALESCE(COUNT(mod.id), 0) AS "itemCount",
                        COALESCE(
                            string_agg(
                                COALESCE(mod.material_name, mod.material_no, '-')
                                || ' x'
                                || trim(to_char(COALESCE(mod.outbound_quantity, 0), 'FM999999990.###')),
                                '、'
                                ORDER BY mod.id
                            ),
                            ''
                        ) AS "detailSummary"
                    FROM material_outbound mo
                    LEFT JOIN material_outbound_detail mod ON mod.outbound_id = mo.id
                    GROUP BY mo.id
                    ORDER BY COALESCE(mo.outbound_date, mo.created_at) DESC NULLS LAST, mo.id DESC
                    LIMIT :limit
                    """
                ),
                {'limit': limit},
            )
        ).mappings().all()
        return [dict(row) for row in rows]

    @classmethod
    async def save_mobile_outbound_services(
        cls,
        db: AsyncSession,
        payload: MobileMaterialOutboundSaveModel,
        user_id: int | None,
        user_name: str | None,
    ) -> dict[str, Any]:
        from module_admin.service.bom_service import BomService

        await cls._ensure_outbound_tables(db)

        warehouse = cls._clean_text(payload.warehouse)
        if not warehouse:
            raise ServiceException(message='出库仓库不能为空')
        if not payload.detail_list:
            raise ServiceException(message='请至少选择一条出库明细')

        seen_batch_ids: set[int] = set()
        outbound_lines: list[dict[str, Any]] = []
        affected_material_ids: set[int] = set()
        total_quantity = 0.0
        total_amount = 0.0

        for item in payload.detail_list:
            batch_id = int(item.batch_id)
            if batch_id in seen_batch_ids:
                raise ServiceException(message='同一批次请只保留一条明细')
            seen_batch_ids.add(batch_id)

            quantity = float(item.outbound_quantity or 0)
            if quantity <= 0:
                raise ServiceException(message='出库数量必须大于 0')

            batch_row = (
                await db.execute(
                    text(
                        """
                        SELECT
                            id,
                            batch_no,
                            material_id,
                            material_no,
                            material_name,
                            specification,
                            unit,
                            remaining_quantity,
                            unit_price,
                            warehouse,
                            status
                        FROM material_batch
                        WHERE id = :batch_id
                        FOR UPDATE
                        """
                    ),
                    {'batch_id': batch_id},
                )
            ).mappings().first()

            if not batch_row:
                raise ServiceException(message=f'批次不存在: {batch_id}')
            available_quantity = float(batch_row.get('remaining_quantity') or 0)
            if available_quantity <= 0:
                raise ServiceException(message=f'批次库存不足: {batch_row.get("batch_no") or batch_id}')
            if cls._clean_text(batch_row.get('warehouse')) and cls._clean_text(batch_row.get('warehouse')) != warehouse:
                raise ServiceException(message=f'批次[{batch_row.get("batch_no")}]不在所选仓库中')
            if quantity > available_quantity:
                raise ServiceException(message=f'批次[{batch_row.get("batch_no")}]出库数量不能超过可用库存')

            unit_price = float(batch_row.get('unit_price') or 0)
            total_price = round(quantity * unit_price, 2)
            outbound_lines.append(
                {
                    'batch_id': batch_id,
                    'batch_no': batch_row.get('batch_no'),
                    'material_id': batch_row.get('material_id'),
                    'material_no': batch_row.get('material_no'),
                    'material_name': batch_row.get('material_name'),
                    'specification': batch_row.get('specification'),
                    'unit': batch_row.get('unit'),
                    'warehouse': warehouse,
                    'available_quantity': available_quantity,
                    'outbound_quantity': round(quantity, 3),
                    'unit_price': unit_price,
                    'total_price': total_price,
                    'remark': cls._clean_text(item.remark) or None,
                    'new_remaining_quantity': round(available_quantity - quantity, 3),
                }
            )
            if batch_row.get('material_id') is not None:
                affected_material_ids.add(int(batch_row.get('material_id')))
            total_quantity += quantity
            total_amount += total_price

        outbound_no = await cls._generate_outbound_no(db)
        outbound_date = cls._parse_datetime_value(payload.outbound_date)
        header_row = (
            await db.execute(
                text(
                    """
                    INSERT INTO material_outbound
                        (
                            outbound_no,
                            warehouse,
                            total_quantity,
                            total_amount,
                            status,
                            purpose,
                            remark,
                            created_by,
                            created_by_name,
                            outbound_date,
                            created_at
                        )
                    VALUES
                        (
                            :outbound_no,
                            :warehouse,
                            :total_quantity,
                            :total_amount,
                            1,
                            :purpose,
                            :remark,
                            :created_by,
                            :created_by_name,
                            :outbound_date,
                            :created_at
                        )
                    RETURNING id
                    """
                ),
                {
                    'outbound_no': outbound_no,
                    'warehouse': warehouse,
                    'total_quantity': round(total_quantity, 3),
                    'total_amount': round(total_amount, 2),
                    'purpose': cls._clean_text(payload.purpose) or None,
                    'remark': cls._clean_text(payload.remark) or None,
                    'created_by': user_id,
                    'created_by_name': cls._clean_text(user_name) or None,
                    'outbound_date': outbound_date,
                    'created_at': outbound_date,
                },
            )
        ).mappings().first()

        outbound_id = header_row.get('id') if header_row else None
        if outbound_id is None:
            raise ServiceException(message='出库单创建失败')

        for line in outbound_lines:
            await db.execute(
                text(
                    """
                    INSERT INTO material_outbound_detail
                        (
                            outbound_id,
                            outbound_no,
                            batch_id,
                            batch_no,
                            material_id,
                            material_no,
                            material_name,
                            specification,
                            unit,
                            warehouse,
                            available_quantity,
                            outbound_quantity,
                            unit_price,
                            total_price,
                            remark,
                            created_at
                        )
                    VALUES
                        (
                            :outbound_id,
                            :outbound_no,
                            :batch_id,
                            :batch_no,
                            :material_id,
                            :material_no,
                            :material_name,
                            :specification,
                            :unit,
                            :warehouse,
                            :available_quantity,
                            :outbound_quantity,
                            :unit_price,
                            :total_price,
                            :remark,
                            :created_at
                        )
                    """
                ),
                {
                    **line,
                    'outbound_id': outbound_id,
                    'outbound_no': outbound_no,
                    'created_at': outbound_date,
                },
            )
            await db.execute(
                text(
                    """
                    UPDATE material_batch
                    SET remaining_quantity = :remaining_quantity,
                        status = :status,
                        updated_at = now()
                    WHERE id = :batch_id
                    """
                ),
                {
                    'batch_id': line['batch_id'],
                    'remaining_quantity': max(line['new_remaining_quantity'], 0),
                    'status': 'depleted' if line['new_remaining_quantity'] <= 0 else 'available',
                },
            )

        await MaterialInboundService._refresh_material_stock(db, affected_material_ids)
        await BomService.sync_bom_and_mold_material_complete_by_material_ids(
            db,
            affected_material_ids,
            updated_by=user_id,
        )
        await db.commit()

        return {
            'success': True,
            'id': outbound_id,
            'recordNo': outbound_no,
            'totalQuantity': round(total_quantity, 3),
            'totalAmount': round(total_amount, 2),
        }
