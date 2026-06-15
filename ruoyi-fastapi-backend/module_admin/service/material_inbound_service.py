from datetime import datetime
from decimal import Decimal

from sqlalchemy import delete, func, or_, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_admin.dao.material_dao import MaterialDao
from module_admin.dao.material_batch_dao import MaterialBatchDao
from module_admin.dao.material_inbound_dao import MaterialInboundDao
from module_admin.dao.material_inbound_detail_dao import MaterialInboundDetailDao
from module_admin.dao.mold_dao import MoldDao
from module_admin.dao.partner_dao import PartnerDao
from module_admin.dao.part_dao import PartDao
from module_admin.dao.part_inventory_dao import PartInventoryDao
from module_admin.dao.part_inventory_flow_dao import PartInventoryFlowDao
from module_admin.dao.purchase_order_dao import PurchaseOrderDao
from module_admin.dao.purchase_order_detail_dao import PurchaseOrderDetailDao
from module_admin.dao.purchase_request_detail_dao import PurchaseRequestDetailDao
from module_admin.dao.warehouse_dao import WarehouseDao
from module_admin.entity.do.inbound_allocation_do import InboundAllocation
from module_admin.entity.do.menu_do import SysMenu
from module_admin.entity.do.material_batch_do import MaterialBatch
from module_admin.entity.do.material_inbound_do import MaterialInbound
from module_admin.entity.do.material_inbound_detail_do import MaterialInboundDetail
from module_admin.entity.do.purchase_direct_delivery_do import PurchaseDirectDelivery
from module_admin.entity.do.purchase_order_do import PurchaseOrder
from module_admin.entity.do.purchase_order_detail_do import PurchaseOrderDetail
from module_admin.entity.do.purchase_supplier_delivery_do import PurchaseSupplierDelivery, PurchaseSupplierDeliveryDetail
from module_admin.entity.do.purchase_supplier_return_do import PurchaseSupplierReturn, PurchaseSupplierReturnDetail
from module_admin.entity.do.role_do import SysRole, SysRoleMenu
from module_admin.entity.do.user_do import SysUser, SysUserRole
from module_admin.entity.vo.material_batch_vo import MaterialBatchModel
from module_admin.entity.vo.material_inbound_vo import (
    MaterialInboundModel,
    MaterialInboundPageQueryModel,
    DeleteMaterialInboundModel,
)
from module_admin.entity.vo.material_inbound_detail_vo import MaterialInboundDetailModel
from module_admin.entity.vo.mold_vo import MoldModel
from module_admin.entity.vo.part_inventory_vo import PartInventoryModel
from module_admin.service.message_center_service import MessageCenterService
from module_admin.service.material_service import MaterialService
from module_admin.service.part_inventory_service import PartInventoryService
from module_admin.service.schedule_trigger_event_service import ScheduleTriggerEventService
from module_admin.service.purchase_request_service import PurchaseRequestService
from module_entrust.utils.scheduling_order_ref import extract_scheduling_order_ref


