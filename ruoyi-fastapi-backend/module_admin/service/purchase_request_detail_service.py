from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_admin.dao.material_dao import MaterialDao
from module_admin.dao.purchase_request_dao import PurchaseRequestDao
from module_admin.dao.purchase_request_detail_dao import PurchaseRequestDetailDao
from module_admin.dao.purchase_request_supplier_decision_dao import PurchaseRequestSupplierDecisionDao
from module_admin.entity.do.material_inbound_detail_do import MaterialInboundDetail
from module_admin.entity.do.material_inbound_do import MaterialInbound
from module_admin.entity.do.purchase_direct_delivery_do import PurchaseDirectDelivery
from module_admin.entity.do.purchase_order_detail_do import PurchaseOrderDetail
from module_admin.entity.do.purchase_request_detail_scrap_decision_do import PurchaseRequestDetailScrapDecision
from module_admin.entity.do.purchase_request_detail_do import PurchaseRequestDetail
from module_admin.entity.vo.purchase_request_detail_vo import (
    DeletePurchaseRequestDetailModel,
    PurchaseRequestDetailModel,
    PurchaseRequestDetailPageQueryModel,
)
from module_admin.service.material_supplier_service import MaterialSupplierService


class PurchaseRequestDetailService:
    """
    Purchase request detail service.
    """

    MATERIAL_CATEGORY_HARDWARE = 'hardware_standard'
    MATERIAL_CATEGORY_STEEL = 'steel_plate'
    MATERIAL_CATEGORY_AUXILIARY = 'auxiliary'
    MATERIAL_CATEGORY_PROJECT = 'project_custom'
    MATERIAL_CATEGORY_OUTSOURCE = 'outsource_supply'
    MATERIAL_CATEGORY_MOLD = 'mold'
    MATERIAL_CATEGORY_TRIAL = 'trial_material'
    MATERIAL_CATEGORY_FIXED_ASSET = 'fixed_asset'
    MATERIAL_CATEGORY_OFFICE_SUPPLY = 'office_supply'
    MATERIAL_CATEGORY_SERVICE = 'service'
    MATERIAL_CATEGORY_MISC = 'misc'
    MATERIAL_CATEGORY_PACKAGING = 'packaging_material'

    @classmethod
    async def get_purchase_request_detail_list_services(
        cls, db: AsyncSession, query_object: PurchaseRequestDetailPageQueryModel, is_page: bool = False
    ) -> PageModel | list[PurchaseRequestDetailModel]:
        return await PurchaseRequestDetailDao.get_purchase_request_detail_list(db, query_object, is_page)

    @classmethod
    async def _fill_request_snapshot(cls, db: AsyncSession, purchase_request_detail: PurchaseRequestDetailModel):
        if not purchase_request_detail.request_id:
            return None
        purchase_request = await PurchaseRequestDao.get_purchase_request_by_id(db, purchase_request_detail.request_id)
        if not purchase_request:
            return None
        purchase_request_detail.request_no = purchase_request.request_no
        return purchase_request

    @staticmethod
    async def _fill_supplier_snapshot_by_material(
        db: AsyncSession, material_id: int | None, supplier_id: int | None, supplier_name: str | None
    ) -> tuple[int | None, str | None]:
        if material_id is None:
            return supplier_id, supplier_name
        if supplier_id is not None and supplier_name:
            return supplier_id, supplier_name
        return await MaterialSupplierService.resolve_supplier_for_material(db, material_id, supplier_id, supplier_name)

    @classmethod
    async def _resolve_supplier_snapshot(
        cls,
        db: AsyncSession,
        *,
        material_id: int | None,
        supplier_id: int | None,
        supplier_name: str | None,
        supplier_source: str | None,
        original_supplier_id: int | None = None,
    ) -> tuple[int | None, str | None, str | None]:
        normalized_source = cls._clean_text(supplier_source).lower() or None
        explicit_supplier = supplier_id is not None
        resolved_supplier_id, resolved_supplier_name = await cls._fill_supplier_snapshot_by_material(
            db, material_id, supplier_id, supplier_name
        )
        if resolved_supplier_id is None:
            return None, None, normalized_source
        if normalized_source:
            return resolved_supplier_id, resolved_supplier_name, normalized_source
        if explicit_supplier:
            if original_supplier_id is not None and int(original_supplier_id) == int(resolved_supplier_id):
                return resolved_supplier_id, resolved_supplier_name, 'manual_assign'
            return resolved_supplier_id, resolved_supplier_name, 'manual_assign'
        return resolved_supplier_id, resolved_supplier_name, 'default_material'

    @staticmethod
    async def _sync_bom_purchase_state(db: AsyncSession, bom_ids: set[int]) -> None:
        valid_bom_ids = {int(bom_id) for bom_id in bom_ids if bom_id is not None}
        if not valid_bom_ids:
            return
        from module_admin.service.purchase_order_service import PurchaseOrderService

        await PurchaseOrderService._sync_bom_purchase_state(db, valid_bom_ids)

    @staticmethod
    def _clean_text(value: str | None) -> str:
        return str(value or '').strip()

    @classmethod
    def _normalize_material_category(cls, raw_value: str | None) -> str | None:
        normalized = cls._clean_text(raw_value)
        if not normalized:
            return None
        lowered = normalized.lower()
        if lowered in {
            cls.MATERIAL_CATEGORY_HARDWARE,
            cls.MATERIAL_CATEGORY_STEEL,
            cls.MATERIAL_CATEGORY_AUXILIARY,
            cls.MATERIAL_CATEGORY_PROJECT,
            cls.MATERIAL_CATEGORY_OUTSOURCE,
            cls.MATERIAL_CATEGORY_MOLD,
            cls.MATERIAL_CATEGORY_TRIAL,
            cls.MATERIAL_CATEGORY_FIXED_ASSET,
            cls.MATERIAL_CATEGORY_OFFICE_SUPPLY,
            cls.MATERIAL_CATEGORY_SERVICE,
            cls.MATERIAL_CATEGORY_MISC,
            cls.MATERIAL_CATEGORY_PACKAGING,
        }:
            return lowered
        if '\u6a21\u5177' in normalized:
            return cls.MATERIAL_CATEGORY_MOLD
        if '\u8bd5\u6a21' in normalized:
            return cls.MATERIAL_CATEGORY_TRIAL
        if '\u56fa\u5b9a\u8d44\u4ea7' in normalized:
            return cls.MATERIAL_CATEGORY_FIXED_ASSET
        if '\u529e\u516c\u7528\u54c1' in normalized:
            return cls.MATERIAL_CATEGORY_OFFICE_SUPPLY
        if '\u670d\u52a1' in normalized:
            return cls.MATERIAL_CATEGORY_SERVICE
        if '\u6742\u9879' in normalized:
            return cls.MATERIAL_CATEGORY_MISC
        if '\u5305\u88c5\u7269\u6599' in normalized or '\u5305\u88c5' in normalized:
            return cls.MATERIAL_CATEGORY_PACKAGING
        if '\u751f\u4ea7\u76f8\u5173' in normalized:
            return cls.MATERIAL_CATEGORY_AUXILIARY
        if '\u4e94\u91d1\u4ef6' in normalized:
            return cls.MATERIAL_CATEGORY_HARDWARE
        if '辅' in normalized or 'aux' in lowered:
            return cls.MATERIAL_CATEGORY_AUXILIARY
        if '钢' in normalized or '板' in normalized or 'steel' in lowered or 'plate' in lowered or '模架' in normalized:
            return cls.MATERIAL_CATEGORY_STEEL
        if '委外' in normalized or 'outsource' in lowered or '直送' in normalized:
            return cls.MATERIAL_CATEGORY_OUTSOURCE
        if '项目' in normalized or '非标' in normalized or 'custom' in lowered or 'project' in lowered:
            return cls.MATERIAL_CATEGORY_PROJECT
        if '五金' in normalized or 'hardware' in lowered or '标准' in normalized:
            return cls.MATERIAL_CATEGORY_HARDWARE
        return cls.MATERIAL_CATEGORY_HARDWARE

    @classmethod
    def _derive_material_category(cls, request_type: int | None, material_id: int | None) -> str:
        if int(request_type or 0) == 3:
            return cls.MATERIAL_CATEGORY_STEEL
        if material_id is None:
            return cls.MATERIAL_CATEGORY_PROJECT
        return cls.MATERIAL_CATEGORY_HARDWARE

    @classmethod
    def _normalize_procurement_strategy(cls, raw_value: str | None) -> str | None:
        normalized = cls._clean_text(raw_value)
        if not normalized:
            return None
        lowered = normalized.lower()
        if lowered in {
            cls.MATERIAL_CATEGORY_HARDWARE,
            cls.MATERIAL_CATEGORY_STEEL,
            cls.MATERIAL_CATEGORY_AUXILIARY,
            cls.MATERIAL_CATEGORY_PROJECT,
            cls.MATERIAL_CATEGORY_OUTSOURCE,
            cls.MATERIAL_CATEGORY_MOLD,
            cls.MATERIAL_CATEGORY_TRIAL,
            cls.MATERIAL_CATEGORY_FIXED_ASSET,
            cls.MATERIAL_CATEGORY_OFFICE_SUPPLY,
            cls.MATERIAL_CATEGORY_SERVICE,
            cls.MATERIAL_CATEGORY_MISC,
            cls.MATERIAL_CATEGORY_PACKAGING,
        }:
            return lowered
        return cls._normalize_material_category(normalized)

    @classmethod
    def _derive_procurement_strategy(cls, material_category: str | None) -> str:
        normalized_category = cls._normalize_material_category(material_category)
        if normalized_category:
            return normalized_category
        return cls.MATERIAL_CATEGORY_HARDWARE

    @classmethod
    async def _resolve_material_category_and_strategy(
        cls,
        db: AsyncSession,
        *,
        material_id: int | None,
        request_type: int | None,
        material_category: str | None,
        procurement_strategy: str | None,
    ) -> tuple[str, str]:
        normalized_category = cls._normalize_material_category(material_category)
        if not normalized_category and material_id is not None:
            material = await MaterialDao.get_by_id(db, int(material_id))
            material_category_value = None
            if material:
                material_category_value = getattr(material, 'material_category', None) or getattr(material, 'category', None)
            normalized_category = cls._normalize_material_category(material_category_value)
        if not normalized_category:
            normalized_category = cls._derive_material_category(request_type, material_id)

        normalized_strategy = cls._normalize_procurement_strategy(procurement_strategy)
        if not normalized_strategy:
            normalized_strategy = cls._derive_procurement_strategy(normalized_category)

        return normalized_category, normalized_strategy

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
            raise ValueError('Purchase request details already generated purchase orders and cannot be deleted or rebuilt')

    @classmethod
    async def assert_requests_are_draft_for_details(cls, db: AsyncSession, purchase_request_detail_ids: list[int]) -> None:
        if not purchase_request_detail_ids:
            return
        detail_list = await PurchaseRequestDetailDao.get_purchase_request_detail_by_ids(db, purchase_request_detail_ids)
        request_ids = {
            int(detail.request_id)
            for detail in detail_list
            if getattr(detail, 'request_id', None) is not None
        }
        for request_id in request_ids:
            purchase_request = await PurchaseRequestDao.get_purchase_request_by_id(db, request_id)
            if not purchase_request:
                continue
            if int(getattr(purchase_request, 'status', 0) or 0) != 0:
                raise ValueError('只有草稿状态的采购申请明细允许删除')

    @classmethod
    async def cleanup_stage4_artifacts_for_details(cls, db: AsyncSession, purchase_request_detail_ids: list[int] | set[int]) -> None:
        normalized_ids = [int(item) for item in purchase_request_detail_ids if item is not None]
        if not normalized_ids:
            return
        await PurchaseRequestSupplierDecisionDao.delete_by_detail_ids(db, normalized_ids)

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
            idle_used_quantity = float(
                await db.scalar(
                    select(func.coalesce(func.sum(PurchaseRequestDetailScrapDecision.used_quantity), 0)).where(
                        PurchaseRequestDetailScrapDecision.request_detail_id == request_detail_id,
                        PurchaseRequestDetailScrapDecision.status == 'used',
                    )
                )
                or 0
            )
            request_quantity = float(purchase_request_detail.quantity or 0)
            if request_quantity > 0 and inbound_quantity >= request_quantity:
                status = 4
            elif inbound_quantity > 0:
                status = 3
            elif request_quantity > 0 and ordered_quantity + idle_used_quantity >= request_quantity:
                status = 2
            elif ordered_quantity > 0 or idle_used_quantity > 0:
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
        purchase_request = await cls._fill_request_snapshot(db, purchase_request_detail)
        request_type = int(getattr(purchase_request, 'request_type', 0) or 0) if purchase_request else None
        material_category, procurement_strategy = await cls._resolve_material_category_and_strategy(
            db,
            material_id=purchase_request_detail.material_id,
            request_type=request_type,
            material_category=purchase_request_detail.material_category,
            procurement_strategy=purchase_request_detail.procurement_strategy,
        )
        purchase_request_detail.material_category = material_category
        purchase_request_detail.procurement_strategy = procurement_strategy

        supplier_id, supplier_name, supplier_source = await cls._resolve_supplier_snapshot(
            db,
            material_id=purchase_request_detail.material_id,
            supplier_id=purchase_request_detail.supplier_id,
            supplier_name=purchase_request_detail.supplier_name,
            supplier_source=purchase_request_detail.supplier_source,
        )
        purchase_request_detail.supplier_id = supplier_id
        purchase_request_detail.supplier_name = supplier_name
        purchase_request_detail.supplier_source = supplier_source
        purchase_request_detail.supplier_confirmed_flag = int(purchase_request_detail.supplier_confirmed_flag or 0)
        if purchase_request_detail.need_supplier_ranking is None:
            purchase_request_detail.need_supplier_ranking = 1
        if not purchase_request_detail.selection_rule_version:
            purchase_request_detail.selection_rule_version = None
        purchase_request_detail.ordered_quantity = purchase_request_detail.ordered_quantity or 0
        purchase_request_detail.inbound_quantity = purchase_request_detail.inbound_quantity or 0
        purchase_request_detail.status = purchase_request_detail.status if purchase_request_detail.status is not None else 0

        await PurchaseRequestDetailDao.add_purchase_request_detail_dao(db, purchase_request_detail)
        await cls._sync_bom_purchase_state(
            db,
            {purchase_request_detail.bom_id} if purchase_request_detail.bom_id is not None else set(),
        )
        await db.commit()

    @classmethod
    async def edit_purchase_request_detail_services(cls, db: AsyncSession, purchase_request_detail: PurchaseRequestDetailModel) -> None:
        original_detail = (
            await PurchaseRequestDetailDao.get_purchase_request_detail_by_id(db, purchase_request_detail.id)
            if purchase_request_detail.id is not None
            else None
        )
        purchase_request = await cls._fill_request_snapshot(db, purchase_request_detail)
        request_type = int(getattr(purchase_request, 'request_type', 0) or 0) if purchase_request else None
        if request_type is None and original_detail and original_detail.request_id is not None:
            original_request = await PurchaseRequestDao.get_purchase_request_by_id(db, int(original_detail.request_id))
            request_type = int(getattr(original_request, 'request_type', 0) or 0) if original_request else None

        purchase_request_detail_dict = purchase_request_detail.model_dump(exclude_unset=True, exclude={'created_at', 'updated_at'})
        effective_material_id = purchase_request_detail_dict.get('material_id')
        if effective_material_id is None and original_detail and original_detail.material_id is not None:
            effective_material_id = int(original_detail.material_id)

        material_category, procurement_strategy = await cls._resolve_material_category_and_strategy(
            db,
            material_id=effective_material_id,
            request_type=request_type,
            material_category=purchase_request_detail_dict.get(
                'material_category',
                getattr(original_detail, 'material_category', None) if original_detail else None,
            ),
            procurement_strategy=purchase_request_detail_dict.get(
                'procurement_strategy',
                getattr(original_detail, 'procurement_strategy', None) if original_detail else None,
            ),
        )
        purchase_request_detail_dict['material_category'] = material_category
        purchase_request_detail_dict['procurement_strategy'] = procurement_strategy

        original_supplier_id = int(original_detail.supplier_id) if original_detail and original_detail.supplier_id is not None else None
        original_supplier_name = original_detail.supplier_name if original_detail else None
        supplier_id, supplier_name, supplier_source = await cls._resolve_supplier_snapshot(
            db,
            material_id=effective_material_id,
            supplier_id=purchase_request_detail_dict.get('supplier_id', original_supplier_id),
            supplier_name=purchase_request_detail_dict.get('supplier_name', original_supplier_name),
            supplier_source=purchase_request_detail_dict.get(
                'supplier_source',
                getattr(original_detail, 'supplier_source', None) if original_detail else None,
            ),
            original_supplier_id=original_supplier_id,
        )
        if purchase_request_detail_dict.get('supplier_id') is None and supplier_id is not None:
            purchase_request_detail_dict['supplier_id'] = int(supplier_id)
        if not purchase_request_detail_dict.get('supplier_name') and supplier_name:
            purchase_request_detail_dict['supplier_name'] = supplier_name
        if purchase_request_detail_dict.get('supplier_source') is None and supplier_source:
            purchase_request_detail_dict['supplier_source'] = supplier_source
        if purchase_request_detail_dict.get('supplier_confirmed_flag') is None and original_detail:
            purchase_request_detail_dict['supplier_confirmed_flag'] = int(getattr(original_detail, 'supplier_confirmed_flag', 0) or 0)
        if purchase_request_detail_dict.get('need_supplier_ranking') is None and original_detail:
            purchase_request_detail_dict['need_supplier_ranking'] = int(getattr(original_detail, 'need_supplier_ranking', 1) or 1)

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
            await cls.assert_requests_are_draft_for_details(db, detail_ids)
            await cls.assert_no_related_order_details(db, detail_ids)
            detail_list = await PurchaseRequestDetailDao.get_purchase_request_detail_by_ids(db, detail_ids)
            bom_ids = {int(detail.bom_id) for detail in detail_list if detail.bom_id is not None}
            await cls.cleanup_stage4_artifacts_for_details(db, detail_ids)
            await PurchaseRequestDetailDao.delete_purchase_request_detail_dao(db, detail_ids)
            await cls._sync_bom_purchase_state(db, bom_ids)
            await db.commit()

    @classmethod
    async def get_purchase_request_detail_detail_services(cls, db: AsyncSession, purchase_request_detail_id: int) -> PurchaseRequestDetail | None:
        return await PurchaseRequestDetailDao.get_purchase_request_detail_by_id(db, purchase_request_detail_id)
