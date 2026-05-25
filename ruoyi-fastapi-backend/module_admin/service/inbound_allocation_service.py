from datetime import datetime
from decimal import Decimal

from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_admin.dao.inbound_allocation_dao import InboundAllocationDao
from module_admin.entity.do.inbound_allocation_do import InboundAllocation
from module_admin.service.material_inbound_service import MaterialInboundService
from module_admin.service.material_service import MaterialService
from module_admin.entity.vo.inbound_allocation_vo import (
    AllocateToMoldModel,
    DeleteInboundAllocationModel,
    InboundAllocationModel,
    InboundAllocationPageQueryModel,
    ReleaseInboundToFreeStockModel,
)


class InboundAllocationService:
    SOURCE_TYPE_AUTO = 'auto_direct_assign'
    SOURCE_TYPE_MANUAL = 'manual_allocation'
    TARGET_REQUIREMENT_TYPE_BOM = 'bom_requirement'
    TARGET_REQUIREMENT_TYPE_STEEL = 'steel_requirement'
    FREE_STOCK_STATUS = 'free_stock'
    ABNORMAL_FREE_STOCK_STATUS = 'abnormal_free_stock'

    SOURCE_TYPE_LABELS = {
        SOURCE_TYPE_AUTO: '自动归属',
        SOURCE_TYPE_MANUAL: '手工分配',
    }
    TARGET_REQUIREMENT_TYPE_LABELS = {
        TARGET_REQUIREMENT_TYPE_BOM: 'BOM需求',
        TARGET_REQUIREMENT_TYPE_STEEL: '钢料需求',
    }

    @classmethod
    def _enrich_allocation_model(cls, allocation: InboundAllocation | InboundAllocationModel) -> InboundAllocationModel:
        model = allocation if isinstance(allocation, InboundAllocationModel) else InboundAllocationModel.model_validate(allocation, from_attributes=True)
        model.source_type_label = cls.SOURCE_TYPE_LABELS.get(model.source_type or '', model.source_type or '-')
        model.ownership_mode_label = MaterialService.label_ownership_mode(model.ownership_mode_snapshot)
        model.target_requirement_type_label = cls.TARGET_REQUIREMENT_TYPE_LABELS.get(
            model.target_requirement_type or '',
            model.target_requirement_type or '-',
        )
        return model

    @classmethod
    def _enrich_target_requirement_rows(cls, rows: list[dict]) -> list[dict]:
        result: list[dict] = []
        for row in rows or []:
            current = dict(row)
            requirement_type = str(current.get('targetRequirementType') or current.get('target_requirement_type') or '').strip()
            current['targetRequirementTypeLabel'] = cls.TARGET_REQUIREMENT_TYPE_LABELS.get(requirement_type, requirement_type or '-')
            result.append(current)
        return result

    @staticmethod
    async def _rollback_bom_allocations(
        db: AsyncSession, allocations: list[InboundAllocation], user_id: int | None = None
    ) -> None:
        from module_admin.dao.bom_dao import BomDao
        from module_admin.service.bom_service import BomService

        affected_bom_ids: set[int] = set()
        for allocation in allocations:
            if allocation.bom_id is None:
                continue
            bom = await BomDao.get_bom_by_id(db, int(allocation.bom_id))
            if not bom:
                continue
            bom.updated_at = datetime.now()
            if user_id is not None:
                bom.updated_by = user_id
            if bom.id is not None:
                affected_bom_ids.add(int(bom.id))

        if affected_bom_ids:
            await BomService.sync_bom_and_mold_material_complete_by_bom_ids(
                db,
                affected_bom_ids,
                updated_by=user_id,
            )

    @classmethod
    async def get_allocation_list_services(
        cls, db: AsyncSession, query_object: InboundAllocationPageQueryModel, is_page: bool = False
    ) -> PageModel | list[InboundAllocationModel]:
        result = await InboundAllocationDao.get_allocation_list(db, query_object, is_page)
        if isinstance(result, PageModel):
            result.rows = [cls._enrich_allocation_model(item) for item in result.rows]
            return result
        return [cls._enrich_allocation_model(item) for item in result]

    @classmethod
    async def get_allocation_detail_services(cls, db: AsyncSession, allocation_id: int) -> InboundAllocation | None:
        allocation = await InboundAllocationDao.get_allocation_by_id(db, allocation_id)
        return cls._enrich_allocation_model(allocation) if allocation else None

    @classmethod
    async def get_mold_requirements_services(cls, db: AsyncSession, material_id: int, inbound_detail_id: int | None = None) -> list[dict]:
        mold_no = None
        board_part_code = None
        inventory_identity_key = None
        if inbound_detail_id is not None:
            from module_admin.dao.material_inbound_detail_dao import MaterialInboundDetailDao

            inbound_detail = await MaterialInboundDetailDao.get_material_inbound_detail_by_id(db, int(inbound_detail_id))
            if not inbound_detail:
                raise ValueError('入库明细不存在')
            if int(material_id or 0) <= 0 and inbound_detail.material_id is not None:
                material_id = int(inbound_detail.material_id)
            if inbound_detail.material_id is not None and int(inbound_detail.material_id) != int(material_id):
                raise ValueError('入库明细物料与查询物料不一致')
            mold_no = getattr(inbound_detail, 'mold_no', None)
            board_part_code = getattr(inbound_detail, 'board_part_code', None)
            inventory_identity_key = getattr(inbound_detail, 'inventory_identity_key', None)

        rows = await InboundAllocationDao.get_target_requirements(
            db,
            material_id,
            mold_no=mold_no,
            board_part_code=board_part_code,
            inventory_identity_key=inventory_identity_key,
        )
        return cls._enrich_target_requirement_rows(rows)

    @staticmethod
    def _clean_text(value: object) -> str:
        return str(value or '').strip()

    @classmethod
    def _same_text(cls, left: object, right: object) -> bool:
        return cls._clean_text(left).upper() == cls._clean_text(right).upper()

    @classmethod
    def _target_matches_inbound_detail(cls, inbound_detail, allocation: dict) -> bool:
        mold_no = cls._clean_text(getattr(inbound_detail, 'mold_no', None))
        board_part_code = cls._clean_text(getattr(inbound_detail, 'board_part_code', None))
        if not mold_no and not board_part_code:
            return True
        if mold_no and not cls._same_text(allocation.get('mold_no'), mold_no):
            return False
        if board_part_code:
            candidate_part_no = allocation.get('part_no') or allocation.get('board_part_code') or allocation.get('partNo')
            if not candidate_part_no and allocation.get('part_id') == getattr(inbound_detail, 'part_id', None):
                return True
            if not cls._same_text(candidate_part_no, board_part_code):
                return False
        return True

    @classmethod
    async def allocate_to_mold_services(cls, db: AsyncSession, allocate_data: AllocateToMoldModel, user_id: int) -> None:
        from module_admin.dao.bom_dao import BomDao
        from module_admin.dao.material_inbound_detail_dao import MaterialInboundDetailDao
        from module_admin.service.bom_service import BomService

        inbound_detail = await MaterialInboundDetailDao.get_material_inbound_detail_by_id(db, allocate_data.inbound_detail_id)
        if not inbound_detail:
            raise ValueError('入库明细不存在')
        ownership_mode = MaterialService.normalize_ownership_mode(
            getattr(inbound_detail, 'ownership_mode_snapshot', None),
            material_category=getattr(inbound_detail, 'material_category', None),
        )
        if ownership_mode == MaterialService.OWNERSHIP_MODE_DIRECT_ASSIGN:
            raise ValueError('直接归属型物料不进入人工入库分配流程')
        available_quantity = MaterialInboundService._to_decimal(getattr(inbound_detail, 'unassigned_quantity', None))
        if available_quantity <= 0 and getattr(inbound_detail, 'unassigned_quantity', None) is None:
            available_quantity = MaterialInboundService._resolve_detail_effective_quantity(inbound_detail)

        allocations: list[InboundAllocation] = []
        affected_bom_ids: set[int] = set()
        requested_total = Decimal('0')

        for allocation in allocate_data.allocations:
            quantity = Decimal(str(allocation.get('quantity', 0)))
            if quantity <= 0:
                continue
            if not cls._target_matches_inbound_detail(inbound_detail, allocation):
                raise ValueError('分配目标必须匹配当前入库明细的模具编号和零件编号')
            requested_total += quantity

            allocation_entity = InboundAllocation(
                inbound_id=inbound_detail.inbound_id,
                inbound_no=inbound_detail.inbound_no,
                inbound_detail_id=allocate_data.inbound_detail_id,
                source_type=cls.SOURCE_TYPE_MANUAL,
                ownership_mode_snapshot=getattr(inbound_detail, 'ownership_mode_snapshot', None),
                target_requirement_type=allocation.get('target_requirement_type') or (
                    cls.TARGET_REQUIREMENT_TYPE_BOM if allocation.get('bom_id') is not None else None
                ),
                target_requirement_id=allocation.get('target_requirement_id') or allocation.get('bom_id'),
                material_requirement_id=getattr(inbound_detail, 'material_requirement_id', None),
                material_id=inbound_detail.material_id,
                material_no=inbound_detail.material_no,
                material_name=inbound_detail.material_name,
                specification=inbound_detail.specification,
                unit=inbound_detail.unit,
                allocated_quantity=quantity,
                mold_id=allocation.get('mold_id'),
                mold_no=allocation.get('mold_no'),
                mold_name=allocation.get('mold_name'),
                bom_id=allocation.get('bom_id'),
                bom_no=allocation.get('bom_no'),
                part_id=allocation.get('part_id'),
                part_name=allocation.get('part_name'),
                batch_no=inbound_detail.batch_no,
                status=0,
                created_at=datetime.now(),
                created_by=user_id,
            )
            allocations.append(allocation_entity)

            bom_id = allocation.get('bom_id')
            if bom_id is None:
                continue

            bom = await BomDao.get_bom_by_id(db, int(bom_id))
            if not bom:
                continue

            bom.updated_at = datetime.now()
            bom.updated_by = user_id
            if bom.id is not None:
                affected_bom_ids.add(int(bom.id))

        if requested_total > available_quantity:
            raise ValueError(f'分配数量不能超过当前未分配数量 {available_quantity}')

        if allocations:
            await InboundAllocationDao.add_allocations_dao(db, allocations)
            await MaterialInboundService.sync_inbound_detail_assignment_states(
                db,
                [int(allocate_data.inbound_detail_id)],
            )
        if affected_bom_ids:
            await BomService.sync_bom_and_mold_material_complete_by_bom_ids(
                db,
                affected_bom_ids,
                updated_by=user_id,
            )

        await db.commit()

    @classmethod
    async def release_to_free_stock_services(
        cls, db: AsyncSession, release_data: ReleaseInboundToFreeStockModel, user_id: int
    ) -> None:
        from module_admin.dao.material_inbound_detail_dao import MaterialInboundDetailDao
        from module_admin.entity.do.material_batch_do import MaterialBatch
        from module_admin.service.bom_service import BomService

        inbound_detail = await MaterialInboundDetailDao.get_material_inbound_detail_by_id(db, release_data.inbound_detail_id)
        if not inbound_detail:
            raise ValueError('入库明细不存在')

        quantity = Decimal(str(release_data.quantity or 0))
        if quantity <= 0:
            raise ValueError('转空闲数量必须大于0')

        available_quantity = MaterialInboundService._to_decimal(getattr(inbound_detail, 'unassigned_quantity', None))
        if quantity > available_quantity:
            raise ValueError(f'转空闲数量不能超过当前未分配数量{available_quantity}')
        if quantity != available_quantity:
            raise ValueError('当前版本仅支持将未分配余量整体转为空闲料')

        free_status = cls.ABNORMAL_FREE_STOCK_STATUS if release_data.abnormal_flag else cls.FREE_STOCK_STATUS
        reason_text = cls._clean_text(release_data.reason_type)
        remark_text = cls._clean_text(release_data.remark)
        remark_parts = [part for part in [f'转空闲原因:{reason_text}' if reason_text else '', remark_text] if part]
        remark = '；'.join(remark_parts) if remark_parts else getattr(inbound_detail, 'remark', None)

        next_unassigned_quantity = max(Decimal('0'), available_quantity - quantity)
        next_assigned_quantity = MaterialInboundService._to_decimal(getattr(inbound_detail, 'assigned_quantity', None))
        next_status = (
            MaterialInboundService.ASSIGNMENT_STATUS_MIXED
            if next_assigned_quantity > 0
            else free_status
        )

        await MaterialInboundDetailDao.edit_material_inbound_detail_dao(
            db,
            {
                'id': int(release_data.inbound_detail_id),
                'unassigned_quantity': next_unassigned_quantity,
                'assignment_status': next_status,
                'remark': remark,
                'updated_at': datetime.now(),
            },
        )

        await db.execute(
            MaterialBatch.__table__.update()
            .where(MaterialBatch.inbound_detail_id == int(release_data.inbound_detail_id))
            .values(
                unassigned_quantity=next_unassigned_quantity,
                assignment_status=free_status if next_unassigned_quantity <= 0 else MaterialInboundService.ASSIGNMENT_STATUS_PARTIAL,
                remark=remark,
                updated_at=datetime.now(),
            )
        )

        affected_material_ids = {
            int(inbound_detail.material_id)
        } if inbound_detail.material_id is not None else set()
        if affected_material_ids:
            await MaterialInboundService._refresh_material_stock(db, affected_material_ids)
            await BomService.sync_bom_and_mold_material_complete_by_material_ids(
                db,
                affected_material_ids,
                updated_by=user_id,
            )
        await db.commit()

    @classmethod
    async def delete_allocation_services(cls, db: AsyncSession, delete_data: DeleteInboundAllocationModel) -> None:
        allocation_id_list = delete_data.ids.split(',') if delete_data.ids else []
        if allocation_id_list:
            allocation_ids = [int(allocation_id) for allocation_id in allocation_id_list]
            allocations = await InboundAllocationDao.get_allocations_by_ids(db, allocation_ids)
            if any(str(allocation.source_type or '') == cls.SOURCE_TYPE_AUTO for allocation in allocations):
                raise ValueError('自动归属记录不支持在入库分配页面删除')
            await cls._rollback_bom_allocations(db, allocations)
            await InboundAllocationDao.delete_allocation_dao(db, allocation_ids)
            await MaterialInboundService.sync_inbound_detail_assignment_states(
                db,
                [int(allocation.inbound_detail_id) for allocation in allocations if allocation.inbound_detail_id is not None],
            )
            await db.commit()