class MaterialInboundService:
    """
    物料入库单服务层
    """
    OPENING_BALANCE_BATCH_PREFIX = 'OPENING'
    DEFAULT_WAREHOUSE = '物料库'
    ASSIGNMENT_STATUS_PENDING = 'pending_allocation'
    ASSIGNMENT_STATUS_PARTIAL = 'partially_allocated'
    ASSIGNMENT_STATUS_FULL = 'fully_allocated'
    ASSIGNMENT_STATUS_AUTO = 'auto_assigned'
    ASSIGNMENT_STATUS_MIXED = 'mixed_assignment'
    PROCESSOR_INBOUND_TARGETS = {'finished', 'semi_finished'}

    ASSIGNMENT_STATUS_LABELS = {
        ASSIGNMENT_STATUS_PENDING: '未分配',
        ASSIGNMENT_STATUS_PARTIAL: '部分分配',
        ASSIGNMENT_STATUS_FULL: '已分配',
        ASSIGNMENT_STATUS_AUTO: '自动归属',
        ASSIGNMENT_STATUS_MIXED: '混合归属',
    }

    @staticmethod
    def _to_decimal(value) -> Decimal:
        if value in (None, ''):
            return Decimal('0')
        if isinstance(value, Decimal):
            return value
        return Decimal(str(value))

    @staticmethod
    def _to_int(value) -> int:
        return int(MaterialInboundService._to_decimal(value))

    @classmethod
    def _normalize_warehouse(cls, value: str | None) -> str:
        return str(value or '').strip() or cls.DEFAULT_WAREHOUSE

    @classmethod
    def _normalize_processor_inbound_target(cls, value: str | None) -> str | None:
        normalized = str(value or '').strip()
        if not normalized:
            return None
        if normalized not in cls.PROCESSOR_INBOUND_TARGETS:
            raise ValueError('加工商入库目标只能是成品或半成品')
        return normalized

    @classmethod
    def _normalize_outsource_scope(cls, value: str | None) -> str | None:
        normalized = str(value or '').strip().lower()
        return normalized if normalized in {'part', 'operation'} else None

    @classmethod
    def _normalize_last_operation_flag(cls, value) -> bool | None:
        if value in (None, ''):
            return None
        if isinstance(value, bool):
            return value
        normalized = str(value).strip().lower()
        if normalized in {'1', 'true', 'yes', 'y', '是'}:
            return True
        if normalized in {'0', 'false', 'no', 'n', '否'}:
            return False
        return None

    @classmethod
    def _processor_detail_expected_target(cls, detail: MaterialInboundDetailModel) -> str | None:
        scope = cls._normalize_outsource_scope(getattr(detail, 'outsource_scope', None))
        if scope == 'part':
            return 'finished'
        if scope != 'operation':
            return None
        is_last_operation = cls._normalize_last_operation_flag(getattr(detail, 'is_last_operation', None))
        if is_last_operation is None:
            raise ValueError('工序委外必须标识是否最后一道工序')
        return 'finished' if is_last_operation else 'semi_finished'

    @classmethod
    def _infer_processor_target_from_details(cls, detail_list: list[MaterialInboundDetailModel] | None) -> str | None:
        targets = {
            target
            for detail in detail_list or []
            if (target := cls._processor_detail_expected_target(detail))
        }
        if len(targets) != 1:
            return None
        return next(iter(targets))

    @classmethod
    def _validate_processor_target_against_details(
        cls,
        material_inbound: MaterialInboundModel,
        processor_inbound_target: str | None,
    ) -> None:
        if int(material_inbound.inbound_type or 0) != 3:
            return
        expected_targets = [
            target
            for detail in material_inbound.detail_list or []
            if (target := cls._processor_detail_expected_target(detail))
        ]
        targets = set(expected_targets)
        if len(targets) > 1:
            raise ValueError('同一张加工商入库单不能同时包含成品入库和半成品入库明细')
        if not processor_inbound_target or not targets:
            return
        expected_target = next(iter(targets))
        if processor_inbound_target == expected_target:
            return
        if expected_target == 'finished':
            raise ValueError('最后一道工序或零件委外回厂必须选择成品入库')
        raise ValueError('非最后一道工序委外回厂必须选择半成品入库')

    @classmethod
    def _format_identity_segment(cls, value) -> str:
        if value in (None, ''):
            return '-'
        decimal_value = value if isinstance(value, Decimal) else cls._to_decimal(value)
        text = format(decimal_value, 'f')
        if '.' in text:
            text = text.rstrip('0').rstrip('.')
        return text or '0'

    @classmethod
    def _build_inventory_identity_key(
        cls,
        *,
        material_no: str | None,
        scope_type: str | None,
        shared_group_code: str | None,
        board_part_code: str | None,
        length,
        width,
        height,
    ) -> str:
        return MaterialService.build_inventory_identity_key(
            mold_no=None,
            board_part_code=board_part_code,
            material_token=material_no,
            scope_type=scope_type,
            shared_group_code=shared_group_code,
            length=length,
            width=width,
            height=height,
            specification=None,
        )

    @classmethod
    def build_detail_identity_payload(cls, detail, material_token: str | None = None) -> dict:
        material_token = (
            material_token
            or getattr(detail, 'material_mark', None)
            or getattr(detail, 'material_no', None)
            or getattr(detail, 'material_name', None)
        )
        identity_key = MaterialService.build_inventory_identity_key(
            mold_no=getattr(detail, 'mold_no', None),
            board_part_code=getattr(detail, 'board_part_code', None),
            material_token=material_token,
            scope_type=getattr(detail, 'scope_type', None),
            shared_group_code=getattr(detail, 'shared_group_code', None),
            length=getattr(detail, 'length', None),
            width=getattr(detail, 'width', None),
            height=getattr(detail, 'height', None),
            specification=getattr(detail, 'specification', None),
        )
        return {
            'material_token': str(material_token or '').strip(),
            'inventory_identity_key': identity_key,
        }

    @classmethod
    async def _load_purchase_notice_recipient_ids(cls, db: AsyncSession) -> list[int]:
        role_keys = {
            'purchase_user',
            'purchase_staff',
            'purchaser',
            'purchase_manager',
            'purchase_supervisor',
            'admin',
        }
        rows = (
            await db.execute(
                select(SysUser.user_id)
                .select_from(SysUser)
                .outerjoin(SysUserRole, SysUserRole.user_id == SysUser.user_id)
                .outerjoin(
                    SysRole,
                    (SysRole.role_id == SysUserRole.role_id)
                    & (SysRole.status == '0')
                    & (SysRole.del_flag == '0'),
                )
                .where(
                    SysUser.del_flag == '0',
                    SysUser.status == '0',
                    (SysRole.role_key.in_(role_keys)) | (SysUser.user_id == 1),
                )
                .distinct()
            )
        ).scalars().all()
        return sorted({int(user_id) for user_id in rows if user_id is not None})

    @staticmethod
    def _format_quantity(value) -> str:
        decimal_value = MaterialInboundService._to_decimal(value)
        text = format(decimal_value, 'f')
        if '.' in text:
            text = text.rstrip('0').rstrip('.')
        return text or '0'

    @classmethod
    def _resolve_detail_effective_quantity(cls, detail: MaterialInboundDetailModel | MaterialInboundDetail) -> Decimal:
        qualified_quantity = cls._to_decimal(getattr(detail, 'qualified_quantity', None))
        inbound_quantity = cls._to_decimal(getattr(detail, 'inbound_quantity', None))
        return qualified_quantity if qualified_quantity > 0 else inbound_quantity

    @classmethod
    def _resolve_assignment_values(
        cls,
        ownership_mode: str | None,
        inbound_quantity: Decimal,
        allocated_quantity: Decimal,
        *,
        material_category: str | None = None,
    ) -> tuple[Decimal, Decimal, str]:
        normalized_mode = MaterialService.normalize_ownership_mode(
            ownership_mode,
            material_category=material_category,
        )
        if inbound_quantity <= 0:
            return Decimal('0'), Decimal('0'), cls.ASSIGNMENT_STATUS_PENDING
        if normalized_mode == MaterialService.OWNERSHIP_MODE_DIRECT_ASSIGN:
            return inbound_quantity, Decimal('0'), cls.ASSIGNMENT_STATUS_AUTO

        assigned_quantity = min(max(allocated_quantity, Decimal('0')), inbound_quantity)
        unassigned_quantity = max(inbound_quantity - assigned_quantity, Decimal('0'))
        if assigned_quantity <= 0:
            return Decimal('0'), inbound_quantity, cls.ASSIGNMENT_STATUS_PENDING
        if unassigned_quantity > 0:
            return assigned_quantity, unassigned_quantity, cls.ASSIGNMENT_STATUS_PARTIAL
        return assigned_quantity, Decimal('0'), cls.ASSIGNMENT_STATUS_FULL

    @classmethod
    def label_assignment_status(cls, status: str | None) -> str:
        normalized = str(status or '').strip()
        return cls.ASSIGNMENT_STATUS_LABELS.get(normalized, normalized or '-')

    @staticmethod
    def _is_material_complete(value) -> bool:
        try:
            return int(value or 0) == 1
        except (TypeError, ValueError):
            return False

    @classmethod
    async def _get_mold_material_complete_map(cls, db: AsyncSession, mold_ids: set[int] | list[int]) -> dict[int, bool]:
        valid_mold_ids = sorted({int(mold_id) for mold_id in mold_ids if mold_id is not None})
        if not valid_mold_ids:
            return {}
        molds = await MoldDao.get_mold_list_by_ids(db, valid_mold_ids)
        return {int(mold.id): cls._is_material_complete(mold.material_complete) for mold in molds if mold.id is not None}

    @classmethod
    async def _create_material_complete_events(
        cls,
        db: AsyncSession,
        mold_ids: set[int] | list[int],
        before_complete_map: dict[int, bool],
        inbound: MaterialInbound,
        user_id: int | None = None,
    ) -> None:
        valid_mold_ids = sorted({int(mold_id) for mold_id in mold_ids if mold_id is not None})
        if not valid_mold_ids:
            return
        molds = await MoldDao.get_mold_list_by_ids(db, valid_mold_ids)
        for mold in molds:
            if mold.id is None:
                continue
            mold_id = int(mold.id)
            was_complete = before_complete_map.get(mold_id, False)
            is_complete = cls._is_material_complete(mold.material_complete)
            if was_complete or not is_complete:
                continue
            await ScheduleTriggerEventService.create_event_services(
                db,
                event_type='material.complete',
                mold_id=mold_id,
                mold_no=mold.mold_no,
                mold_name=mold.mold_name,
                source_type='material_inbound',
                source_id=int(inbound.id) if inbound.id is not None else None,
                source_no=inbound.inbound_no,
                remark=f'入库单 {inbound.inbound_no} 确认后，模具 {mold.mold_no or mold_id} 物料齐套，可进入排产候选。',
                created_by=user_id,
            )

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
    async def _validate_inbound_business_rules(db: AsyncSession, material_inbound: MaterialInboundModel) -> None:
        inbound_type = int(material_inbound.inbound_type or 1)
        if inbound_type != 1:
            return
        detail_list = material_inbound.detail_list or []
        if not detail_list and material_inbound.id is not None:
            existing_detail_list = await MaterialInboundDetailDao.get_material_inbound_detail_list_by_inbound_id(
                db, int(material_inbound.id)
            )
            detail_list = [MaterialInboundDetailModel.model_validate(item, from_attributes=True) for item in existing_detail_list]
        if not detail_list:
            raise ValueError('采购入库至少需要一条关联采购订单明细的入库记录')

        order_detail_ids: list[int] = []
        detail_entries_by_order_detail: dict[int, list[MaterialInboundDetailModel]] = {}
        for detail in detail_list:
            if detail.order_detail_id is None:
                raise ValueError('采购入库明细必须关联采购订单明细')
            order_detail_id = int(detail.order_detail_id)
            order_detail_ids.append(order_detail_id)
            detail_entries_by_order_detail.setdefault(order_detail_id, []).append(detail)

        unique_order_detail_ids = sorted({detail_id for detail_id in order_detail_ids if detail_id > 0})
        if not unique_order_detail_ids:
            raise ValueError('采购入库明细必须关联采购订单明细')

        order_detail_cache: dict[int, object] = {}
        order_cache: dict[int, dict] = {}
        unique_order_ids: set[int] = set()
        unique_partner_ids: set[int] = set()
        partner_name_by_id: dict[int, str | None] = {}

        for order_detail_id in unique_order_detail_ids:
            purchase_order_detail = order_detail_cache.get(order_detail_id)
            if purchase_order_detail is None:
                purchase_order_detail = await PurchaseOrderDetailDao.get_purchase_order_detail_by_id(db, order_detail_id)
                if purchase_order_detail is None:
                    raise ValueError(f'采购订单明细不存在: {order_detail_id}')
                order_detail_cache[order_detail_id] = purchase_order_detail

            if purchase_order_detail.order_id is None:
                raise ValueError(f'采购订单明细缺少订单头关联: {order_detail_id}')

            order_id = int(purchase_order_detail.order_id)
            unique_order_ids.add(order_id)
            purchase_order = order_cache.get(order_id)
            if purchase_order is None:
                purchase_order = await PurchaseOrderDao.get_purchase_order_by_id(db, order_id)
                if not purchase_order:
                    raise ValueError(f'关联采购订单不存在: {order_id}')
                order_cache[order_id] = purchase_order

            purchase_order_status = int(purchase_order.get('status') or 0)
            if purchase_order_status not in (1, 2, 3):
                raise ValueError(f'采购订单[{purchase_order.get("order_no") or order_id}]状态不支持入库')

            partner_id = purchase_order.get('partner_id')
            if partner_id is None:
                raise ValueError(f'采购订单[{purchase_order.get("order_no") or order_id}]缺少供应商信息')
            partner_id = int(partner_id)
            unique_partner_ids.add(partner_id)
            partner_name_by_id[partner_id] = purchase_order.get('partner_name')
            resolved_order_no = getattr(purchase_order_detail, 'order_no', None) or purchase_order.get('order_no')
            for detail_entry in detail_entries_by_order_detail.get(order_detail_id, []):
                if detail_entry.order_id is not None and int(detail_entry.order_id) != order_id:
                    raise ValueError(f'入库明细订单ID与来源订单明细不一致: {order_detail_id}')
                detail_entry.order_id = order_id
                if resolved_order_no:
                    detail_entry.order_no = resolved_order_no

        if len(unique_partner_ids) != 1:
            raise ValueError('同一张入库申请单仅允许关联同一供应商的采购订单明细')

        resolved_partner_id = next(iter(unique_partner_ids))
        if material_inbound.partner_id is not None and int(material_inbound.partner_id) != resolved_partner_id:
            raise ValueError('入库单供应商与采购订单供应商不一致')
        material_inbound.partner_id = resolved_partner_id
        material_inbound.partner_name = partner_name_by_id.get(resolved_partner_id)

        if len(unique_order_ids) == 1:
            resolved_order_id = next(iter(unique_order_ids))
            resolved_order = order_cache.get(resolved_order_id)
            material_inbound.order_id = resolved_order_id
            material_inbound.order_no = resolved_order.get('order_no') if resolved_order else material_inbound.order_no
        else:
            # 多采购订单合单时，单头 order_id/order_no 仅作为可选展示字段，不再强绑定。
            material_inbound.order_id = None
            material_inbound.order_no = None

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

    @classmethod
    async def _resolve_processor_inbound_target(
        cls, db: AsyncSession, material_inbound: MaterialInboundModel
    ) -> str | None:
        if int(material_inbound.inbound_type or 0) != 3:
            return None
        target = cls._normalize_processor_inbound_target(material_inbound.processor_inbound_target)
        if target:
            return target
        warehouse_name = str(material_inbound.warehouse or '').strip()
        if not warehouse_name:
            return None
        warehouse = await WarehouseDao.get_by_name(db, warehouse_name)
        default_inventory_type = str(getattr(warehouse, 'default_inventory_type', '') or '').strip() if warehouse else ''
        return default_inventory_type if default_inventory_type in cls.PROCESSOR_INBOUND_TARGETS else None

    @classmethod
    async def _resolve_processor_part_warehouse(cls, db: AsyncSession, inventory_type: str, warehouse_name: str | None):
        warehouse = await WarehouseDao.get_by_name(db, str(warehouse_name or '').strip()) if warehouse_name else None
        if warehouse is not None:
            default_inventory_type = str(getattr(warehouse, 'default_inventory_type', '') or '').strip()
            if default_inventory_type and default_inventory_type != inventory_type:
                raise ValueError('加工商入库仓库与入库类型不一致')
        return await PartInventoryService._resolve_part_warehouse(
            db,
            inventory_type,
            int(warehouse.id) if warehouse is not None else None,
        )

    @classmethod
    async def _sync_processor_finished_part_inventory(
        cls,
        db: AsyncSession,
        material_inbound: MaterialInboundModel,
        user_id: int | None = None,
    ) -> list[dict]:
        warehouse = await cls._resolve_processor_part_warehouse(db, 'finished', material_inbound.warehouse)
        callback_tasks: list[dict] = []
        for detail in material_inbound.detail_list or []:
            quantity = cls._to_decimal(detail.qualified_quantity)
            if quantity <= 0:
                quantity = cls._to_decimal(detail.inbound_quantity)
            if quantity <= 0:
                raise ValueError('成品入库数量必须大于0')

            part_no = str(detail.board_part_code or detail.material_no or '').strip()
            part_name = str(detail.part_name or detail.board_part_name or detail.material_name or '').strip()
            if not part_no:
                raise ValueError('成品入库明细缺少零件编号')
            if not part_name:
                raise ValueError('成品入库明细缺少零件名称')

            part_inventory = PartInventoryModel(
                inventory_no=await PartInventoryService.generate_inventory_no(db),
                inventory_type='finished',
                warehouse_id=int(warehouse.id),
                warehouse_no=warehouse.warehouse_no,
                warehouse_name=warehouse.warehouse_name,
                mold_id=detail.mold_id,
                mold_no=detail.mold_no,
                part_id=detail.part_id,
                part_no=part_no,
                part_name=part_name,
                quantity=float(quantity),
                unit=detail.unit or '件',
                completed_operation_text='全部工序完成',
                delivery_no=detail.batch_no or material_inbound.order_no or material_inbound.inbound_no,
                source_type='outsource',
                source_no=material_inbound.inbound_no,
                source_system='management-system',
                source_order_id=material_inbound.id,
                source_order_no=material_inbound.order_no or material_inbound.inbound_no,
                callback_ref=f'material_inbound:{material_inbound.id}:{detail.id or detail.batch_no}',
                batch_no=detail.batch_no,
                status='qualified',
                quality_status='qualified',
                inventory_status='available',
                remark=detail.remark or material_inbound.remark,
                created_by=user_id,
                created_at=datetime.now(),
            )
            PartInventoryService._normalize_part_inventory(part_inventory, is_create=True)
            row = await PartInventoryDao.add_part_inventory_dao(db, part_inventory)
            flow = await PartInventoryService._add_flow(
                db,
                {
                    'flow_type': 'inbound',
                    'business_type': 'finished_inbound',
                    'source_event_key': f'material_inbound_finished:{material_inbound.id}:{detail.id or detail.batch_no}',
                    'inventory_type': 'finished',
                    'inventory_id': row.id,
                    'inventory_no': row.inventory_no,
                    'target_inventory_type': 'finished',
                    'target_inventory_id': row.id,
                    'target_inventory_no': row.inventory_no,
                    'target_warehouse_id': warehouse.id,
                    'target_warehouse_no': warehouse.warehouse_no,
                    'target_warehouse_name': warehouse.warehouse_name,
                    'mold_id': detail.mold_id,
                    'mold_no': detail.mold_no,
                    'part_id': detail.part_id,
                    'part_no': part_no,
                    'part_name': part_name,
                    'quantity': quantity,
                    'after_quantity': quantity,
                    'source_system': 'management-system',
                    'source_order_id': material_inbound.id,
                    'source_order_no': material_inbound.order_no or material_inbound.inbound_no,
                    'callback_ref': part_inventory.callback_ref,
                    'created_by': user_id,
                },
            )
            if (
                cls._normalize_outsource_scope(detail.outsource_scope) == 'operation'
                and detail.outsource_order_id is not None
            ):
                order_context = await cls._processor_outsource_order_context(db, int(detail.outsource_order_id))
                callback_tasks.append(
                    {
                        'flow_id': flow.id,
                        'path': '/scheduling/api/outsource/finished-inbound/',
                        'payload': {
                            **cls._processor_outsource_callback_identity(
                                int(detail.outsource_order_id),
                                order_context,
                            ),
                            'inventoryId': row.id,
                            'inventoryNo': row.inventory_no,
                            'inventoryType': 'finished',
                            'quantity': float(quantity),
                            'flowNo': flow.flow_no,
                            'eventTime': datetime.now().isoformat(),
                        },
                    }
                )
        return callback_tasks

    @classmethod
    async def _processor_outsource_order_context(cls, db: AsyncSession, outsource_order_id: int | None) -> dict:
        if outsource_order_id is None:
            return {}
        row = (
            await db.execute(
                text(
                    """
                    SELECT id, order_no, source_no, quantity
                    FROM outsource_order
                    WHERE id = :outsource_order_id
                      AND COALESCE(is_deleted, 0) = 0
                    LIMIT 1
                    """
                ),
                {'outsource_order_id': int(outsource_order_id)},
            )
        ).mappings().first()
        return dict(row) if row else {}

    @classmethod
    async def _processor_outsource_expected_quantity(cls, db: AsyncSession, outsource_order_id: int | None) -> Decimal | None:
        if outsource_order_id is None:
            return None
        row = await cls._processor_outsource_order_context(db, int(outsource_order_id))
        if not row:
            return None
        quantity = cls._to_decimal(row.get('quantity'))
        return quantity if quantity > 0 else None

    @classmethod
    def _processor_outsource_callback_identity(cls, outsource_order_id: int, order_context: dict | None) -> dict:
        order_context = order_context or {}
        payload = {'outsourceOrderId': int(outsource_order_id)}
        order_no = str(order_context.get('order_no') or '').strip()
        source_no = str(order_context.get('source_no') or '').strip()
        if order_no:
            payload['outsourceOrderNo'] = order_no
        if source_no:
            payload['sourceOrderNo'] = source_no
        return payload

    @classmethod
    async def _load_scheduling_notice_recipients(cls, db: AsyncSession) -> list[int]:
        planner_role_keys = {
            'entrust_production_user',
            'production_planner',
            'planner',
            'scheduling_planner',
        }
        rows = (
            await db.execute(
                select(SysUser.user_id)
                .select_from(SysUser)
                .join(SysUserRole, SysUserRole.user_id == SysUser.user_id)
                .join(SysRole, SysRole.role_id == SysUserRole.role_id)
                .outerjoin(SysRoleMenu, SysRoleMenu.role_id == SysRole.role_id)
                .outerjoin(SysMenu, SysMenu.menu_id == SysRoleMenu.menu_id)
                .where(
                    SysUser.status == '0',
                    SysUser.del_flag == '0',
                    SysRole.status == '0',
                    SysRole.del_flag == '0',
                    or_(
                        SysRole.role_key.in_(planner_role_keys),
                        SysRole.role_name.like('%排产%'),
                        SysMenu.perms == 'scheduling:order:list',
                    ),
                )
                .distinct()
            )
        ).scalars().all()
        return [int(item) for item in rows if item]

    @classmethod
    async def _load_operator_name(cls, db: AsyncSession, operator_id: int | None) -> str:
        if operator_id is None:
            return 'system'
        operator = (
            await db.execute(
                select(SysUser.nick_name, SysUser.user_name).where(SysUser.user_id == int(operator_id))
            )
        ).first()
        if not operator:
            return str(operator_id)
        return operator.nick_name or operator.user_name or str(operator_id)

    @classmethod
    async def _notify_processor_semi_finished_waiting_schedule(
        cls,
        db: AsyncSession,
        *,
        material_inbound: MaterialInboundModel,
        detail: MaterialInboundDetailModel,
        inventory_row,
        flow,
        quantity: Decimal,
        user_id: int | None,
    ) -> None:
        if cls._normalize_outsource_scope(detail.outsource_scope) != 'operation':
            return
        if cls._normalize_last_operation_flag(detail.is_last_operation) is not False:
            return
        recipient_ids = await cls._load_scheduling_notice_recipients(db)
        if not recipient_ids:
            return

        order_context = await cls._processor_outsource_order_context(db, detail.outsource_order_id)
        scheduling_order_ref = extract_scheduling_order_ref(
            order_context.get('source_no')
            or order_context.get('order_no')
            or detail.order_no
            or material_inbound.order_no
            or material_inbound.inbound_no
        )
        operator_name = await cls._load_operator_name(db, user_id)
        route_query = {
            'from': 'semiFinishedInbound',
            'order': scheduling_order_ref,
            'mold': detail.mold_no or '',
            'part': detail.board_part_code or detail.material_no or getattr(detail, 'part_no', None) or '',
            'autoRun': '1',
            'inboundId': str(material_inbound.id or ''),
            'inboundNo': material_inbound.inbound_no or '',
            'inboundDetailId': str(detail.id or ''),
            'inventoryId': str(getattr(inventory_row, 'id', '') or ''),
            'flowId': str(getattr(flow, 'id', '') or ''),
            't': datetime.now().strftime('%Y%m%d%H%M%S'),
        }
        if detail.mold_id:
            route_query['moldId'] = str(detail.mold_id)

        part_no = detail.board_part_code or detail.material_no or getattr(detail, 'part_no', None) or '-'
        content = (
            f'半成品已入库，等待排产。入库单 {material_inbound.inbound_no or "-"}，'
            f'模具 {detail.mold_no or "-"}，零件 {part_no}，'
            f'已完成工序 {detail.operation_name or "-"}，本次入库 {quantity:g} {detail.unit or "件"}。'
        )
        await MessageCenterService.create_targeted_business_notice(
            db,
            title=f'半成品已入库，等待排产-{material_inbound.inbound_no or part_no}',
            content=content,
            module_name='排产管理',
            business_type='semi_finished_inbound_waiting_schedule',
            business_id=int(getattr(inventory_row, 'id', None) or detail.id or material_inbound.id or 0),
            business_no=scheduling_order_ref or material_inbound.inbound_no,
            operator_name=operator_name,
            operation_type='semi_finished_inbound',
            operation_type_label='半成品入库',
            operation_status='waiting_schedule',
            operation_status_label='等待排产',
            recipient_user_ids=recipient_ids,
            message_type='business',
            action_code='run_order_aps',
            route_path='/scheduling/planning/order',
            route_query=route_query,
        )

    @classmethod
    async def _send_purchase_inbound_notice(
        cls,
        db: AsyncSession,
        material_inbound: MaterialInbound,
        inbound_model: MaterialInboundModel,
        operator_name: str,
    ) -> None:
        delivery_ids = sorted(
            {
                int(detail.supplier_delivery_id)
                for detail in inbound_model.detail_list or []
                if getattr(detail, 'supplier_delivery_id', None) is not None
            }
        )
        if not delivery_ids:
            return
        recipient_ids = await cls._load_purchase_notice_recipient_ids(db)
        if not recipient_ids:
            return

        delivery_rows = (
            await db.execute(select(PurchaseSupplierDelivery).where(PurchaseSupplierDelivery.id.in_(delivery_ids)))
        ).scalars().all()
        delivery_by_id = {
            int(delivery.id): delivery
            for delivery in delivery_rows
            if getattr(delivery, 'id', None) is not None
        }
        qty_by_delivery_id: dict[int, Decimal] = {}
        for detail in inbound_model.detail_list or []:
            delivery_id = getattr(detail, 'supplier_delivery_id', None)
            if delivery_id is None:
                continue
            qty = cls._resolve_detail_effective_quantity(detail)
            qty_by_delivery_id[int(delivery_id)] = qty_by_delivery_id.get(int(delivery_id), Decimal('0')) + qty

        for delivery_id in delivery_ids:
            delivery = delivery_by_id.get(delivery_id)
            if delivery is None:
                continue
            inbound_qty = qty_by_delivery_id.get(delivery_id, Decimal('0'))
            delivery_no = getattr(delivery, 'delivery_no', None) or '-'
            order_no = getattr(delivery, 'purchase_order_no', None) or material_inbound.order_no or '-'
            await MessageCenterService.create_targeted_business_notice(
                db,
                title=f'采购到货通知-{material_inbound.inbound_no or delivery_no}',
                content=(
                    f'仓库已确认供应商发货单 {delivery_no} 到货入库，'
                    f'采购单 {order_no}，入库单 {material_inbound.inbound_no or "-"}，'
                    f'入库数量 {cls._format_quantity(inbound_qty)}。'
                ),
                module_name='采购到货通知',
                business_type='purchase_arrival_notice',
                business_id=delivery_id,
                business_no=delivery_no,
                operator_name=operator_name,
                operation_type='warehouse_inbound',
                operation_type_label='仓库入库',
                operation_status='received',
                operation_status_label='已到货',
                recipient_user_ids=recipient_ids,
                message_type='business',
                action_label='查看通知',
                route_path='/purchase/arrival-confirm/index',
                route_query={
                    'deliveryId': str(delivery_id),
                    'deliveryNo': delivery_no,
                    'autoOpen': '1',
                    'from': 'message',
                },
            )

    @classmethod
    async def _send_entrust_inbound_notice(
        cls,
        db: AsyncSession,
        material_inbound: MaterialInbound,
        inbound_model: MaterialInboundModel,
        operator_name: str,
    ) -> None:
        shipment_ids = sorted(
            {
                int(detail.processor_delivery_id)
                for detail in inbound_model.detail_list or []
                if getattr(detail, 'processor_delivery_id', None) is not None
            }
        )
        if not shipment_ids:
            return
        recipient_ids = await cls._load_purchase_notice_recipient_ids(db)
        if not recipient_ids:
            return

        from module_entrust.entity.do.entrust_do import EntrustProductShipment

        shipment_rows = (
            await db.execute(select(EntrustProductShipment).where(EntrustProductShipment.id.in_(shipment_ids)))
        ).scalars().all()
        shipment_by_id = {
            int(shipment.id): shipment
            for shipment in shipment_rows
            if getattr(shipment, 'id', None) is not None
        }
        qty_by_shipment_id: dict[int, Decimal] = {}
        for detail in inbound_model.detail_list or []:
            shipment_id = getattr(detail, 'processor_delivery_id', None)
            if shipment_id is None:
                continue
            qty = cls._resolve_detail_effective_quantity(detail)
            qty_by_shipment_id[int(shipment_id)] = qty_by_shipment_id.get(int(shipment_id), Decimal('0')) + qty

        for shipment_id in shipment_ids:
            shipment = shipment_by_id.get(shipment_id)
            if shipment is None:
                continue
            inbound_qty = qty_by_shipment_id.get(shipment_id, Decimal('0'))
            shipment_no = getattr(shipment, 'shipment_no', None) or '-'
            order_no = getattr(shipment, 'order_no', None) or material_inbound.order_no or '-'
            await MessageCenterService.create_targeted_business_notice(
                db,
                title=f'委外到货通知-{material_inbound.inbound_no or shipment_no}',
                content=(
                    f'仓库已确认委外发货单 {shipment_no} 回厂入库，'
                    f'委外工单 {order_no}，入库单 {material_inbound.inbound_no or "-"}，'
                    f'入库数量 {cls._format_quantity(inbound_qty)}。'
                ),
                module_name='委外到货通知',
                business_type='entrust_arrival_notice',
                business_id=shipment_id,
                business_no=shipment_no,
                operator_name=operator_name,
                operation_type='warehouse_inbound',
                operation_type_label='仓库入库',
                operation_status='received',
                operation_status_label='已到货',
                recipient_user_ids=recipient_ids,
                message_type='business',
                action_label='查看通知',
                route_path='/entrust/arrivalConfirm/index',
                route_query={
                    'shipmentId': str(shipment_id),
                    'shipmentNo': shipment_no,
                    'autoOpen': '1',
                    'from': 'message',
                },
            )

    @classmethod
    async def _send_processor_callback_tasks(cls, db: AsyncSession, callback_tasks: list[dict] | None) -> None:
        for task in callback_tasks or []:
            flow_id = task.get('flow_id')
            if flow_id is None:
                continue
            flow = await PartInventoryFlowDao.get_by_id(db, int(flow_id))
            if not flow:
                continue
            await PartInventoryService._send_flow_callback(
                db,
                flow,
                str(task.get('path') or ''),
                task.get('payload') or {},
            )

    @classmethod
    async def _sync_entrust_product_shipment_from_material_inbound(
        cls,
        db: AsyncSession,
        material_inbound: MaterialInboundModel,
        operator_id: int | None = None,
    ) -> None:
        """仓储确认入库后，回写委外成品发货明细入库量并重算工单阶段。"""
        from module_entrust.entity.do.entrust_do import (
            EntrustOutsourceOrder,
            EntrustProductShipment,
            EntrustProductShipmentLine,
        )
        from module_entrust.service.entrust_arrival_confirm_service import EntrustArrivalConfirmService
        from module_entrust.service.operation_log_service import OperationLogService
        from module_entrust.service.order_fulfillment_service import OrderFulfillmentService

        linked_details = [
            detail
            for detail in (material_inbound.detail_list or [])
            if getattr(detail, 'processor_delivery_id', None) and getattr(detail, 'processor_delivery_detail_id', None)
        ]
        if not linked_details:
            return

        now = datetime.now()
        touched_shipment_ids: set[int] = set()
        orders_by_id: dict[int, EntrustOutsourceOrder] = {}

        for detail in linked_details:
            shipment_id = int(detail.processor_delivery_id)
            line_id = int(detail.processor_delivery_detail_id)
            inbound_qty = cls._to_int(
                detail.qualified_quantity
                if cls._to_decimal(detail.qualified_quantity) > 0
                else detail.inbound_quantity
            )
            if inbound_qty <= 0:
                continue

            line = (await db.execute(
                select(EntrustProductShipmentLine).where(
                    EntrustProductShipmentLine.id == line_id,
                    EntrustProductShipmentLine.shipment_id == shipment_id,
                )
            )).scalar_one_or_none()
            if line is None:
                raise ValueError(f'委外发货明细不存在或不属于发货单: {line_id}')

            snap = EntrustArrivalConfirmService._build_line_snapshot(line)
            pending = snap['pending_inbound_qty']
            if inbound_qty > pending:
                raise ValueError(
                    f'零件 {line.part_no} 入库数量不能超过委外待入库数量 {pending}'
                )

            line.inbound_received_qty = snap['inbound_received_qty'] + inbound_qty
            snap_after = EntrustArrivalConfirmService._build_line_snapshot(line)
            if snap_after['inbound_received_qty'] >= snap_after['delivery_qty']:
                line.receipt_status = 'received'
                line.received_qty = snap_after['inbound_received_qty']
                line.received_at = now
            touched_shipment_ids.add(shipment_id)

        if not touched_shipment_ids:
            return

        for shipment_id in touched_shipment_ids:
            shipment = (await db.execute(
                select(EntrustProductShipment).where(EntrustProductShipment.id == shipment_id)
            )).scalar_one_or_none()
            if shipment is None:
                continue
            lines = await EntrustArrivalConfirmService._load_shipment_lines(db, shipment_id)
            totals = EntrustArrivalConfirmService._aggregate_lines(lines)
            shipment.inbound_received_qty = totals['inbound_received_qty']
            shipment.arrival_confirmed_qty = totals['arrival_confirmed_qty']
            shipment.arrival_exception_qty = totals['arrival_exception_qty']
            shipment.arrival_status = totals['arrival_status']

            order = (await db.execute(
                select(EntrustOutsourceOrder).where(EntrustOutsourceOrder.id == shipment.order_id)
            )).scalar_one_or_none()
            if order is None:
                continue
            order.updated_at = now
            orders_by_id[order.id] = order
            await OperationLogService.add_log(
                db,
                order_id=order.id,
                action='inbound_confirm',
                target_type='shipment',
                target_id=shipment_id,
                detail=f'仓储入库确认联动 {material_inbound.inbound_no} → {shipment.shipment_no}',
                operator_id=operator_id,
            )

        for order in orders_by_id.values():
            await OrderFulfillmentService.recalc_stage(db, order)
        await db.flush()

    @classmethod
    async def _processor_returned_operation_details(cls, db: AsyncSession, outsource_order_id: int) -> list[dict]:
        rows = (
            await db.execute(
                text(
                    """
                    SELECT
                        mid.id AS detail_id,
                        mid.inbound_id,
                        mid.batch_no,
                        COALESCE(NULLIF(mid.qualified_quantity, 0), mid.inbound_quantity, 0) AS quantity
                    FROM material_inbound_detail mid
                    JOIN material_inbound mi ON mi.id = mid.inbound_id
                    WHERE mid.outsource_order_id = :outsource_order_id
                      AND LOWER(COALESCE(mid.outsource_scope, '')) = 'operation'
                      AND COALESCE(mid.is_last_operation, 0) = 0
                      AND COALESCE(mi.status, 0) = 1
                      AND COALESCE(mi.is_deleted, 0) = 0
                    ORDER BY mid.inbound_id, mid.id
                    """
                ),
                {'outsource_order_id': int(outsource_order_id)},
            )
        ).mappings().all()
        return [dict(row) for row in rows]

    @classmethod
    def _processor_semi_finished_callback_ref(cls, inbound_id: int | None, detail_id: int | None, batch_no: str | None) -> str:
        return f'material_inbound:{inbound_id}:{detail_id or batch_no}:semi_finished'

    @classmethod
    async def _create_processor_virtual_inventory(
        cls,
        db: AsyncSession,
        inventory,
        *,
        work_order_no: str | None,
        operation_id: str | None,
        operation_name: str | None,
        quantity: Decimal,
    ) -> dict:
        inventory_no = f'TMP{datetime.now():%Y%m%d%H%M%S%f}'
        operation_snapshot = {
            'source': 'processor_semi_finished_full_return',
            'sourceInventoryId': inventory.id,
            'sourceInventoryNo': inventory.inventory_no,
            'completedOperations': inventory.completed_operation_json or [],
        }
        result = await db.execute(
            text(
                """
                INSERT INTO virtual_inventory (
                    inventory_no, work_order_no, source_inventory_id, source_inventory_no,
                    quantity, original_quantity, available_quantity,
                    mold_id, mold_no, part_id, part_no, part_name,
                    operation_id, operation_name, callback_ref, source_system,
                    source_operation_id, source_operation_name, operation_snapshot_json,
                    status, inbound_time, created_at
                )
                VALUES (
                    :inventory_no, :work_order_no, :source_inventory_id, :source_inventory_no,
                    :quantity, :quantity, :quantity,
                    :mold_id, :mold_no, :part_id, :part_no, :part_name,
                    :operation_id, :operation_name, :callback_ref, 'mold-scheduling',
                    :operation_id, :operation_name, CAST(:operation_snapshot_json AS jsonb),
                    'available', now(), now()
                )
                RETURNING id
                """
            ),
            {
                'inventory_no': inventory_no,
                'work_order_no': work_order_no,
                'source_inventory_id': inventory.id,
                'source_inventory_no': inventory.inventory_no,
                'quantity': quantity,
                'mold_id': inventory.mold_id,
                'mold_no': inventory.mold_no,
                'part_id': inventory.part_id,
                'part_no': inventory.part_no,
                'part_name': inventory.part_name,
                'operation_id': operation_id,
                'operation_name': operation_name,
                'callback_ref': inventory.callback_ref,
                'operation_snapshot_json': __import__('json').dumps(operation_snapshot),
            },
        )
        return {'inventoryId': result.scalar(), 'inventoryNo': inventory_no}

    @classmethod
    async def _try_transfer_processor_returned_semi_finished_to_virtual(
        cls,
        db: AsyncSession,
        material_inbound: MaterialInboundModel,
        trigger_detail: MaterialInboundDetailModel,
        user_id: int | None = None,
    ) -> list[dict]:
        if cls._normalize_outsource_scope(trigger_detail.outsource_scope) != 'operation':
            return []
        if cls._normalize_last_operation_flag(trigger_detail.is_last_operation) is not False:
            return []
        outsource_order_id = trigger_detail.outsource_order_id
        if outsource_order_id is None:
            return []
        expected_quantity = await cls._processor_outsource_expected_quantity(db, outsource_order_id)
        returned_details = await cls._processor_returned_operation_details(db, int(outsource_order_id))
        returned_quantity = sum(cls._to_decimal(item.get('quantity')) for item in returned_details)
        if returned_quantity <= 0:
            return []
        if expected_quantity is not None and returned_quantity < expected_quantity:
            return []
        if expected_quantity is not None and returned_quantity > expected_quantity:
            raise ValueError('委外回厂半成品累计入库数量不能大于委外数量')

        callback_refs = [
            cls._processor_semi_finished_callback_ref(
                int(item.get('inbound_id')) if item.get('inbound_id') is not None else None,
                int(item.get('detail_id')) if item.get('detail_id') is not None else None,
                item.get('batch_no'),
            )
            for item in returned_details
        ]
        callback_refs = [item for item in callback_refs if item]
        if not callback_refs:
            return []

        inventory_rows = (
            await db.execute(
                text(
                    """
                    SELECT *
                    FROM part_inventory
                    WHERE callback_ref = ANY(:callback_refs)
                      AND inventory_type = 'semi_finished'
                      AND COALESCE(quantity, 0) > 0
                    ORDER BY id
                    FOR UPDATE
                    """
                ),
                {'callback_refs': callback_refs},
            )
        ).mappings().all()
        inventories: list[tuple[object, Decimal]] = []
        total_quantity = Decimal('0')
        for inventory_row in inventory_rows:
            inventory = await PartInventoryDao.get_part_inventory_by_id(db, int(inventory_row.get('id')))
            if not inventory or cls._to_decimal(inventory.quantity) <= 0:
                continue
            quantity = cls._to_decimal(inventory.quantity)
            inventories.append((inventory, quantity))
            total_quantity += quantity
        if not inventories or total_quantity <= 0:
            return []

        order_context = await cls._processor_outsource_order_context(db, int(outsource_order_id))
        representative_inventory = inventories[0][0]
        virtual_record = await cls._create_processor_virtual_inventory(
            db,
            representative_inventory,
            work_order_no=representative_inventory.source_order_no or material_inbound.order_no or material_inbound.inbound_no,
            operation_id=representative_inventory.source_operation_id or str(trigger_detail.operation_id or ''),
            operation_name=representative_inventory.source_operation_name or trigger_detail.operation_name,
            quantity=total_quantity,
        )
        flow_nos: list[str] = []
        callback_flow = None
        for inventory, quantity in inventories:
            await PartInventoryDao.update_quantity_and_status(
                db,
                int(inventory.id),
                quantity=Decimal('0'),
                inventory_status='depleted',
            )
            flow_no = await PartInventoryService.generate_flow_no(db)
            flow = await PartInventoryService._add_flow(
                db,
                {
                    'flow_no': flow_no,
                    'flow_type': 'transfer',
                    'business_type': 'semi_finished_to_production',
                    'source_event_key': f'processor_return:{outsource_order_id}:semi_finished_to_virtual:{inventory.id}',
                    'callback_ref': inventory.callback_ref,
                    'inventory_type': 'semi_finished',
                    'inventory_id': inventory.id,
                    'inventory_no': inventory.inventory_no,
                    'source_inventory_type': 'semi_finished',
                    'source_inventory_id': inventory.id,
                    'source_inventory_no': inventory.inventory_no,
                    'target_inventory_type': 'virtual',
                    'target_inventory_id': virtual_record.get('inventoryId'),
                    'target_inventory_no': virtual_record.get('inventoryNo'),
                    'source_warehouse_id': inventory.warehouse_id,
                    'source_warehouse_no': inventory.warehouse_no,
                    'source_warehouse_name': inventory.warehouse_name,
                    'mold_id': inventory.mold_id,
                    'mold_no': inventory.mold_no,
                    'part_id': inventory.part_id,
                    'part_no': inventory.part_no,
                    'part_name': inventory.part_name,
                    'quantity': quantity,
                    'before_quantity': quantity,
                    'after_quantity': Decimal('0'),
                    'source_system': 'management-system',
                    'source_order_id': material_inbound.id,
                    'source_order_no': inventory.source_order_no or material_inbound.order_no or material_inbound.inbound_no,
                    'source_operation_id': inventory.source_operation_id,
                    'source_operation_name': inventory.source_operation_name,
                    'operation_snapshot_json': inventory.completed_operation_json,
                    'remark': 'processor semi-finished full return auto transferred to virtual inventory',
                    'created_by': user_id,
                },
            )
            flow_nos.append(flow_no)
            callback_flow = callback_flow or flow
        if not callback_flow:
            return []
        event_time = datetime.now().isoformat()
        return [
            {
                'flow_id': callback_flow.id,
                'path': '/scheduling/api/outsource/return-unlocked/',
                'payload': {
                    **cls._processor_outsource_callback_identity(
                        int(outsource_order_id),
                        order_context,
                    ),
                    'inventoryId': virtual_record.get('inventoryId'),
                    'inventoryNo': virtual_record.get('inventoryNo'),
                    'inventoryType': 'virtual',
                    'quantity': float(total_quantity),
                    'availableQuantity': float(total_quantity),
                    'flowNo': callback_flow.flow_no,
                    'transferFlowNos': flow_nos,
                    'eventTime': event_time,
                    'sourceOperationId': representative_inventory.source_operation_id or str(trigger_detail.operation_id or ''),
                    'unlockedTime': event_time,
                },
            }
        ]

    @classmethod
    async def _try_notify_processor_returned_semi_finished_available(
        cls,
        db: AsyncSession,
        material_inbound: MaterialInboundModel,
        trigger_detail: MaterialInboundDetailModel,
        trigger_flow,
    ) -> list[dict]:
        if cls._normalize_outsource_scope(trigger_detail.outsource_scope) != 'operation':
            return []
        if cls._normalize_last_operation_flag(trigger_detail.is_last_operation) is not False:
            return []
        outsource_order_id = trigger_detail.outsource_order_id
        if outsource_order_id is None:
            return []
        expected_quantity = await cls._processor_outsource_expected_quantity(db, outsource_order_id)
        returned_details = await cls._processor_returned_operation_details(db, int(outsource_order_id))
        returned_quantity = sum(cls._to_decimal(item.get('quantity')) for item in returned_details)
        if returned_quantity <= 0:
            return []
        if expected_quantity is not None and returned_quantity < expected_quantity:
            return []
        if expected_quantity is not None and returned_quantity > expected_quantity:
            raise ValueError('委外回厂半成品累计入库数量不能大于委外数量')

        callback_refs = [
            cls._processor_semi_finished_callback_ref(
                int(item.get('inbound_id')) if item.get('inbound_id') is not None else None,
                int(item.get('detail_id')) if item.get('detail_id') is not None else None,
                item.get('batch_no'),
            )
            for item in returned_details
        ]
        callback_refs = [item for item in callback_refs if item]
        if not callback_refs:
            return []

        inventory_rows = (
            await db.execute(
                text(
                    """
                    SELECT *
                    FROM part_inventory
                    WHERE callback_ref = ANY(:callback_refs)
                      AND inventory_type = 'semi_finished'
                      AND COALESCE(quantity, 0) > 0
                      AND COALESCE(inventory_status, '') = 'available'
                    ORDER BY id DESC
                    """
                ),
                {'callback_refs': callback_refs},
            )
        ).mappings().all()
        if not inventory_rows:
            return []

        representative_inventory = inventory_rows[0]
        total_quantity = sum(cls._to_decimal(row.get('quantity')) for row in inventory_rows)
        if total_quantity <= 0:
            return []

        order_context = await cls._processor_outsource_order_context(db, int(outsource_order_id))
        event_time = datetime.now().isoformat()
        return [
            {
                'flow_id': trigger_flow.id,
                'path': '/scheduling/api/outsource/return-unlocked/',
                'payload': {
                    **cls._processor_outsource_callback_identity(
                        int(outsource_order_id),
                        order_context,
                    ),
                    'inventoryId': representative_inventory.get('id'),
                    'inventoryNo': representative_inventory.get('inventory_no'),
                    'inventoryType': 'semi_finished',
                    'quantity': float(total_quantity),
                    'availableQuantity': float(total_quantity),
                    'flowNo': trigger_flow.flow_no,
                    'eventTime': event_time,
                    'sourceOperationId': representative_inventory.get('source_operation_id')
                    or str(trigger_detail.operation_id or ''),
                    'unlockedTime': event_time,
                },
            }
        ]

    @classmethod
    async def _sync_processor_semi_finished_part_inventory(
        cls,
        db: AsyncSession,
        material_inbound: MaterialInboundModel,
        user_id: int | None = None,
    ) -> list[dict]:
        warehouse = await cls._resolve_processor_part_warehouse(db, 'semi_finished', material_inbound.warehouse)
        callback_tasks: list[dict] = []
        for detail in material_inbound.detail_list or []:
            quantity = cls._to_decimal(detail.qualified_quantity)
            if quantity <= 0:
                quantity = cls._to_decimal(detail.inbound_quantity)
            if quantity <= 0:
                raise ValueError('半成品入库数量必须大于0')

            part_no = str(detail.board_part_code or detail.material_no or '').strip()
            part_name = str(detail.part_name or detail.board_part_name or detail.material_name or '').strip()
            if not part_no:
                raise ValueError('半成品入库明细缺少零件编号')
            if not part_name:
                raise ValueError('半成品入库明细缺少零件名称')

            operation_id = str(detail.operation_id or '').strip() or None
            operation_name = str(detail.operation_name or '').strip() or None
            completed_operations = []
            if operation_id or operation_name:
                completed_operations.append(
                    {
                        'operationId': operation_id,
                        'operationName': operation_name,
                        'operationMode': 'outsource',
                    }
                )
            completed_operation_text = operation_name or '委外工序回厂'

            part_inventory = PartInventoryModel(
                inventory_no=await PartInventoryService.generate_inventory_no(db),
                inventory_type='semi_finished',
                warehouse_id=int(warehouse.id),
                warehouse_no=warehouse.warehouse_no,
                warehouse_name=warehouse.warehouse_name,
                mold_id=detail.mold_id,
                mold_no=detail.mold_no,
                part_id=detail.part_id,
                part_no=part_no,
                part_name=part_name,
                quantity=float(quantity),
                unit=detail.unit or '件',
                completed_operation_text=completed_operation_text,
                completed_operation_json=completed_operations,
                pending_operation_json=[],
                outsource_operation_json=completed_operations,
                source_type='outsource_inbound',
                source_no=material_inbound.inbound_no,
                source_system='management-system',
                source_order_id=material_inbound.id,
                source_order_no=material_inbound.order_no or material_inbound.inbound_no,
                callback_ref=f'material_inbound:{material_inbound.id}:{detail.id or detail.batch_no}:semi_finished',
                batch_no=detail.batch_no,
                source_operation_id=operation_id,
                source_operation_name=operation_name,
                status='qualified',
                quality_status='qualified',
                inventory_status='available',
                remark=detail.remark or material_inbound.remark,
                created_by=user_id,
                created_at=datetime.now(),
            )
            PartInventoryService._normalize_part_inventory(part_inventory, is_create=True)
            row = await PartInventoryDao.add_part_inventory_dao(db, part_inventory)
            flow = await PartInventoryService._add_flow(
                db,
                {
                    'flow_type': 'inbound',
                    'business_type': 'outsource_inbound',
                    'source_event_key': f'material_inbound_semi_finished:{material_inbound.id}:{detail.id or detail.batch_no}',
                    'callback_ref': part_inventory.callback_ref,
                    'inventory_type': 'semi_finished',
                    'inventory_id': row.id,
                    'inventory_no': row.inventory_no,
                    'target_inventory_type': 'semi_finished',
                    'target_inventory_id': row.id,
                    'target_inventory_no': row.inventory_no,
                    'target_warehouse_id': warehouse.id,
                    'target_warehouse_no': warehouse.warehouse_no,
                    'target_warehouse_name': warehouse.warehouse_name,
                    'mold_id': detail.mold_id,
                    'mold_no': detail.mold_no,
                    'part_id': detail.part_id,
                    'part_no': part_no,
                    'part_name': part_name,
                    'quantity': quantity,
                    'after_quantity': quantity,
                    'source_system': 'management-system',
                    'source_order_id': material_inbound.id,
                    'source_order_no': material_inbound.order_no or material_inbound.inbound_no,
                    'source_operation_id': operation_id,
                    'source_operation_name': operation_name,
                    'operation_snapshot_json': {
                        'completedOperations': completed_operations,
                        'pendingOperations': [],
                        'outsourceOperations': completed_operations,
                    },
                    'created_by': user_id,
                },
            )
            callback_tasks.extend(
                await cls._try_notify_processor_returned_semi_finished_available(
                    db,
                    material_inbound,
                    detail,
                    flow,
                )
            )
            await cls._notify_processor_semi_finished_waiting_schedule(
                db,
                material_inbound=material_inbound,
                detail=detail,
                inventory_row=row,
                flow=flow,
                quantity=quantity,
                user_id=user_id,
            )
        return callback_tasks

    @staticmethod
    def _normalize_inbound_mold_no(mold_no: str | None) -> str:
        normalized = str(mold_no or '').strip()
        if not normalized or normalized.lower() in {'-', 'unknown', 'none', 'null'}:
            return ''
        if normalized in {'无', '暂无', '未指定'}:
            return ''
        return normalized

    @staticmethod
    async def _ensure_mold_by_mold_no(db: AsyncSession, mold_no: str | None):
        normalized_mold_no = MaterialInboundService._normalize_inbound_mold_no(mold_no)
        if not normalized_mold_no:
            return None
        mold = await MoldDao.get_mold_by_mold_no(db, normalized_mold_no)
        if mold and getattr(mold, 'id', None) is not None:
            return mold
        return await MoldDao.add_mold_dao(
            db,
            MoldModel(
                moldNo=normalized_mold_no,
                moldName=normalized_mold_no,
                status='designing',
                quantity=1,
                createdAt=datetime.now(),
            ),
        )

    @staticmethod
    async def _resolve_detail_mold_part_binding(db: AsyncSession, detail: MaterialInboundDetailModel) -> None:
        if detail.mold_id is None and detail.mold_no:
            mold = await MaterialInboundService._ensure_mold_by_mold_no(db, detail.mold_no)
            if mold and getattr(mold, 'id', None) is not None:
                detail.mold_id = int(mold.id)
                detail.mold_no = getattr(mold, 'mold_no', None) or detail.mold_no

        part_code = str(detail.board_part_code or detail.material_no or '').strip()
        if detail.part_id is None and detail.mold_id is not None and part_code:
            part = await PartDao.get_part_by_mold_and_part_no(db, int(detail.mold_id), part_code)
            if part and getattr(part, 'id', None) is not None:
                detail.part_id = int(part.id)
                detail.part_name = getattr(part, 'part_name', None) or detail.part_name

    @staticmethod
    async def _sync_material_binding_from_detail(
        db: AsyncSession,
        material: object | None,
        detail: MaterialInboundDetailModel,
    ) -> None:
        material_id = getattr(material, 'id', None)
        if material_id is None:
            return
        if not hasattr(material, 'mold_id') and not hasattr(material, 'part_id'):
            return
        update_data = {'id': int(material_id)}
        if detail.mold_id is not None and getattr(material, 'mold_id', None) is None:
            update_data['mold_id'] = int(detail.mold_id)
        if detail.part_id is not None and getattr(material, 'part_id', None) is None:
            update_data['part_id'] = int(detail.part_id)
        if len(update_data) == 1:
            return
        await MaterialDao.edit(db, update_data)
        await db.flush()

    @staticmethod
    async def _fill_detail_snapshot(
        db: AsyncSession, detail: MaterialInboundDetailModel, order_detail_cache: dict[int, object]
    ) -> object | None:
        purchase_order_detail = None
        if not detail.order_detail_id:
            await MaterialInboundService._fill_requirement_snapshot(db, detail, None)
            return None
        purchase_order_detail = order_detail_cache.get(detail.order_detail_id)
        if purchase_order_detail is None:
            purchase_order_detail = await PurchaseOrderDetailDao.get_purchase_order_detail_by_id(db, detail.order_detail_id)
            if purchase_order_detail:
                order_detail_cache[detail.order_detail_id] = purchase_order_detail
        if not purchase_order_detail:
            await MaterialInboundService._fill_requirement_snapshot(db, detail, None)
            return None
        detail.order_id = purchase_order_detail.order_id
        detail.order_no = purchase_order_detail.order_no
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
            detail.total_price = float(
                MaterialInboundService._to_decimal(detail.inbound_quantity)
                * MaterialInboundService._to_decimal(detail.unit_price)
            )
        await MaterialInboundService._fill_requirement_snapshot(db, detail, purchase_order_detail)
        return purchase_order_detail

    @staticmethod
    async def _fill_requirement_snapshot(
        db: AsyncSession,
        detail: MaterialInboundDetailModel,
        purchase_order_detail: object | None,
    ) -> None:
        is_processor_part_inventory_detail = any(
            value not in (None, '')
            for value in [
                getattr(detail, 'processor_delivery_id', None),
                getattr(detail, 'processor_delivery_detail_id', None),
                getattr(detail, 'outsource_order_id', None),
                getattr(detail, 'outsource_scope', None),
            ]
        )
        request_detail = None
        request_detail_id = getattr(purchase_order_detail, 'request_detail_id', None)
        if request_detail_id:
            request_detail = await PurchaseRequestDetailDao.get_purchase_request_detail_by_id(db, int(request_detail_id))

        material = None
        if detail.material_id:
            material = await MaterialDao.get_by_id(db, int(detail.material_id))

        material_category = MaterialService.normalize_material_category(
            getattr(request_detail, 'material_category', None)
            or getattr(material, 'material_category', None)
            or detail.material_category
        )
        ownership_mode = MaterialService.normalize_ownership_mode(
            detail.ownership_mode_snapshot or getattr(material, 'ownership_mode', None),
            material_category=material_category,
        )

        detail.material_category = material_category
        detail.ownership_mode_snapshot = ownership_mode
        detail.material_requirement_id = getattr(request_detail, 'material_requirement_id', None)
        detail.scope_type = getattr(request_detail, 'scope_type', None) or detail.scope_type
        detail.shared_group_code = getattr(request_detail, 'shared_group_code', None) or detail.shared_group_code
        detail.board_part_code = (
            getattr(request_detail, 'board_part_code', None)
            or detail.board_part_code
            or getattr(purchase_order_detail, 'material_no', None)
        )
        detail.board_part_name = (
            getattr(request_detail, 'board_part_name', None)
            or detail.board_part_name
            or detail.part_name
            or getattr(purchase_order_detail, 'material_name', None)
        )
        detail.length = getattr(request_detail, 'length', None) if request_detail is not None else detail.length
        detail.width = getattr(request_detail, 'width', None) if request_detail is not None else detail.width
        detail.height = getattr(request_detail, 'height', None) if request_detail is not None else detail.height
        detail.weight = getattr(request_detail, 'weight', None) if request_detail is not None else detail.weight
        await MaterialInboundService._resolve_detail_mold_part_binding(db, detail)

        identity_payload = MaterialInboundService.build_detail_identity_payload(
            detail,
            material_token=getattr(request_detail, 'material_mark', None)
            or getattr(purchase_order_detail, 'material_mark', None),
        )
        inventory_identity_key = getattr(request_detail, 'inventory_identity_key', None) or identity_payload['inventory_identity_key']
        if not inventory_identity_key and material_category == MaterialService.MATERIAL_CATEGORY_STEEL:
            inventory_identity_key = MaterialInboundService._build_inventory_identity_key(
                material_no=detail.material_no or detail.material_name,
                scope_type=detail.scope_type,
                shared_group_code=detail.shared_group_code,
                board_part_code=detail.board_part_code,
                length=detail.length,
                width=detail.width,
                height=detail.height,
        )
        detail.inventory_identity_key = inventory_identity_key

        if is_processor_part_inventory_detail:
            detail.material_id = None
            detail.material_no = detail.board_part_code or detail.material_no
            material = None
            return

        if not detail.material_id and detail.inventory_identity_key:
            resolved_material = await MaterialService.resolve_material_by_identity(
                db,
                identity_key=detail.inventory_identity_key,
                material_name=detail.material_name or identity_payload['material_token'],
                material_category=detail.material_category,
                material_type=(
                    MaterialService.MATERIAL_TYPE_CUSTOM
                    if detail.material_category == MaterialService.MATERIAL_CATEGORY_STEEL
                    else MaterialService.MATERIAL_TYPE_STANDARD
                ),
                ownership_mode=detail.ownership_mode_snapshot,
                specification=detail.specification,
                unit=detail.unit,
                mold_id=detail.mold_id,
                part_id=detail.part_id,
                created_by=None,
            )
            detail.material_id = getattr(resolved_material, 'id', None)
            detail.material_no = getattr(resolved_material, 'material_no', None) or detail.material_no
            material = resolved_material
        await MaterialInboundService._sync_material_binding_from_detail(db, material, detail)

        if material is not None:
            material_category = MaterialService.normalize_material_category(
                getattr(material, 'material_category', None) or detail.material_category
            )
            if material_category == MaterialService.MATERIAL_CATEGORY_STEEL:
                ownership_mode = MaterialService.OWNERSHIP_MODE_DIRECT_ASSIGN
            else:
                ownership_mode = MaterialService.normalize_ownership_mode(
                    getattr(material, 'ownership_mode', None) or detail.ownership_mode_snapshot,
                    material_category=material_category,
                )
            detail.material_category = material_category
            detail.ownership_mode_snapshot = ownership_mode

        if (not detail.specification or str(detail.specification).strip() == '-') and any(
            value not in (None, '') for value in [detail.length, detail.width, detail.height]
        ):
            parts = [
                MaterialInboundService._format_identity_segment(value)
                for value in [detail.length, detail.width, detail.height]
                if value not in (None, '')
            ]
            detail.specification = ' x '.join(parts) if parts else detail.specification

    @classmethod
    async def _validate_detail_quantities(cls, db: AsyncSession, material_inbound: MaterialInboundModel) -> None:
        if not material_inbound.detail_list:
            return
        order_detail_cache: dict[int, object] = {}
        requested_quantity_by_order_detail: dict[int, float] = {}
        available_quantity_by_order_detail: dict[int, float] = {}
        material_name_by_order_detail: dict[int, str | int] = {}
        for detail in material_inbound.detail_list:
            purchase_order_detail = await cls._fill_detail_snapshot(db, detail, order_detail_cache)
            requested_quantity = float(detail.inbound_quantity or 0)
            if requested_quantity < 0:
                raise ValueError('入库数量不能小于0')
            if not purchase_order_detail:
                continue
            order_detail_id = int(detail.order_detail_id)
            requested_quantity_by_order_detail[order_detail_id] = (
                requested_quantity_by_order_detail.get(order_detail_id, 0) + requested_quantity
            )
            if order_detail_id in available_quantity_by_order_detail:
                continue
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
            total_quantity_result = await db.execute(
                select(
                    func.coalesce(func.sum(MaterialInboundDetail.inbound_quantity), 0)
                    - func.coalesce(func.sum(return_summary_subquery.c.return_qty), 0)
                )
                .join(MaterialInbound, MaterialInbound.id == MaterialInboundDetail.inbound_id)
                .outerjoin(
                    return_summary_subquery,
                    return_summary_subquery.c.inbound_detail_id == MaterialInboundDetail.id,
                )
                .where(
                    MaterialInboundDetail.order_detail_id == order_detail_id,
                    MaterialInboundDetail.inbound_id != material_inbound.id if material_inbound.id is not None else True,
                    func.coalesce(MaterialInbound.status, 0) != 2,
                    func.coalesce(MaterialInbound.is_deleted, 0) != 1,
                )
            )
            other_inbound_quantity = float(total_quantity_result.scalar() or 0)
            direct_occupied_quantity = float(
                await db.scalar(
                    select(func.coalesce(func.sum(PurchaseDirectDelivery.delivery_qty), 0))
                    .select_from(PurchaseDirectDelivery)
                    .where(
                        PurchaseDirectDelivery.purchase_order_detail_id == order_detail_id,
                        PurchaseDirectDelivery.status != 'cancelled',
                        func.coalesce(PurchaseDirectDelivery.is_deleted, 0) != 1,
                    )
                )
                or 0
            )
            order_quantity = float(purchase_order_detail.quantity or 0)
            available_quantity_by_order_detail[order_detail_id] = max(
                order_quantity - other_inbound_quantity - direct_occupied_quantity, 0
            )
            material_name_by_order_detail[order_detail_id] = (
                purchase_order_detail.material_name or purchase_order_detail.material_no or order_detail_id
            )
        for order_detail_id, requested_quantity in requested_quantity_by_order_detail.items():
            available_quantity = available_quantity_by_order_detail.get(order_detail_id, 0)
            if requested_quantity > available_quantity:
                material_name = material_name_by_order_detail.get(order_detail_id, order_detail_id)
                raise ValueError(f'物料[{material_name}]入库数量不能超过剩余可入库数量{available_quantity:g}')

        await cls._validate_supplier_delivery_detail_quantities(db, material_inbound)

    @classmethod
    async def _validate_supplier_delivery_detail_quantities(
        cls, db: AsyncSession, material_inbound: MaterialInboundModel
    ) -> None:
        requested_quantity_by_delivery_detail: dict[int, float] = {}
        for detail in material_inbound.detail_list or []:
            if detail.supplier_delivery_detail_id is None:
                continue
            delivery_detail_id = int(detail.supplier_delivery_detail_id)
            requested_quantity_by_delivery_detail[delivery_detail_id] = (
                requested_quantity_by_delivery_detail.get(delivery_detail_id, 0)
                + float(detail.inbound_quantity or 0)
            )

        for delivery_detail_id, requested_quantity in requested_quantity_by_delivery_detail.items():
            row = (
                await db.execute(
                    text(
                        """
                        SELECT
                            psd.receive_mode AS delivery_receive_mode,
                            psdd.receive_mode AS detail_receive_mode,
                            psdd.source_direct_delivery_id,
                            psdd.delivery_qty,
                            psdd.arrival_confirmed_qty,
                            psdd.arrival_exception_qty,
                            psdd.return_qty,
                            psdd.material_name,
                            psdd.material_no,
                            COALESCE(
                                SUM(
                                    CASE
                                        WHEN mi.id IS NOT NULL THEN mid.inbound_quantity
                                        ELSE 0
                                    END
                                ),
                                0
                            ) AS received_qty
                        FROM purchase_supplier_delivery_detail psdd
                        JOIN purchase_supplier_delivery psd ON psd.id = psdd.delivery_id
                        LEFT JOIN material_inbound_detail mid
                            ON mid.supplier_delivery_detail_id = psdd.id
                        LEFT JOIN material_inbound mi
                            ON mi.id = mid.inbound_id
                            AND COALESCE(mi.status, 0) != 2
                            AND COALESCE(mi.is_deleted, 0) != 1
                            AND (CAST(:inbound_id AS BIGINT) IS NULL OR mi.id != CAST(:inbound_id AS BIGINT))
                        WHERE psdd.id = :delivery_detail_id
                          AND COALESCE(psd.is_deleted, 0) = 0
                          AND COALESCE(psd.status, '') != 'cancelled'
                        GROUP BY
                            psdd.id,
                            psd.receive_mode,
                            psdd.receive_mode,
                            psdd.source_direct_delivery_id,
                            psdd.delivery_qty,
                            psdd.arrival_confirmed_qty,
                            psdd.arrival_exception_qty,
                            psdd.return_qty,
                            psdd.material_name,
                            psdd.material_no
                        """
                    ),
                    {'delivery_detail_id': delivery_detail_id, 'inbound_id': material_inbound.id},
                )
            ).mappings().first()
            if not row:
                raise ValueError(f'供应商发货明细不存在或不可入库: {delivery_detail_id}')

            receive_mode = str(row.get('detail_receive_mode') or row.get('delivery_receive_mode') or 'company_warehouse').strip()
            if receive_mode != 'company_warehouse' or row.get('source_direct_delivery_id') is not None:
                raise ValueError(f'委外直发送货明细不能生成本厂入库 {delivery_detail_id}')

            delivery_quantity = float(row.get('delivery_qty') or 0)
            arrival_exception_quantity = float(row.get('arrival_exception_qty') or 0)
            received_quantity = float(row.get('received_qty') or 0)
            return_quantity = float(row.get('return_qty') or 0)
            available_quantity = max(delivery_quantity - received_quantity - return_quantity - arrival_exception_quantity, 0)
            if requested_quantity > available_quantity:
                material_name = row.get('material_name') or row.get('material_no') or delivery_detail_id
                raise ValueError(f'物料[{material_name}]入库数量不能超过发货单剩余可入库数量{available_quantity:g}')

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
            inbound_quantity_result = await db.execute(
                select(
                    func.coalesce(func.sum(MaterialInboundDetail.inbound_quantity), 0)
                    - func.coalesce(func.sum(return_summary_subquery.c.return_qty), 0)
                )
                .join(MaterialInbound, MaterialInbound.id == MaterialInboundDetail.inbound_id)
                .outerjoin(
                    return_summary_subquery,
                    return_summary_subquery.c.inbound_detail_id == MaterialInboundDetail.id,
                )
                .where(
                    MaterialInboundDetail.order_detail_id == order_detail_id,
                    func.coalesce(MaterialInbound.status, 0) == 1,
                    func.coalesce(MaterialInbound.is_deleted, 0) != 1,
                )
            )
            warehouse_inbound_quantity = float(inbound_quantity_result.scalar() or 0)
            direct_inbound_quantity = float(
                await db.scalar(
                    select(func.coalesce(func.sum(PurchaseDirectDelivery.company_confirmed_qty), 0)).where(
                        PurchaseDirectDelivery.purchase_order_detail_id == order_detail_id,
                        PurchaseDirectDelivery.status == 'company_confirmed',
                        func.coalesce(PurchaseDirectDelivery.is_deleted, 0) != 1,
                    )
                )
                or 0
            )
            inbound_quantity = round(warehouse_inbound_quantity + direct_inbound_quantity, 3)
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
    def _build_opening_balance_batch_no(cls, material_id: int) -> str:
        return f'{cls.OPENING_BALANCE_BATCH_PREFIX}-{int(material_id)}'

    @classmethod
    async def _ensure_opening_balance_batch(cls, db: AsyncSession, material_id: int | None) -> None:
        if material_id is None:
            return

        normalized_material_id = int(material_id)
        opening_batch_no = cls._build_opening_balance_batch_no(normalized_material_id)
        existing_opening_batch = (
            await db.execute(
                select(MaterialBatch).where(MaterialBatch.batch_no == opening_batch_no).limit(1)
            )
        ).scalars().first()

        material = await MaterialDao.get_by_id(db, normalized_material_id)
        if not material:
            return

        current_stock_quantity = cls._to_decimal(getattr(material, 'stock_quantity', None))
        if current_stock_quantity <= 0:
            return

        non_opening_batch_quantity = cls._to_decimal(
            (
                await db.execute(
                    select(func.coalesce(func.sum(MaterialBatch.remaining_quantity), 0)).where(
                        MaterialBatch.material_id == normalized_material_id,
                        MaterialBatch.batch_no != opening_batch_no,
                        MaterialBatch.status != 'depleted',
                    )
                )
            ).scalar()
        )
        opening_balance_quantity = max(current_stock_quantity - non_opening_batch_quantity, Decimal('0'))
        if opening_balance_quantity <= 0:
            if existing_opening_batch is None:
                return
            await db.execute(
                MaterialBatch.__table__.update()
                .where(MaterialBatch.id == existing_opening_batch.id)
                .values(
                    quantity=Decimal('0'),
                    remaining_quantity=Decimal('0'),
                    assigned_quantity=Decimal('0'),
                    unassigned_quantity=Decimal('0'),
                    assignment_status=cls.ASSIGNMENT_STATUS_PENDING,
                    status='depleted',
                    updated_at=datetime.now(),
                )
            )
            return

        assigned_quantity, unassigned_quantity, assignment_status = cls._resolve_assignment_values(
            getattr(material, 'ownership_mode', None),
            opening_balance_quantity,
            Decimal('0'),
            material_category=getattr(material, 'material_category', None),
        )

        if existing_opening_batch is not None:
            await db.execute(
                MaterialBatch.__table__.update()
                .where(MaterialBatch.id == existing_opening_batch.id)
                .values(
                    quantity=opening_balance_quantity,
                    remaining_quantity=opening_balance_quantity,
                    assigned_quantity=assigned_quantity,
                    unassigned_quantity=unassigned_quantity,
                    assignment_status=assignment_status,
                    status='available',
                    updated_at=datetime.now(),
                )
            )
            return

        db.add(
            MaterialBatch(
                batch_no=opening_batch_no,
                material_id=normalized_material_id,
                material_no=getattr(material, 'material_no', None),
                material_name=getattr(material, 'material_name', None),
                material_category=getattr(material, 'material_category', None),
                ownership_mode_snapshot=getattr(material, 'ownership_mode', None),
                inventory_identity_key=getattr(material, 'inventory_identity_key', None),
                specification=getattr(material, 'specification', None),
                unit=getattr(material, 'unit', None),
                quantity=opening_balance_quantity,
                remaining_quantity=opening_balance_quantity,
                assigned_quantity=assigned_quantity,
                unassigned_quantity=unassigned_quantity,
                assignment_status=assignment_status,
                unit_price=getattr(material, 'unit_price', None),
                partner_id=getattr(material, 'supplier_id', None),
                partner_name=getattr(material, 'supplier_name', None),
                inbound_no='OPENING_BALANCE',
                mold_id=getattr(material, 'mold_id', None),
                part_id=getattr(material, 'part_id', None),
                warehouse='期初库存',
                status='available',
                remark='系统根据现有库存自动补齐的期初批次',
            )
        )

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
        for detail in material_inbound.detail_list or []:
            if detail.material_id is not None:
                affected_material_ids.add(int(detail.material_id))

        for material_id in sorted(affected_material_ids):
            await cls._ensure_opening_balance_batch(db, material_id)

        await cls._delete_material_batches_for_inbound(
            db,
            material_inbound.id,
            material_inbound.inbound_no,
            [detail.batch_no for detail in original_detail_list or [] if detail.batch_no],
        )

        auto_idle_batch_ids: list[int] = []
        if material_inbound.detail_list:
            for index, detail in enumerate(material_inbound.detail_list):
                if detail.inbound_quantity is None or float(detail.inbound_quantity or 0) <= 0:
                    continue
                if detail.material_id is None:
                    continue
                detail.batch_no = detail.batch_no or cls._generate_detail_batch_no(material_inbound.inbound_no, index)
                batch_quantity = cls._resolve_detail_effective_quantity(detail)
                detail_material_category = MaterialService.normalize_material_category(detail.material_category)
                effective_ownership_mode = (
                    detail.ownership_mode_snapshot
                    if detail_material_category == MaterialService.MATERIAL_CATEGORY_STEEL
                    else MaterialService.OWNERSHIP_MODE_ALLOCATE_AFTER_INBOUND
                )
                assigned_quantity, unassigned_quantity, assignment_status = cls._resolve_assignment_values(
                    effective_ownership_mode,
                    batch_quantity,
                    Decimal('0'),
                    material_category=detail_material_category,
                )
                batch_model = MaterialBatchModel(
                    batch_no=detail.batch_no,
                    material_id=detail.material_id,
                    inbound_detail_id=detail.id,
                    material_requirement_id=detail.material_requirement_id,
                    material_no=detail.material_no,
                    material_name=detail.material_name,
                    material_category=detail.material_category,
                    ownership_mode_snapshot=effective_ownership_mode,
                    scope_type=detail.scope_type,
                    shared_group_code=detail.shared_group_code,
                    board_part_code=detail.board_part_code,
                    board_part_name=detail.board_part_name,
                    inventory_identity_key=detail.inventory_identity_key,
                    specification=detail.specification,
                    unit=detail.unit,
                    length=detail.length,
                    width=detail.width,
                    height=detail.height,
                    weight=detail.weight,
                    quantity=batch_quantity,
                    remaining_quantity=batch_quantity,
                    assigned_quantity=assigned_quantity,
                    unassigned_quantity=unassigned_quantity,
                    assignment_status=assignment_status,
                    unit_price=detail.unit_price,
                    partner_id=material_inbound.partner_id,
                    partner_name=material_inbound.partner_name,
                    inbound_id=material_inbound.id,
                    inbound_no=material_inbound.inbound_no,
                    mold_id=detail.mold_id,
                    mold_no=detail.mold_no,
                    part_id=detail.part_id,
                    part_name=detail.part_name,
                    production_date=detail.production_date,
                    expiry_date=detail.expiry_date,
                    warehouse=material_inbound.warehouse,
                    status='available',
                    remark=detail.remark or material_inbound.remark,
                )
                db_material_batch = await MaterialBatchDao.add_material_batch_dao(db, batch_model)
                affected_material_ids.add(int(detail.material_id))
                if cls._should_auto_transfer_steel_detail_to_idle(detail) and db_material_batch.id is not None:
                    auto_idle_batch_ids.append(int(db_material_batch.id))

        await db.flush()
        if auto_idle_batch_ids:
            await cls._auto_transfer_unbound_steel_batches_to_idle(
                db,
                auto_idle_batch_ids,
                material_inbound,
                user_id=getattr(material_inbound, 'updated_by', None),
            )
        await cls._refresh_material_stock(db, affected_material_ids)
        return affected_material_ids

    @classmethod
    def _should_auto_transfer_steel_detail_to_idle(cls, detail: MaterialInboundDetailModel) -> bool:
        material_category = MaterialService.normalize_material_category(detail.material_category)
        if material_category != MaterialService.MATERIAL_CATEGORY_STEEL:
            return False
        if detail.material_id is None:
            return False
        identity_key = str(detail.inventory_identity_key or '').strip()
        has_scoped_identity = bool(
            str(detail.mold_no or '').strip()
            or str(detail.board_part_code or '').strip()
            or identity_key.startswith('mold:')
            or '|mold:' in identity_key
        )
        if not has_scoped_identity:
            return False
        return detail.mold_id is None or detail.part_id is None

    @classmethod
    async def _auto_transfer_unbound_steel_batches_to_idle(
        cls,
        db: AsyncSession,
        batch_ids: list[int],
        material_inbound: MaterialInboundModel,
        *,
        user_id: int | None,
    ) -> None:
        from module_admin.entity.vo.scrap_inventory_vo import ScrapInventoryTransferModel
        from module_admin.service.scrap_inventory_service import ScrapInventoryService

        for batch_id in batch_ids:
            batch = await MaterialBatchDao.get_material_batch_by_id(db, batch_id)
            if not batch:
                continue
            transfer_quantity = cls._to_decimal(getattr(batch, 'remaining_quantity', None))
            if transfer_quantity <= 0:
                continue
            mold_no = getattr(batch, 'mold_no', None) or '-'
            part_code = getattr(batch, 'board_part_code', None) or getattr(batch, 'part_name', None) or '-'
            await ScrapInventoryService._transfer_from_batch(
                db,
                ScrapInventoryTransferModel(
                    source_batch_id=batch_id,
                    transfer_quantity=transfer_quantity,
                    warehouse=material_inbound.warehouse,
                    location=None,
                    remark=f'钢料未匹配到模具/零件主数据，自动转入闲置库存：{mold_no}/{part_code}',
                ),
                user_id,
                commit=False,
                skip_unassigned_check=True,
            )

    @classmethod
    async def _create_auto_direct_assign_allocations(
        cls,
        db: AsyncSession,
        material_inbound: MaterialInboundModel,
        user_id: int | None = None,
    ) -> None:
        from module_admin.dao.inbound_allocation_dao import InboundAllocationDao

        allocations: list[InboundAllocation] = []
        for detail in material_inbound.detail_list or []:
            if detail.id is None:
                continue
            if cls._should_auto_transfer_steel_detail_to_idle(detail):
                continue
            material_category = MaterialService.normalize_material_category(detail.material_category)
            if material_category != MaterialService.MATERIAL_CATEGORY_STEEL:
                continue
            ownership_mode = MaterialService.normalize_ownership_mode(
                detail.ownership_mode_snapshot,
                material_category=material_category,
            )
            if ownership_mode != MaterialService.OWNERSHIP_MODE_DIRECT_ASSIGN:
                continue
            assigned_quantity = cls._resolve_detail_effective_quantity(detail)
            if assigned_quantity <= 0:
                continue
            allocations.append(
                InboundAllocation(
                    inbound_id=material_inbound.id,
                    inbound_no=material_inbound.inbound_no,
                    inbound_detail_id=detail.id,
                    source_type='auto_direct_assign',
                    ownership_mode_snapshot=ownership_mode,
                    target_requirement_type='steel_requirement' if detail.material_requirement_id else None,
                    target_requirement_id=detail.material_requirement_id,
                    material_requirement_id=detail.material_requirement_id,
                    material_id=detail.material_id,
                    material_no=detail.material_no,
                    material_name=detail.material_name,
                    specification=detail.specification,
                    unit=detail.unit,
                    allocated_quantity=assigned_quantity,
                    mold_id=detail.mold_id,
                    mold_no=detail.mold_no,
                    mold_name=None,
                    bom_id=detail.bom_id,
                    bom_no=None,
                    part_id=detail.part_id,
                    part_name=detail.part_name,
                    batch_no=detail.batch_no,
                    status=0,
                    remark=detail.remark,
                    created_at=datetime.now(),
                    created_by=user_id,
                )
            )
        if allocations:
            await InboundAllocationDao.add_allocations_dao(db, allocations)

    @classmethod
    async def sync_inbound_detail_assignment_states(
        cls,
        db: AsyncSession,
        inbound_detail_ids: set[int] | list[int],
    ) -> None:
        normalized_ids = sorted({int(detail_id) for detail_id in inbound_detail_ids if detail_id is not None})
        if not normalized_ids:
            return

        from module_admin.dao.inbound_allocation_dao import InboundAllocationDao
        from module_admin.dao.material_batch_dao import MaterialBatchDao

        detail_rows = (
            await db.execute(select(MaterialInboundDetail).where(MaterialInboundDetail.id.in_(normalized_ids)))
        ).scalars().all()
        if not detail_rows:
            return

        allocation_rows = await InboundAllocationDao.get_allocations_by_inbound_detail_ids(db, normalized_ids)
        allocation_quantity_map: dict[int, Decimal] = {}
        for allocation in allocation_rows:
            if allocation.inbound_detail_id is None:
                continue
            detail_id = int(allocation.inbound_detail_id)
            allocation_quantity_map[detail_id] = allocation_quantity_map.get(detail_id, Decimal('0')) + cls._to_decimal(
                allocation.allocated_quantity
            )

        for detail in detail_rows:
            detail_id = int(detail.id)
            inbound_quantity = cls._resolve_detail_effective_quantity(detail)
            assigned_quantity, unassigned_quantity, assignment_status = cls._resolve_assignment_values(
                getattr(detail, 'ownership_mode_snapshot', None),
                inbound_quantity,
                allocation_quantity_map.get(detail_id, Decimal('0')),
                material_category=getattr(detail, 'material_category', None),
            )
            await MaterialInboundDetailDao.edit_material_inbound_detail_dao(
                db,
                {
                    'id': detail_id,
                    'assigned_quantity': assigned_quantity,
                    'unassigned_quantity': unassigned_quantity,
                    'assignment_status': assignment_status,
                },
            )
            await db.execute(
                MaterialBatch.__table__.update()
                .where(MaterialBatch.inbound_detail_id == detail_id)
                .values(
                    assigned_quantity=assigned_quantity,
                    unassigned_quantity=unassigned_quantity,
                    assignment_status=assignment_status,
                    updated_at=datetime.now(),
                )
            )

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
    def _summarize_inbound_assignment_status(
        cls,
        detail_list: list[MaterialInboundDetail],
    ) -> tuple[str | None, str]:
        statuses = [str(getattr(detail, 'assignment_status', '') or '').strip() for detail in detail_list if detail is not None]
        statuses = [status for status in statuses if status]
        if not statuses:
            return None, '-'
        unique_statuses = set(statuses)
        if len(unique_statuses) == 1:
            status = statuses[0]
            return status, cls.label_assignment_status(status)
        return cls.ASSIGNMENT_STATUS_MIXED, cls.label_assignment_status(cls.ASSIGNMENT_STATUS_MIXED)

    @classmethod
    def _enrich_detail_model(cls, detail: MaterialInboundDetail | MaterialInboundDetailModel) -> MaterialInboundDetailModel:
        model = detail if isinstance(detail, MaterialInboundDetailModel) else MaterialInboundDetailModel.model_validate(detail, from_attributes=True)
        model.ownership_mode_label = MaterialService.label_ownership_mode(
            model.ownership_mode_snapshot,
        )
        model.assignment_status_label = cls.label_assignment_status(model.assignment_status)
        return model

    @classmethod
    async def _attach_detail_material_marks(
        cls,
        db: AsyncSession,
        detail_models: list[MaterialInboundDetailModel],
    ) -> list[MaterialInboundDetailModel]:
        order_detail_ids = sorted(
            {
                int(detail.order_detail_id)
                for detail in detail_models
                if detail.order_detail_id is not None and not getattr(detail, 'material_mark', None)
            }
        )
        if not order_detail_ids:
            return detail_models

        rows = (
            await db.execute(
                select(PurchaseOrderDetail.id, PurchaseOrderDetail.material_mark).where(
                    PurchaseOrderDetail.id.in_(order_detail_ids)
                )
            )
        ).all()
        material_mark_map = {
            int(row.id): str(row.material_mark or '').strip()
            for row in rows
            if row.id is not None and str(row.material_mark or '').strip()
        }
        for detail in detail_models:
            if detail.order_detail_id is not None and not getattr(detail, 'material_mark', None):
                detail.material_mark = material_mark_map.get(int(detail.order_detail_id))
        return detail_models

    @classmethod
    async def _attach_supplier_delivery_snapshots(
        cls,
        db: AsyncSession,
        detail_models: list[MaterialInboundDetailModel],
    ) -> list[MaterialInboundDetailModel]:
        delivery_detail_ids = sorted(
            {
                int(detail.supplier_delivery_detail_id)
                for detail in detail_models
                if detail.supplier_delivery_detail_id is not None
                and (detail.supplier_delivery_id is None or not getattr(detail, 'delivery_no', None))
            }
        )
        if not delivery_detail_ids:
            return detail_models

        rows = (
            await db.execute(
                select(
                    PurchaseSupplierDeliveryDetail.id,
                    PurchaseSupplierDeliveryDetail.delivery_id,
                    PurchaseSupplierDeliveryDetail.delivery_no,
                    PurchaseSupplierDelivery.delivery_no.label('header_delivery_no'),
                )
                .select_from(PurchaseSupplierDeliveryDetail)
                .outerjoin(
                    PurchaseSupplierDelivery,
                    PurchaseSupplierDelivery.id == PurchaseSupplierDeliveryDetail.delivery_id,
                )
                .where(PurchaseSupplierDeliveryDetail.id.in_(delivery_detail_ids))
            )
        ).all()
        delivery_snapshot_map = {
            int(row.id): {
                'delivery_id': row.delivery_id,
                'delivery_no': row.delivery_no or row.header_delivery_no,
            }
            for row in rows
            if row.id is not None
        }
        for detail in detail_models:
            if detail.supplier_delivery_detail_id is None:
                continue
            snapshot = delivery_snapshot_map.get(int(detail.supplier_delivery_detail_id))
            if not snapshot:
                continue
            detail.supplier_delivery_id = detail.supplier_delivery_id or snapshot.get('delivery_id')
            detail.delivery_no = getattr(detail, 'delivery_no', None) or snapshot.get('delivery_no')
        return detail_models

    @classmethod
    async def _attach_inbound_assignment_summary(
        cls,
        db: AsyncSession,
        inbound_rows: list[MaterialInbound | MaterialInboundModel],
    ) -> list[MaterialInboundModel]:
        result: list[MaterialInboundModel] = []
        for inbound in inbound_rows:
            inbound_model = inbound if isinstance(inbound, MaterialInboundModel) else MaterialInboundModel.model_validate(inbound, from_attributes=True)
            if inbound_model.id is None:
                inbound_model.assignment_status = None
                inbound_model.assignment_status_label = '-'
                result.append(inbound_model)
                continue
            detail_list = await MaterialInboundDetailDao.get_material_inbound_detail_list_by_inbound_id(db, int(inbound_model.id))
            assignment_status, assignment_status_label = cls._summarize_inbound_assignment_status(detail_list)
            inbound_model.assignment_status = assignment_status
            inbound_model.assignment_status_label = assignment_status_label
            result.append(inbound_model)
        return result

    @classmethod
    async def get_material_inbound_list_services(
        cls, db: AsyncSession, query_object: MaterialInboundPageQueryModel, is_page: bool = False
    ) -> PageModel | list[MaterialInboundModel]:
        material_inbound_list_result = await MaterialInboundDao.get_material_inbound_list(db, query_object, is_page)
        if isinstance(material_inbound_list_result, PageModel):
            material_inbound_list_result.rows = await cls._attach_inbound_assignment_summary(db, material_inbound_list_result.rows)
            return material_inbound_list_result
        return await cls._attach_inbound_assignment_summary(db, material_inbound_list_result)

    @classmethod
    async def get_material_inbound_with_detail_services(cls, db: AsyncSession, material_inbound_id: int) -> MaterialInbound | None:
        material_inbound = await MaterialInboundDao.get_material_inbound_by_id(db, material_inbound_id)
        if material_inbound:
            detail_list = await MaterialInboundDetailDao.get_material_inbound_detail_list_by_inbound_id(db, material_inbound_id)
            detail_models = await cls._attach_detail_material_marks(
                db,
                [cls._enrich_detail_model(detail) for detail in detail_list],
            )
            material_inbound.detail_list = await cls._attach_supplier_delivery_snapshots(db, detail_models)
        return material_inbound

    @classmethod
    async def add_material_inbound_services(
        cls, db: AsyncSession, material_inbound: MaterialInboundModel, operator_name: str | None = None
    ) -> MaterialInbound:
        if not material_inbound.inbound_no:
            material_inbound.inbound_no = await cls.generate_inbound_no(db)
        if material_inbound.inbound_type is None:
            material_inbound.inbound_type = 1
        if material_inbound.status is None:
            material_inbound.status = 0
        if material_inbound.inspect_result is None:
            material_inbound.inspect_result = 0
        if material_inbound.inbound_date is None:
            material_inbound.inbound_date = datetime.now()
        material_inbound.warehouse = cls._normalize_warehouse(material_inbound.warehouse)
        material_inbound.processor_inbound_target = cls._normalize_processor_inbound_target(
            material_inbound.processor_inbound_target
        )
        if int(material_inbound.inbound_type or 0) != 3:
            material_inbound.processor_inbound_target = None
        await cls._fill_purchase_order_snapshot(db, material_inbound)
        await cls._validate_inbound_business_rules(db, material_inbound)
        await cls._fill_partner_snapshot(db, material_inbound)

        await cls._validate_detail_quantities(db, material_inbound)
        await cls._calculate_total(db, material_inbound)

        db_material_inbound = await MaterialInboundDao.add_material_inbound_dao(db, material_inbound)
        material_inbound.id = db_material_inbound.id
        if material_inbound.detail_list:
            for index, detail in enumerate(material_inbound.detail_list):
                detail.inbound_id = db_material_inbound.id
                detail.inbound_no = db_material_inbound.inbound_no
                detail.batch_no = detail.batch_no or cls._generate_detail_batch_no(db_material_inbound.inbound_no, index)
                await MaterialInboundDetailDao.add_material_inbound_detail_dao(db, detail)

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
        if material_inbound.inbound_type is None:
            material_inbound.inbound_type = 1
        if material_inbound.id is None:
            raise ValueError('物料入库单ID不能为空')
        db_material_inbound = await MaterialInboundDao.get_material_inbound_by_id(db, int(material_inbound.id))
        if not db_material_inbound:
            raise ValueError('物料入库单不存在')
        if int(db_material_inbound.status or 0) != 0:
            raise ValueError('只有待入库状态的入库单才能修改')
        material_inbound.warehouse = cls._normalize_warehouse(material_inbound.warehouse)
        material_inbound.processor_inbound_target = cls._normalize_processor_inbound_target(
            material_inbound.processor_inbound_target
        )
        if int(material_inbound.inbound_type or 0) != 3:
            material_inbound.processor_inbound_target = None
        await cls._fill_purchase_order_snapshot(db, material_inbound)
        await cls._validate_inbound_business_rules(db, material_inbound)
        await cls._fill_partner_snapshot(db, material_inbound)
        original_detail_list = await MaterialInboundDetailDao.get_material_inbound_detail_list_by_inbound_id(db, material_inbound.id)
        await cls._validate_detail_quantities(db, material_inbound)
        await cls._calculate_total(db, material_inbound)

        material_inbound_dict = material_inbound.model_dump(exclude_unset=True, exclude={'created_at', 'updated_at', 'detail_list'})
        await MaterialInboundDao.edit_material_inbound_dao(db, material_inbound_dict)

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
            supplier_delivery_ids = {
                int(detail.supplier_delivery_id) for detail in original_detail_list if detail.supplier_delivery_id is not None
            }
            if supplier_delivery_ids:
                from module_admin.service.purchase_supplier_delivery_service import PurchaseSupplierDeliveryService

                await PurchaseSupplierDeliveryService.sync_delivery_tracking(db, supplier_delivery_ids)
            await db.commit()

    @classmethod
    async def get_material_inbound_detail_services(cls, db: AsyncSession, material_inbound_id: int) -> MaterialInbound | None:
        material_inbound = await MaterialInboundDao.get_material_inbound_by_id(db, material_inbound_id)
        return material_inbound

    @classmethod
    async def confirm_material_inbound_services(
        cls, db: AsyncSession, material_inbound_id: int, user_id: int | None = None, user_name: str | None = None
    ) -> None:
        from module_admin.service.bom_service import BomService

        material_inbound = await MaterialInboundDao.get_material_inbound_by_id(db, material_inbound_id)
        if not material_inbound:
            raise ValueError('物料入库单不存在')
        if int(material_inbound.status or 0) != 0:
            raise ValueError('只有待入库状态的入库单才能确认')
        if int(material_inbound.inspect_result or 0) != 1:
            raise ValueError('只有检验结果为合格的入库单才能确认')

        detail_list = await MaterialInboundDetailDao.get_material_inbound_detail_list_by_inbound_id(db, material_inbound_id)
        if not detail_list:
            raise ValueError('入库单缺少明细，不能确认')

        inbound_model = MaterialInboundModel.model_validate(material_inbound, from_attributes=True)
        inbound_model.warehouse = cls._normalize_warehouse(inbound_model.warehouse)
        inbound_model.detail_list = [
            MaterialInboundDetailModel.model_validate(detail, from_attributes=True) for detail in detail_list
        ]
        processor_inbound_target = await cls._resolve_processor_inbound_target(db, inbound_model)
        if processor_inbound_target is None:
            processor_inbound_target = cls._infer_processor_target_from_details(inbound_model.detail_list)
        cls._validate_processor_target_against_details(inbound_model, processor_inbound_target)
        inbound_model.processor_inbound_target = processor_inbound_target
        await cls._validate_inbound_business_rules(db, inbound_model)
        await cls._validate_detail_quantities(db, inbound_model)
        for index, detail in enumerate(inbound_model.detail_list):
            detail.batch_no = detail.batch_no or cls._generate_detail_batch_no(material_inbound.inbound_no, index)
            if detail.id is None:
                continue
            await MaterialInboundDetailDao.edit_material_inbound_detail_dao(
                db,
                {
                    'id': int(detail.id),
                    'batch_no': detail.batch_no,
                    'material_requirement_id': detail.material_requirement_id,
                    'material_category': detail.material_category,
                    'ownership_mode_snapshot': detail.ownership_mode_snapshot,
                    'scope_type': detail.scope_type,
                    'shared_group_code': detail.shared_group_code,
                    'board_part_code': detail.board_part_code,
                    'board_part_name': detail.board_part_name,
                    'inventory_identity_key': detail.inventory_identity_key,
                    'length': detail.length,
                    'width': detail.width,
                    'height': detail.height,
                    'weight': detail.weight,
                },
            )
        synced_order_detail_ids = {
            int(detail.order_detail_id) for detail in inbound_model.detail_list if detail.order_detail_id is not None
        }

        update_dict = {
            'id': material_inbound_id,
            'status': 1,
            'warehouse': inbound_model.warehouse,
            'updated_at': datetime.now(),
        }
        if processor_inbound_target:
            update_dict['processor_inbound_target'] = processor_inbound_target
        if material_inbound.inspect_time is None:
            update_dict['inspect_time'] = datetime.now()
        if user_id is not None:
            update_dict['updated_by'] = user_id
            if material_inbound.inspector_id is None:
                update_dict['inspector_id'] = user_id
        if user_name and not material_inbound.inspector_name:
            update_dict['inspector_name'] = user_name

        await MaterialInboundDao.edit_material_inbound_dao(db, update_dict)
        inbound_model.status = 1
        inbound_model.updated_by = user_id
        inbound_model.inspect_time = update_dict.get('inspect_time') or material_inbound.inspect_time
        inbound_model.inspector_id = update_dict.get('inspector_id') or material_inbound.inspector_id
        inbound_model.inspector_name = update_dict.get('inspector_name') or material_inbound.inspector_name
        processor_callback_tasks: list[dict] = []
        if processor_inbound_target == 'finished':
            processor_callback_tasks = await cls._sync_processor_finished_part_inventory(db, inbound_model, user_id)
        elif processor_inbound_target == 'semi_finished':
            processor_callback_tasks = await cls._sync_processor_semi_finished_part_inventory(db, inbound_model, user_id)
        else:
            affected_material_ids = await cls._sync_material_batch_and_stock(db, inbound_model, detail_list)
            await cls._create_auto_direct_assign_allocations(db, inbound_model, user_id)
            await cls.sync_inbound_detail_assignment_states(
                db,
                [int(detail.id) for detail in inbound_model.detail_list if detail.id is not None],
            )
            affected_mold_ids = await BomService.sync_bom_shortage_by_material_ids(
                db, affected_material_ids, updated_by=user_id
            )
            before_complete_map = await cls._get_mold_material_complete_map(db, affected_mold_ids)
            await BomService.sync_mold_material_complete_by_mold_ids(db, affected_mold_ids, updated_by=user_id)
            await cls._create_material_complete_events(
                db,
                affected_mold_ids,
                before_complete_map,
                material_inbound,
                user_id=user_id,
            )
            await cls._sync_purchase_order_tracking(db, synced_order_detail_ids)
            supplier_delivery_ids = {
                int(detail.supplier_delivery_id) for detail in inbound_model.detail_list if detail.supplier_delivery_id is not None
            }
            if supplier_delivery_ids:
                from module_admin.service.purchase_supplier_delivery_service import PurchaseSupplierDeliveryService

                await PurchaseSupplierDeliveryService.sync_delivery_tracking(db, supplier_delivery_ids)
            if getattr(material_inbound, 'order_id', None) is not None:
                order_row = (
                    await db.execute(
                        select(PurchaseOrder.request_id.label('request_id')).where(
                            PurchaseOrder.id == int(material_inbound.order_id)
                        )
                    )
                ).mappings().first()
                request_id = order_row.get('request_id') if order_row else None
                if request_id is not None:
                    await PurchaseRequestService.sync_status_by_detail_services(db, {int(request_id)})
                    await PurchaseRequestService.refresh_purchase_request_flow_fields(db, int(request_id))
        await cls._sync_entrust_product_shipment_from_material_inbound(db, inbound_model, user_id)
        operator_name = user_name or str(user_id or '系统')
        await cls._send_purchase_inbound_notice(db, material_inbound, inbound_model, operator_name)
        await cls._send_entrust_inbound_notice(db, material_inbound, inbound_model, operator_name)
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
        await cls._send_processor_callback_tasks(db, processor_callback_tasks)
