from __future__ import annotations

import asyncio
from dataclasses import dataclass
from decimal import Decimal
from typing import Any

import psycopg2
from psycopg2.extras import RealDictCursor
from sqlalchemy import case, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from config.env import ExternalHoursDbConfig
from exceptions.exception import ServiceException
from module_admin.dao.bom_dao import BomDao
from module_admin.dao.material_dao import MaterialDao
from module_admin.dao.material_requirement_dao import MaterialRequirementDao
from module_admin.dao.mold_dao import MoldDao
from module_admin.dao.part_dao import PartDao
from module_admin.entity.do.inbound_allocation_do import InboundAllocation
from module_admin.entity.do.material_requirement_do import MaterialRequirement, MaterialRequirementPartLink
from module_admin.entity.do.purchase_order_detail_do import PurchaseOrderDetail
from module_admin.entity.do.purchase_request_detail_do import PurchaseRequestDetail
from module_admin.entity.do.purchase_request_do import PurchaseRequest
from module_admin.entity.do.purchase_supplier_delivery_do import PurchaseSupplierDelivery, PurchaseSupplierDeliveryDetail
from module_admin.entity.do.work_order_do import WorkOrder
from module_admin.entity.do.work_order_material_reservation_do import WorkOrderMaterialReservation
from module_admin.entity.vo.material_vo import MaterialModel
from module_admin.service.material_service import MaterialService
from module_admin.entity.vo.material_requirement_vo import (
    DeleteMaterialRequirementModel,
    MaterialRequirementCreateModel,
    MaterialRequirementEditModel,
    MaterialRequirementModel,
    MaterialRequirementPartLinkModel,
    MaterialRequirementQueryModel,
    MaterialRequirementSyncResultModel,
)


@dataclass
class RemoteJobSelectionResult:
    job_id: str | None = None
    dwg_file_name: str | None = None
    prt_file_name: str | None = None
    overlap_count: int = 0


class MaterialRequirementService:
    MANUAL_PART_SOURCE = 'manual_part'
    MANUAL_SHARED_GROUP_SOURCE = 'manual_shared_group'
    REMOTE_SHARED_GROUP_SOURCE = 'remote_cost_db_shared_group'
    REMOTE_PART_SOURCE = 'remote_cost_db_part'

    @classmethod
    async def _try_switch_requirement_to_shared_group_by_material(
        cls,
        db: AsyncSession,
        requirement: MaterialRequirement,
        model: MaterialRequirementEditModel,
    ) -> bool:
        material_id = getattr(model, 'material_id', None)
        if material_id is None:
            return False

        selected_material = await MaterialDao.get_by_id(db, int(material_id))
        if not selected_material:
            return False
        if MaterialService.normalize_material_category(getattr(selected_material, 'material_category', None)) != MaterialService.MATERIAL_CATEGORY_STEEL:
            return False

        owner_part_id = getattr(selected_material, 'part_id', None)
        current_part_id = getattr(requirement, 'part_id', None)
        current_mold_id = getattr(requirement, 'mold_id', None)
        if owner_part_id is None or current_part_id is None or current_mold_id is None:
            return False
        if int(owner_part_id) == int(current_part_id):
            return False
        if getattr(selected_material, 'mold_id', None) is not None and int(getattr(selected_material, 'mold_id')) != int(current_mold_id):
            raise ServiceException('所选已有物料不属于当前模具')

        owner_part = await PartDao.get_part_by_id(db, int(owner_part_id))
        current_part = await PartDao.get_part_by_id(db, int(current_part_id))
        if not owner_part or not current_part:
            return False

        owner_part_no = cls._clean(getattr(owner_part, 'part_no', None))
        owner_part_name = cls._clean(getattr(owner_part, 'part_name', None))
        current_part_no = cls._clean(getattr(current_part, 'part_no', None))
        current_part_name = cls._clean(getattr(current_part, 'part_name', None))
        if not owner_part_no or not current_part_no:
            return False

        mold_requirement_rows = await MaterialRequirementDao.list_requirements_by_mold_id(db, int(current_mold_id))
        owner_requirement = next(
            (
                row for row in mold_requirement_rows
                if getattr(row, 'id', None) != getattr(requirement, 'id', None)
                and getattr(row, 'part_id', None) is not None
                and int(getattr(row, 'part_id')) == int(owner_part_id)
                and getattr(row, 'material_id', None) is not None
                and int(getattr(row, 'material_id')) == int(material_id)
                and int(getattr(row, 'is_deleted', 0) or 0) == 0
            ),
            None,
        )
        if owner_requirement is None:
            return False

        owner_quantity = cls._parse_decimal(getattr(owner_requirement, 'quantity', None)) or Decimal('1')
        owner_payload = {
            'scope_type': 'shared_group',
            'shared_group_code': owner_part_no,
            'board_part_code': owner_part_no,
            'board_part_name': owner_part_name,
            'source_type': cls.MANUAL_SHARED_GROUP_SOURCE,
            'updated_by': model.updated_by,
        }
        await MaterialRequirementDao.edit_requirement_dao(db, int(owner_requirement.id), owner_payload)
        await db.execute(
            update(MaterialRequirementPartLink)
            .where(
                MaterialRequirementPartLink.requirement_id == int(owner_requirement.id),
                MaterialRequirementPartLink.is_deleted == 0,
            )
            .values(
                part_id=int(owner_part_id),
                source_part_code=owner_part_no,
                source_part_name=owner_part_name,
                share_ratio=Decimal('1.0000'),
                required_quantity=owner_quantity,
                updated_by=model.updated_by,
            )
        )

        current_payload = {
            'scope_type': 'shared_group',
            'shared_group_code': owner_part_no,
            'board_part_code': owner_part_no,
            'board_part_name': owner_part_name,
            'source_type': cls.MANUAL_SHARED_GROUP_SOURCE,
            'material_id': int(material_id),
            'material_no': getattr(selected_material, 'material_no', None),
            'material_name': getattr(selected_material, 'material_name', None),
            'material_category': MaterialService.normalize_material_category(getattr(selected_material, 'material_category', None)),
            'material_specification': getattr(selected_material, 'specification', None),
            'unit': cls._clean(model.unit) or getattr(selected_material, 'unit', None) or getattr(requirement, 'unit', None),
            'inventory_identity_key': getattr(owner_requirement, 'inventory_identity_key', None),
            'board_type_label': cls._build_board_type_label('shared_group'),
            'length': getattr(owner_requirement, 'length', None),
            'width': getattr(owner_requirement, 'width', None),
            'height': getattr(owner_requirement, 'height', None),
            'weight': getattr(owner_requirement, 'weight', None),
            'quantity': Decimal('0'),
            'remark': model.remark,
            'updated_by': model.updated_by,
        }
        await MaterialRequirementDao.edit_requirement_dao(db, model.id, current_payload)
        await db.execute(
            update(MaterialRequirementPartLink)
            .where(
                MaterialRequirementPartLink.requirement_id == model.id,
                MaterialRequirementPartLink.is_deleted == 0,
            )
            .values(
                part_id=int(current_part_id),
                source_part_code=current_part_no,
                source_part_name=current_part_name,
                share_ratio=Decimal('0.0000'),
                required_quantity=Decimal('0'),
                updated_by=model.updated_by,
            )
        )

        old_material_id = getattr(requirement, 'material_id', None)
        if old_material_id is not None and int(old_material_id) != int(material_id):
            usage_by_requirement = [
                row for row in mold_requirement_rows
                if getattr(row, 'id', None) != getattr(requirement, 'id', None)
                and getattr(row, 'material_id', None) is not None
                and int(getattr(row, 'material_id')) == int(old_material_id)
                and int(getattr(row, 'is_deleted', 0) or 0) == 0
            ]
            usage_by_bom = await BomDao.get_boms_by_material_ids(db, [int(old_material_id)])
            cleanup_summary = await MaterialDao.get_cleanup_relation_summary(db, [int(old_material_id)])
            old_material_summary = cleanup_summary.get(int(old_material_id), {})
            old_material = await MaterialDao.get_by_id(db, int(old_material_id))
            old_stock_quantity = cls._parse_decimal(getattr(old_material, 'stock_quantity', None)) or Decimal('0')
            reusable_old_material = (
                old_material is not None
                and old_stock_quantity <= 0
                and not usage_by_requirement
                and not usage_by_bom
                and int(old_material_summary.get('total_usage_count', 0) or 0) == 0
                and int(old_material_summary.get('material_supplier_count', 0) or 0) == 0
                and int(old_material_summary.get('material_requirement_count', 0) or 0) <= 1
            )
            if reusable_old_material:
                await MaterialDao.edit(
                    db,
                    {
                        'id': int(old_material_id),
                        'material_name': getattr(selected_material, 'material_name', None),
                        'category': MaterialService.label_material_category(
                            MaterialService.normalize_material_category(getattr(selected_material, 'material_category', None))
                        ),
                        'material_type': MaterialService.MATERIAL_TYPE_CUSTOM,
                        'material_category': MaterialService.normalize_material_category(getattr(selected_material, 'material_category', None)),
                        'inventory_mode': MaterialService.INVENTORY_MODE_BY_INSTANCE,
                        'ownership_mode': MaterialService.OWNERSHIP_MODE_DIRECT_ASSIGN,
                        'is_standard': 0,
                        'mold_id': int(current_mold_id),
                        'part_id': int(current_part_id),
                        'inventory_identity_key': getattr(owner_requirement, 'inventory_identity_key', None),
                        'specification': getattr(selected_material, 'specification', None),
                        'unit': cls._clean(model.unit) or getattr(selected_material, 'unit', None) or getattr(requirement, 'unit', None),
                        'remark': model.remark,
                        'updated_by': model.updated_by,
                    },
                )
                current_payload['material_id'] = int(old_material_id)
                current_payload['material_no'] = getattr(old_material, 'material_no', None)
                await MaterialRequirementDao.edit_requirement_dao(db, model.id, current_payload)
            elif not usage_by_requirement and not usage_by_bom:
                await MaterialDao.delete(db, [int(old_material_id)])

        duplicate_boms = [
            bom for bom in await BomDao.get_boms_by_material_ids(db, [int(material_id)])
            if getattr(bom, 'mold_id', None) is not None
            and getattr(bom, 'part_id', None) is not None
            and int(getattr(bom, 'mold_id')) == int(current_mold_id)
            and int(getattr(bom, 'part_id')) == int(current_part_id)
        ]
        if duplicate_boms:
            await BomDao.delete_bom_dao(
                db,
                [int(getattr(bom, 'id')) for bom in duplicate_boms if getattr(bom, 'id', None) is not None],
            )

        material_identity_key = cls._build_scoped_inventory_identity_key(
            inventory_identity_key=cls._build_inventory_identity_key(
                material_no=cls._clean(getattr(selected_material, 'material_name', None)),
                scope_type='shared_group',
                shared_group_code=owner_part_no,
                board_part_code=owner_part_no,
                length=cls._parse_decimal(getattr(owner_requirement, 'length', None)),
                width=cls._parse_decimal(getattr(owner_requirement, 'width', None)),
                height=cls._parse_decimal(getattr(owner_requirement, 'height', None)),
            ),
            mold_id=int(current_mold_id),
            part_id=int(owner_part_id),
        )
        await MaterialDao.edit(
            db,
            {
                'id': int(material_id),
                'inventory_identity_key': material_identity_key,
                'part_id': int(owner_part_id),
            },
        )
        await db.commit()
        return True

    @classmethod
    async def create_requirement_services(
        cls,
        db: AsyncSession,
        model: MaterialRequirementCreateModel,
    ) -> None:
        mold = await MoldDao.get_mold_by_id(db, model.mold_id)
        if not mold:
            raise ServiceException('模具不存在')

        part = await PartDao.get_part_by_id(db, model.part_id)
        if not part or int(getattr(part, 'is_deleted', 0) or 0) == 1:
            raise ServiceException('零件不存在')

        part_mold_id = getattr(part, 'mold_id', None)
        if part_mold_id is not None and int(part_mold_id) != int(model.mold_id):
            raise ServiceException('所选零件不属于当前模具')

        scope_type = cls._clean(model.scope_type) or 'part'
        part_no = cls._clean(getattr(part, 'part_no', None))
        part_name = cls._clean(getattr(part, 'part_name', None))
        length = cls._parse_decimal(getattr(part, 'length', None))
        width = cls._parse_decimal(getattr(part, 'width', None))
        height = cls._parse_decimal(getattr(part, 'height', None))
        material_name = cls._clean(model.material_name)

        snapshot = cls._build_requirement_snapshot(
            material_name=material_name,
            scope_type=scope_type,
            shared_group_code=None,
            board_part_code=part_no,
            length=length,
            width=width,
            height=height,
        )
        material = await cls._ensure_material_master_for_requirement(
            db,
            mold_id=model.mold_id,
            part_id=model.part_id,
            material_name=snapshot['material_name'],
            material_category=model.material_category or snapshot['material_category'],
            inventory_identity_key=snapshot['inventory_identity_key'],
            length=snapshot['length'],
            width=snapshot['width'],
            height=snapshot['height'],
            unit=cls._clean(model.unit) or snapshot['unit'],
            created_by=model.created_by,
            remark=model.remark,
        )
        requirement = await MaterialRequirementDao.add_requirement_dao(
            db,
            {
                'mold_id': model.mold_id,
                'part_id': model.part_id,
                'scope_type': scope_type,
                'source_type': cls.MANUAL_PART_SOURCE,
                'board_part_code': part_no,
                'board_part_name': part_name,
                'material_id': int(material.id),
                'material_no': material.material_no,
                'material_name': snapshot['material_name'],
                'material_category': MaterialService.normalize_material_category(
                    model.material_category or snapshot['material_category']
                ),
                'material_specification': material.specification,
                'unit': cls._clean(model.unit) or snapshot['unit'],
                'board_type_label': snapshot['board_type_label'],
                'inventory_identity_key': snapshot['inventory_identity_key'],
                'length': snapshot['length'],
                'width': snapshot['width'],
                'height': snapshot['height'],
                'quantity': cls._parse_decimal(model.quantity),
                'remark': model.remark,
                'created_by': model.created_by,
            },
        )
        await MaterialRequirementDao.add_requirement_part_link_dao(
            db,
            {
                'requirement_id': int(requirement.id),
                'part_id': model.part_id,
                'source_part_code': part_no,
                'source_part_name': part_name,
                'share_ratio': Decimal('1.0000'),
                'required_quantity': cls._parse_decimal(model.quantity),
                'created_by': model.created_by,
            },
        )
        await db.commit()

    @classmethod
    async def sync_shared_group_requirements_by_mold_services(
        cls,
        db: AsyncSession,
        mold_id: int,
        current_user_id: int | None = None,
    ) -> MaterialRequirementSyncResultModel:
        mold = await MoldDao.get_mold_by_id(db, mold_id)
        if not mold:
            raise ServiceException('关联模具不存在')

        mold_no = str(getattr(mold, 'mold_no', '') or '').strip()
        if not mold_no:
            raise ServiceException('当前模具缺少模具编号，无法同步共料需求')

        parts = await PartDao.get_part_list_by_mold_id(db, mold_id)
        part_map = {
            str(getattr(item, 'part_no', '') or '').strip().upper(): item
            for item in parts
            if str(getattr(item, 'part_no', '') or '').strip()
        }
        part_nos = list(part_map.keys())

        await MaterialRequirementDao.hard_delete_by_mold_source_types(
            db,
            mold_id,
            [cls.REMOTE_SHARED_GROUP_SOURCE, cls.REMOTE_PART_SOURCE],
        )

        if not part_nos:
            await db.commit()
            return MaterialRequirementSyncResultModel(
                mold_id=mold_id,
                mold_no=mold_no,
                total_group_count=0,
                synced_requirement_count=0,
                linked_part_count=0,
                message='当前模具下暂无零件，已清理旧共料需求',
            )

        remote_job = await asyncio.to_thread(cls._select_best_remote_job, mold_no, part_nos)
        if not remote_job.job_id:
            await db.commit()
            return MaterialRequirementSyncResultModel(
                mold_id=mold_id,
                mold_no=mold_no,
                total_group_count=0,
                synced_requirement_count=0,
                linked_part_count=0,
                message='远端成本核算库未匹配到对应 job_id',
            )

        remote_rows = await asyncio.to_thread(cls._fetch_remote_job_rows, remote_job.job_id)
        part_rows: list[dict[str, Any]] = []
        groups: dict[str, dict[str, Any]] = {}
        for row in remote_rows:
            part_code = cls._clean(row.get('part_code'))
            if not part_code:
                continue
            normalized_part_code = part_code.upper()
            group_code = cls._clean(row.get('shared_group_code'))
            normalized_group_code = group_code.upper() if group_code else None

            if normalized_group_code:
                group = groups.setdefault(
                    normalized_group_code,
                    {
                        'members': [],
                        'board': None,
                        'has_local_part': False,
                    },
                )
                if normalized_part_code in part_nos:
                    group['has_local_part'] = True
                if normalized_part_code == normalized_group_code:
                    current_board = group.get('board')
                    if current_board is None or cls._score_board_candidate(row) > cls._score_board_candidate(current_board):
                        group['board'] = row
                else:
                    group['members'].append(row)
                continue

            if normalized_part_code in part_nos:
                part_rows.append(row)

        for row in remote_rows:
            part_code = cls._clean(row.get('part_code'))
            if not part_code:
                continue
            normalized_part_code = part_code.upper()
            group = groups.get(normalized_part_code)
            if not group:
                continue
            current_board = group.get('board')
            if current_board is None or cls._score_board_candidate(row) > cls._score_board_candidate(current_board):
                group['board'] = row
            if normalized_part_code in part_nos:
                group['has_local_part'] = True

        relevant_groups: dict[str, dict[str, Any]] = {}
        for group_code, group_data in groups.items():
            board_part_code = cls._clean((group_data.get('board') or {}).get('part_code'))
            board_is_local = bool(board_part_code and board_part_code.upper() in part_nos)
            member_has_local = any(
                cls._clean(item.get('part_code')) and cls._clean(item.get('part_code')).upper() in part_nos
                for item in (group_data.get('members') or [])
            )
            if group_data.get('has_local_part') or board_is_local or member_has_local:
                relevant_groups[group_code] = group_data

        board_part_codes = {
            cls._clean((group_data.get('board') or {}).get('part_code')).upper()
            for group_data in relevant_groups.values()
            if cls._clean((group_data.get('board') or {}).get('part_code'))
        }

        requirement_count = 0
        part_requirement_count = 0
        shared_requirement_count = 0
        linked_part_count = 0

        for row in part_rows:
            part_code = cls._clean(row.get('part_code'))
            if (part_code or '').upper() in board_part_codes:
                continue
            local_part = part_map.get((part_code or '').upper())
            if not local_part:
                continue
            requirement_snapshot = cls._build_requirement_snapshot(
                material_name=cls._clean(row.get('material')),
                scope_type='part',
                shared_group_code=None,
                board_part_code=part_code,
                length=cls._parse_decimal(row.get('length_mm')),
                width=cls._parse_decimal(row.get('width_mm')),
                height=cls._parse_decimal(row.get('thickness_mm')),
            )
            material = await cls._ensure_material_master_for_requirement(
                db,
                mold_id=mold_id,
                part_id=int(getattr(local_part, 'id')),
                material_name=requirement_snapshot['material_name'],
                material_category=requirement_snapshot['material_category'],
                inventory_identity_key=requirement_snapshot['inventory_identity_key'],
                length=requirement_snapshot['length'],
                width=requirement_snapshot['width'],
                height=requirement_snapshot['height'],
                unit=requirement_snapshot['unit'],
                created_by=current_user_id,
                remark=cls._build_part_requirement_remark(remote_job, row),
            )
            requirement = await MaterialRequirementDao.add_requirement_dao(
                db,
                {
                    'mold_id': mold_id,
                    'part_id': int(getattr(local_part, 'id')),
                    'scope_type': 'part',
                    'source_type': cls.REMOTE_PART_SOURCE,
                    'source_job_id': remote_job.job_id,
                    'source_subgraph_id': cls._clean(row.get('subgraph_id')),
                    'board_part_code': part_code,
                    'board_part_name': cls._clean(row.get('part_name')),
                    'material_id': int(material.id),
                    'material_no': material.material_no,
                    'material_name': requirement_snapshot['material_name'],
                    'material_category': requirement_snapshot['material_category'],
                    'material_specification': material.specification,
                    'unit': requirement_snapshot['unit'],
                    'board_type_label': requirement_snapshot['board_type_label'],
                    'inventory_identity_key': requirement_snapshot['inventory_identity_key'],
                    'length': requirement_snapshot['length'],
                    'width': requirement_snapshot['width'],
                    'height': requirement_snapshot['height'],
                    'weight': cls._parse_decimal(row.get('calculated_weight_kg')),
                    'quantity': cls._parse_decimal(row.get('quantity')),
                    'remark': cls._build_part_requirement_remark(remote_job, row),
                    'created_by': current_user_id,
                },
            )
            requirement_count += 1
            part_requirement_count += 1
            await MaterialRequirementDao.add_requirement_part_link_dao(
                db,
                {
                    'requirement_id': int(requirement.id),
                    'part_id': int(getattr(local_part, 'id')),
                    'source_part_code': part_code,
                    'source_part_name': cls._clean(row.get('part_name')),
                    'share_ratio': Decimal('1.0000'),
                    'required_quantity': cls._parse_decimal(row.get('quantity')),
                    'created_by': current_user_id,
                },
            )
            linked_part_count += 1

        for group_code, group_data in relevant_groups.items():
            board_row = group_data.get('board') or {}
            members = group_data.get('members') or []
            board_part_code = cls._clean(board_row.get('part_code')) or group_code
            board_local_part = part_map.get((board_part_code or '').upper())
            board_part_name = cls._clean(board_row.get('part_name')) or cls._clean(getattr(board_local_part, 'part_name', None))
            first_material = next(
                (cls._clean(item.get('material')) for item in [board_row, *members] if cls._clean(item.get('material'))),
                None,
            )
            requirement_snapshot = cls._build_requirement_snapshot(
                material_name=first_material,
                scope_type='shared_group',
                shared_group_code=group_code,
                board_part_code=board_part_code,
                length=cls._parse_decimal(board_row.get('length_mm')),
                width=cls._parse_decimal(board_row.get('width_mm')),
                height=cls._parse_decimal(board_row.get('thickness_mm')),
            )
            shared_remark = cls._build_requirement_remark(remote_job, board_row, members)
            board_quantity = cls._parse_decimal(board_row.get('quantity'))
            board_weight = cls._parse_decimal(board_row.get('calculated_weight_kg'))

            target_entries: list[dict[str, Any]] = []
            linked_part_codes: set[str] = set()

            if board_local_part and board_part_code:
                target_entries.append(
                    {
                        'part': board_local_part,
                        'part_code': board_part_code,
                        'part_name': board_part_name,
                        'source_row': board_row,
                        'quantity': board_quantity,
                        'weight': board_weight,
                        'share_ratio': None,
                    }
                )
                linked_part_codes.add(board_part_code.upper())

            for member in members:
                part_code = cls._clean(member.get('part_code'))
                local_part = part_map.get((part_code or '').upper())
                if not local_part:
                    continue
                normalized_part_code = (part_code or '').upper()
                if normalized_part_code in linked_part_codes:
                    continue
                target_entries.append(
                    {
                        'part': local_part,
                        'part_code': part_code,
                        'part_name': cls._clean(member.get('part_name')) or cls._clean(getattr(local_part, 'part_name', None)),
                        'source_row': member,
                        'quantity': Decimal('0'),
                        'weight': board_weight,
                        'share_ratio': None,
                    }
                )
                linked_part_codes.add(normalized_part_code)

            if not board_local_part and target_entries:
                target_entries[0]['quantity'] = board_quantity

            if not target_entries:
                material = await cls._ensure_material_master_for_requirement(
                    db,
                    mold_id=mold_id,
                    part_id=None,
                    material_name=requirement_snapshot['material_name'],
                    material_category=requirement_snapshot['material_category'],
                    inventory_identity_key=requirement_snapshot['inventory_identity_key'],
                    length=requirement_snapshot['length'],
                    width=requirement_snapshot['width'],
                    height=requirement_snapshot['height'],
                    unit=requirement_snapshot['unit'],
                    created_by=current_user_id,
                    remark=shared_remark,
                )
                await MaterialRequirementDao.add_requirement_dao(
                    db,
                    {
                        'mold_id': mold_id,
                        'scope_type': 'shared_group',
                        'shared_group_code': group_code,
                        'source_type': cls.REMOTE_SHARED_GROUP_SOURCE,
                        'source_job_id': remote_job.job_id,
                        'source_subgraph_id': cls._clean(board_row.get('subgraph_id')),
                        'board_part_code': board_part_code,
                        'board_part_name': board_part_name,
                        'material_id': int(material.id),
                        'material_no': material.material_no,
                        'material_name': requirement_snapshot['material_name'],
                        'material_category': requirement_snapshot['material_category'],
                        'material_specification': material.specification,
                        'unit': requirement_snapshot['unit'],
                        'board_type_label': requirement_snapshot['board_type_label'],
                        'inventory_identity_key': requirement_snapshot['inventory_identity_key'],
                        'length': requirement_snapshot['length'],
                        'width': requirement_snapshot['width'],
                        'height': requirement_snapshot['height'],
                        'weight': board_weight,
                        'quantity': board_quantity,
                        'remark': shared_remark,
                        'created_by': current_user_id,
                    },
                )
                requirement_count += 1
                shared_requirement_count += 1
                continue

            for target_entry in target_entries:
                local_part = target_entry['part']
                local_part_id = int(getattr(local_part, 'id'))
                material = await cls._ensure_material_master_for_requirement(
                    db,
                    mold_id=mold_id,
                    part_id=local_part_id,
                    material_name=requirement_snapshot['material_name'],
                    material_category=requirement_snapshot['material_category'],
                    inventory_identity_key=requirement_snapshot['inventory_identity_key'],
                    length=requirement_snapshot['length'],
                    width=requirement_snapshot['width'],
                    height=requirement_snapshot['height'],
                    unit=requirement_snapshot['unit'],
                    created_by=current_user_id,
                    remark=shared_remark,
                )
                requirement = await MaterialRequirementDao.add_requirement_dao(
                    db,
                    {
                        'mold_id': mold_id,
                        'part_id': local_part_id,
                        'scope_type': 'shared_group',
                        'shared_group_code': group_code,
                        'source_type': cls.REMOTE_SHARED_GROUP_SOURCE,
                        'source_job_id': remote_job.job_id,
                        'source_subgraph_id': cls._clean(target_entry['source_row'].get('subgraph_id')) or cls._clean(board_row.get('subgraph_id')),
                        'board_part_code': board_part_code,
                        'board_part_name': board_part_name,
                        'material_id': int(material.id),
                        'material_no': material.material_no,
                        'material_name': requirement_snapshot['material_name'],
                        'material_category': requirement_snapshot['material_category'],
                        'material_specification': material.specification,
                        'unit': requirement_snapshot['unit'],
                        'board_type_label': requirement_snapshot['board_type_label'],
                        'inventory_identity_key': requirement_snapshot['inventory_identity_key'],
                        'length': requirement_snapshot['length'],
                        'width': requirement_snapshot['width'],
                        'height': requirement_snapshot['height'],
                        'weight': target_entry['weight'],
                        'quantity': target_entry['quantity'],
                        'remark': shared_remark,
                        'created_by': current_user_id,
                    },
                )
                requirement_count += 1
                shared_requirement_count += 1

                await MaterialRequirementDao.add_requirement_part_link_dao(
                    db,
                    {
                        'requirement_id': int(requirement.id),
                        'part_id': local_part_id,
                        'source_part_code': target_entry['part_code'],
                        'source_part_name': target_entry['part_name'],
                        'share_ratio': target_entry['share_ratio'],
                        'required_quantity': target_entry['quantity'],
                        'created_by': current_user_id,
                    },
                )
                linked_part_count += 1

        await db.commit()
        return MaterialRequirementSyncResultModel(
            mold_id=mold_id,
            mold_no=mold_no,
            source_job_id=remote_job.job_id,
            total_group_count=len(relevant_groups),
            synced_requirement_count=requirement_count,
            linked_part_count=linked_part_count,
            message=f'物料需求同步完成：独占料 {part_requirement_count} 条，共料组 {shared_requirement_count} 条',
        )

    @classmethod
    async def get_requirement_list_by_mold_id_services(
        cls,
        db: AsyncSession,
        mold_id: int,
    ) -> list[MaterialRequirementModel]:
        requirement_rows = await MaterialRequirementDao.list_requirements_by_mold_id(db, mold_id)
        if not requirement_rows:
            return []
        requirement_ids = [int(item.id) for item in requirement_rows if getattr(item, 'id', None) is not None]
        purchase_state_map = await cls._build_requirement_purchase_state_map(db, requirement_ids)
        link_rows = await MaterialRequirementDao.list_links_by_requirement_ids(db, requirement_ids)
        link_map: dict[int, list[MaterialRequirementPartLinkModel]] = {}
        for row in link_rows:
            requirement_id = int(row.get('requirement_id'))
            link_map.setdefault(requirement_id, []).append(MaterialRequirementPartLinkModel.model_validate(row))

        result: list[MaterialRequirementModel] = []
        for row in requirement_rows:
            payload = {**row.__dict__}
            payload.pop('_sa_instance_state', None)
            payload.update(purchase_state_map.get(int(row.id), {}))
            payload['linked_parts'] = link_map.get(int(row.id), [])
            result.append(MaterialRequirementModel.model_validate(payload))
        return cls._dedupe_requirement_models(result)

    @classmethod
    async def get_requirement_list_services(
        cls,
        db: AsyncSession,
        query_object: MaterialRequirementQueryModel,
    ) -> list[MaterialRequirementModel]:
        requirement_rows = await MaterialRequirementDao.list_requirements(
            db,
            mold_id=query_object.mold_id,
            material_name=query_object.material_name,
            material_category=query_object.material_category,
            shared_group_code=query_object.shared_group_code,
            scope_type=query_object.scope_type,
        )
        if not requirement_rows:
            return []
        requirement_ids = [int(item['id']) for item in requirement_rows if item.get('id') is not None]
        purchase_state_map = await cls._build_requirement_purchase_state_map(db, requirement_ids)
        link_rows = await MaterialRequirementDao.list_links_by_requirement_ids(db, requirement_ids)
        link_map: dict[int, list[MaterialRequirementPartLinkModel]] = {}
        for row in link_rows:
            requirement_id = int(row.get('requirement_id'))
            link_map.setdefault(requirement_id, []).append(MaterialRequirementPartLinkModel.model_validate(row))

        result: list[MaterialRequirementModel] = []
        for row in requirement_rows:
            row.update(purchase_state_map.get(int(row['id']), {}))
            row['linked_parts'] = link_map.get(int(row['id']), [])
            result.append(MaterialRequirementModel.model_validate(row))
        return cls._dedupe_requirement_models(result)

    @classmethod
    async def get_requirement_detail_services(
        cls,
        db: AsyncSession,
        requirement_id: int,
    ) -> MaterialRequirementModel | None:
        requirement = await MaterialRequirementDao.get_requirement_by_id(db, requirement_id)
        if not requirement:
            return None
        links = await MaterialRequirementDao.list_links_by_requirement_ids(db, [requirement_id])
        purchase_state_map = await cls._build_requirement_purchase_state_map(db, [requirement_id])
        payload = {**requirement.__dict__}
        payload.pop('_sa_instance_state', None)
        payload.update(purchase_state_map.get(requirement_id, {}))
        payload['linked_parts'] = [MaterialRequirementPartLinkModel.model_validate(item) for item in links]
        return MaterialRequirementModel.model_validate(payload)

    @classmethod
    async def _build_requirement_purchase_state_map(
        cls,
        db: AsyncSession,
        requirement_ids: list[int],
    ) -> dict[int, dict[str, Any]]:
        normalized_ids = sorted({int(item) for item in requirement_ids if item is not None})
        if not normalized_ids:
            return {}

        def zero_map() -> dict[int, Decimal]:
            return {requirement_id: Decimal('0') for requirement_id in normalized_ids}

        assigned_map = zero_map()
        active_assigned_map = zero_map()
        reserved_map = zero_map()
        requested_map = zero_map()
        ordered_map = zero_map()
        quantity_map = zero_map()
        expected_date_map: dict[int, Any] = {requirement_id: None for requirement_id in normalized_ids}

        quantity_rows = (
            await db.execute(
                select(MaterialRequirement.id, MaterialRequirement.quantity).where(MaterialRequirement.id.in_(normalized_ids))
            )
        ).all()
        for requirement_id, quantity in quantity_rows:
            if requirement_id is not None:
                quantity_map[int(requirement_id)] = cls._parse_decimal(quantity) or Decimal('0')

        allocation_rows = (
            await db.execute(
                select(
                    InboundAllocation.material_requirement_id,
                    func.coalesce(func.sum(InboundAllocation.allocated_quantity), 0).label('assigned_quantity'),
                    func.coalesce(
                        func.sum(
                            case(
                                (func.coalesce(InboundAllocation.status, 0) == 0, InboundAllocation.allocated_quantity),
                                else_=0,
                            )
                        ),
                        0,
                    ).label('active_assigned_quantity'),
                ).where(
                    InboundAllocation.material_requirement_id.in_(normalized_ids),
                ).group_by(InboundAllocation.material_requirement_id)
            )
        ).all()
        for requirement_id, assigned_quantity, active_assigned_quantity in allocation_rows:
            if requirement_id is not None:
                assigned_map[int(requirement_id)] = cls._parse_decimal(assigned_quantity) or Decimal('0')
                active_assigned_map[int(requirement_id)] = cls._parse_decimal(active_assigned_quantity) or Decimal('0')

        reservation_rows = (
            await db.execute(
                select(
                    WorkOrderMaterialReservation.material_requirement_id,
                    func.coalesce(
                        func.sum(
                            func.greatest(
                                0,
                                func.coalesce(WorkOrderMaterialReservation.reserved_quantity, 0)
                                - func.coalesce(WorkOrderMaterialReservation.released_quantity, 0),
                            )
                        ),
                        0,
                    ).label('reserved_quantity'),
                )
                .join(WorkOrder, WorkOrder.id == WorkOrderMaterialReservation.work_order_id)
                .where(
                    WorkOrderMaterialReservation.material_requirement_id.in_(normalized_ids),
                    WorkOrderMaterialReservation.is_deleted == 0,
                    WorkOrderMaterialReservation.reservation_status == 0,
                    WorkOrder.is_deleted == 0,
                    func.coalesce(WorkOrder.status, -1) != 4,
                ).group_by(WorkOrderMaterialReservation.material_requirement_id)
            )
        ).all()
        for requirement_id, reserved_quantity in reservation_rows:
            if requirement_id is not None:
                reserved_map[int(requirement_id)] = cls._parse_decimal(reserved_quantity) or Decimal('0')

        request_rows = (
            await db.execute(
                select(
                    PurchaseRequestDetail.material_requirement_id,
                    func.coalesce(func.sum(PurchaseRequestDetail.quantity), 0).label('requested_quantity'),
                )
                .join(PurchaseRequest, PurchaseRequestDetail.request_id == PurchaseRequest.id)
                .where(
                    PurchaseRequestDetail.material_requirement_id.in_(normalized_ids),
                    PurchaseRequest.status != 4,
                )
                .group_by(PurchaseRequestDetail.material_requirement_id)
            )
        ).all()
        for requirement_id, requested_quantity in request_rows:
            if requirement_id is not None:
                requested_map[int(requirement_id)] = cls._parse_decimal(requested_quantity) or Decimal('0')

        order_rows = (
            await db.execute(
                select(
                    PurchaseRequestDetail.material_requirement_id,
                    func.coalesce(func.sum(PurchaseOrderDetail.quantity), 0).label('ordered_quantity'),
                    func.max(PurchaseOrderDetail.latest_expected_date).label('expected_date'),
                )
                .select_from(PurchaseOrderDetail)
                .join(PurchaseRequestDetail, PurchaseOrderDetail.request_detail_id == PurchaseRequestDetail.id)
                .where(PurchaseRequestDetail.material_requirement_id.in_(normalized_ids))
                .group_by(PurchaseRequestDetail.material_requirement_id)
            )
        ).all()
        for requirement_id, ordered_quantity, expected_date in order_rows:
            if requirement_id is not None:
                ordered_map[int(requirement_id)] = cls._parse_decimal(ordered_quantity) or Decimal('0')
                expected_date_map[int(requirement_id)] = expected_date

        supplier_delivery_rows = (
            await db.execute(
                select(
                    PurchaseRequestDetail.material_requirement_id,
                    func.max(PurchaseSupplierDelivery.expected_arrival_time).label('expected_date'),
                )
                .select_from(PurchaseSupplierDeliveryDetail)
                .join(PurchaseOrderDetail, PurchaseSupplierDeliveryDetail.purchase_order_detail_id == PurchaseOrderDetail.id)
                .join(PurchaseRequestDetail, PurchaseOrderDetail.request_detail_id == PurchaseRequestDetail.id)
                .join(PurchaseSupplierDelivery, PurchaseSupplierDelivery.id == PurchaseSupplierDeliveryDetail.delivery_id)
                .where(
                    PurchaseRequestDetail.material_requirement_id.in_(normalized_ids),
                    func.coalesce(PurchaseSupplierDelivery.is_deleted, 0) != 1,
                    func.coalesce(PurchaseSupplierDelivery.status, '') != 'cancelled',
                )
                .group_by(PurchaseRequestDetail.material_requirement_id)
            )
        ).all()
        for requirement_id, expected_date in supplier_delivery_rows:
            if requirement_id is not None and expected_date is not None:
                expected_date_map[int(requirement_id)] = expected_date

        result: dict[int, dict[str, Any]] = {}
        for requirement_id in normalized_ids:
            required_quantity = quantity_map.get(requirement_id, Decimal('0'))
            assigned_quantity = assigned_map.get(requirement_id, Decimal('0'))
            active_assigned_quantity = active_assigned_map.get(requirement_id, Decimal('0'))
            reserved_quantity = reserved_map.get(requirement_id, Decimal('0'))
            available_quantity = max(Decimal('0'), active_assigned_quantity - reserved_quantity)
            fulfilled_quantity = max(assigned_quantity, reserved_quantity)
            requested_quantity = requested_map.get(requirement_id, Decimal('0'))
            ordered_quantity = ordered_map.get(requirement_id, Decimal('0'))
            shortage_quantity = max(Decimal('0'), required_quantity - fulfilled_quantity)
            open_purchase_quantity = max(Decimal('0'), max(requested_quantity, ordered_quantity) - fulfilled_quantity)
            pending_purchase_quantity = max(Decimal('0'), shortage_quantity - open_purchase_quantity)
            if shortage_quantity <= 0:
                if ordered_quantity > 0:
                    purchase_status = '已下单'
                elif requested_quantity > 0:
                    purchase_status = '已请购'
                else:
                    purchase_status = '库存充足'
            elif pending_purchase_quantity <= 0:
                purchase_status = '已请购'
            elif ordered_quantity > 0:
                purchase_status = '已下单'
            elif requested_quantity > 0:
                purchase_status = '已请购'
            else:
                purchase_status = '待采购'

            result[requirement_id] = {
                'stock_quantity': assigned_quantity,
                'assigned_quantity': assigned_quantity,
                'allocated_quantity': assigned_quantity,
                'available_quantity': available_quantity,
                'unassigned_quantity': Decimal('0'),
                'reserved_quantity': reserved_quantity,
                'shortage_quantity': shortage_quantity,
                'requested_quantity': requested_quantity,
                'ordered_quantity': ordered_quantity,
                'inbound_quantity': assigned_quantity,
                'open_purchase_quantity': open_purchase_quantity,
                'pending_purchase_quantity': pending_purchase_quantity,
                'purchase_status': purchase_status,
                'expected_date': expected_date_map.get(requirement_id),
            }
        return result

    @classmethod
    async def edit_requirement_services(
        cls,
        db: AsyncSession,
        model: MaterialRequirementEditModel,
    ) -> None:
        requirement = await MaterialRequirementDao.get_requirement_by_id(db, model.id)
        if not requirement:
            raise ServiceException('钢料需求不存在')
        if await cls._try_switch_requirement_to_shared_group_by_material(db, requirement, model):
            return

        requested_scope_type = cls._clean(getattr(model, 'scope_type', None))
        scope_type = requested_scope_type or getattr(requirement, 'scope_type', None)
        shared_group_code = getattr(requirement, 'shared_group_code', None) if scope_type == 'shared_group' else None
        board_part_code = getattr(requirement, 'board_part_code', None)
        material_name = cls._clean(model.material_name)
        length = cls._parse_decimal(model.length)
        width = cls._parse_decimal(model.width)
        height = cls._parse_decimal(model.height)
        if length is None:
            length = cls._parse_decimal(getattr(requirement, 'length', None))
        if width is None:
            width = cls._parse_decimal(getattr(requirement, 'width', None))
        if height is None:
            height = cls._parse_decimal(getattr(requirement, 'height', None))
        if scope_type != 'shared_group' and getattr(requirement, 'part_id', None) is not None:
            current_part = await PartDao.get_part_by_id(db, int(getattr(requirement, 'part_id')))
            if current_part:
                board_part_code = cls._clean(getattr(current_part, 'part_no', None)) or board_part_code
        snapshot = cls._build_requirement_snapshot(
            material_name=material_name,
            scope_type=scope_type,
            shared_group_code=shared_group_code,
            board_part_code=board_part_code,
            length=length,
            width=width,
            height=height,
        )
        material = await cls._ensure_material_master_for_requirement(
            db,
            mold_id=int(getattr(requirement, 'mold_id')),
            part_id=int(getattr(requirement, 'part_id')) if getattr(requirement, 'part_id', None) is not None else None,
            material_name=snapshot['material_name'],
            material_category=model.material_category or snapshot['material_category'],
            inventory_identity_key=snapshot['inventory_identity_key'],
            length=snapshot['length'],
            width=snapshot['width'],
            height=snapshot['height'],
            unit=cls._clean(model.unit) or snapshot['unit'],
            created_by=model.updated_by,
            remark=model.remark,
            current_material_id=int(getattr(requirement, 'material_id')) if getattr(requirement, 'material_id', None) is not None else None,
            updated_by=model.updated_by,
        )
        payload = {
            'scope_type': scope_type,
            'shared_group_code': shared_group_code,
            'board_part_code': board_part_code,
            'material_id': int(material.id),
            'material_no': material.material_no,
            'material_name': snapshot['material_name'],
            'material_category': MaterialService.normalize_material_category(model.material_category or snapshot['material_category']),
            'material_specification': material.specification,
            'unit': cls._clean(model.unit) or snapshot['unit'],
            'board_type_label': snapshot['board_type_label'],
            'inventory_identity_key': snapshot['inventory_identity_key'],
            'length': snapshot['length'],
            'width': snapshot['width'],
            'height': snapshot['height'],
            'weight': cls._parse_decimal(model.weight),
            'quantity': cls._parse_decimal(model.quantity),
            'remark': model.remark,
            'updated_by': model.updated_by,
        }
        await MaterialRequirementDao.edit_requirement_dao(db, model.id, payload)
        await db.commit()

    @classmethod
    async def delete_requirement_services(
        cls,
        db: AsyncSession,
        delete_model: DeleteMaterialRequirementModel,
    ) -> None:
        id_list = [int(item) for item in str(delete_model.ids or '').split(',') if str(item).strip()]
        if not id_list:
            return
        await MaterialRequirementDao.soft_delete_requirement_dao(db, id_list)
        await db.commit()

    @classmethod
    async def get_requirement_list_by_part_id_services(
        cls,
        db: AsyncSession,
        part_id: int,
    ) -> list[MaterialRequirementModel]:
        requirement_rows = await MaterialRequirementDao.list_requirements_by_part_id(db, part_id)
        if not requirement_rows:
            return []
        requirement_ids = [int(item.id) for item in requirement_rows if getattr(item, 'id', None) is not None]
        link_rows = await MaterialRequirementDao.list_links_by_requirement_ids(db, requirement_ids)
        link_map: dict[int, list[MaterialRequirementPartLinkModel]] = {}
        for row in link_rows:
            requirement_id = int(row.get('requirement_id'))
            link_map.setdefault(requirement_id, []).append(MaterialRequirementPartLinkModel.model_validate(row))

        result: list[MaterialRequirementModel] = []
        for row in requirement_rows:
            payload = {**row.__dict__}
            payload.pop('_sa_instance_state', None)
            payload['linked_parts'] = link_map.get(int(row.id), [])
            result.append(MaterialRequirementModel.model_validate(payload))
        return cls._dedupe_requirement_models(result)

    @classmethod
    def _select_best_remote_job(cls, mold_no: str, part_nos: list[str]) -> RemoteJobSelectionResult:
        candidates = cls._build_mold_candidates(mold_no)
        if not candidates:
            return RemoteJobSelectionResult()
        pattern_values = [f'%{candidate}%' for candidate in candidates]
        conn = psycopg2.connect(
            host=ExternalHoursDbConfig.remote_pg_host,
            port=ExternalHoursDbConfig.remote_pg_port,
            dbname=ExternalHoursDbConfig.remote_pg_db,
            user=ExternalHoursDbConfig.remote_pg_user,
            password=ExternalHoursDbConfig.remote_pg_password,
            connect_timeout=5,
        )
        with conn:
            with conn.cursor(cursor_factory=RealDictCursor) as cursor:
                cursor.execute(
                    """
                    WITH matched_jobs AS (
                        SELECT
                            j.job_id::text AS job_id,
                            j.dwg_file_name,
                            j.prt_file_name,
                            COALESCE(j.updated_at, j.created_at) AS sort_time
                        FROM public.jobs j
                        WHERE (
                            COALESCE(j.dwg_file_name, '') ILIKE ANY(%s)
                            OR COALESCE(j.prt_file_name, '') ILIKE ANY(%s)
                        )
                    )
                    SELECT
                        mj.job_id,
                        mj.dwg_file_name,
                        mj.prt_file_name,
                        COUNT(*) FILTER (WHERE s.part_code = ANY(%s)) AS overlap_count
                    FROM matched_jobs mj
                    JOIN public.subgraphs s ON s.job_id::text = mj.job_id
                    GROUP BY mj.job_id, mj.dwg_file_name, mj.prt_file_name, mj.sort_time
                    ORDER BY overlap_count DESC, mj.sort_time DESC
                    LIMIT 1
                    """,
                    (pattern_values, pattern_values, part_nos),
                )
                row = cursor.fetchone()
        if not row:
            return RemoteJobSelectionResult()
        return RemoteJobSelectionResult(
            job_id=row.get('job_id'),
            dwg_file_name=row.get('dwg_file_name'),
            prt_file_name=row.get('prt_file_name'),
            overlap_count=int(row.get('overlap_count') or 0),
        )

    @classmethod
    def _fetch_remote_job_rows(cls, job_id: str) -> list[dict[str, Any]]:
        conn = psycopg2.connect(
            host=ExternalHoursDbConfig.remote_pg_host,
            port=ExternalHoursDbConfig.remote_pg_port,
            dbname=ExternalHoursDbConfig.remote_pg_db,
            user=ExternalHoursDbConfig.remote_pg_user,
            password=ExternalHoursDbConfig.remote_pg_password,
            connect_timeout=5,
        )
        with conn:
            with conn.cursor(cursor_factory=RealDictCursor) as cursor:
                cursor.execute(
                    """
                    SELECT
                        s.job_id::text AS job_id,
                        s.subgraph_id,
                        s.part_code,
                        s.part_name,
                        f.has_material_preparation AS shared_group_code,
                        f.material,
                        f.quantity,
                        f.length_mm,
                        f.width_mm,
                        f.thickness_mm,
                        COALESCE(f.calculated_weight_kg, s.weight_kg) AS calculated_weight_kg
                    FROM public.subgraphs s
                    LEFT JOIN LATERAL (
                        SELECT
                            ft.has_material_preparation,
                            ft.material,
                            ft.quantity,
                            ft.length_mm,
                            ft.width_mm,
                            ft.thickness_mm,
                            ft.calculated_weight_kg
                        FROM public.features ft
                        WHERE ft.job_id = s.job_id
                          AND ft.subgraph_id = s.subgraph_id
                        ORDER BY
                            COALESCE(ft.version, 0) DESC,
                            COALESCE(ft.created_at, TIMESTAMP 'epoch') DESC,
                            ft.feature_id DESC
                        LIMIT 1
                    ) f ON TRUE
                    WHERE s.job_id::text = %s
                    ORDER BY
                        CASE WHEN f.has_material_preparation IS NOT NULL AND BTRIM(f.has_material_preparation) <> '' THEN 0 ELSE 1 END,
                        f.has_material_preparation NULLS LAST,
                        s.part_code,
                        s.subgraph_id
                    """,
                    (job_id,),
                )
                return list(cursor.fetchall())

    @classmethod
    def _build_mold_candidates(cls, mold_no: str | None) -> list[str]:
        normalized = cls._clean(mold_no)
        if not normalized:
            return []
        candidates: list[str] = []
        for item in [normalized, normalized.replace('-', '.'), normalized.replace('.', '-')]:
            if item and item not in candidates:
                candidates.append(item)
        return candidates

    @classmethod
    def _build_requirement_remark(
        cls,
        remote_job: RemoteJobSelectionResult,
        board_row: dict[str, Any],
        members: list[dict[str, Any]],
    ) -> str:
        remark_parts = []
        if remote_job.dwg_file_name:
            remark_parts.append(f'dwg={remote_job.dwg_file_name}')
        if remote_job.prt_file_name:
            remark_parts.append(f'prt={remote_job.prt_file_name}')
        if board_row.get('subgraph_id'):
            remark_parts.append(f'board_subgraph={board_row.get("subgraph_id")}')
        if members:
            member_codes = [cls._clean(item.get('part_code')) for item in members if cls._clean(item.get('part_code'))]
            if member_codes:
                remark_parts.append(f'members={",".join(member_codes)}')
        return '; '.join(remark_parts) if remark_parts else 'remote_cost_db_shared_group'

    @classmethod
    def _build_part_requirement_remark(
        cls,
        remote_job: RemoteJobSelectionResult,
        row: dict[str, Any],
    ) -> str:
        remark_parts = []
        if remote_job.dwg_file_name:
            remark_parts.append(f'dwg={remote_job.dwg_file_name}')
        if remote_job.prt_file_name:
            remark_parts.append(f'prt={remote_job.prt_file_name}')
        if row.get('subgraph_id'):
            remark_parts.append(f'subgraph={row.get("subgraph_id")}')
        if row.get('part_code'):
            remark_parts.append(f'part={row.get("part_code")}')
        return '; '.join(remark_parts) if remark_parts else 'remote_cost_db_part'

    @classmethod
    def _dedupe_requirement_models(
        cls,
        rows: list[MaterialRequirementModel],
    ) -> list[MaterialRequirementModel]:
        grouped: dict[str, MaterialRequirementModel] = {}
        for row in rows:
            key = cls._build_requirement_dedupe_key(row)
            existing = grouped.get(key)
            if existing is None:
                grouped[key] = row
                continue

            existing_score = cls._score_requirement_model(existing)
            next_score = cls._score_requirement_model(row)
            merged_links = cls._merge_requirement_links(existing.linked_parts, row.linked_parts)
            chosen = row if next_score > existing_score else existing
            grouped[key] = chosen.model_copy(update={'linked_parts': merged_links})

        return list(grouped.values())

    @classmethod
    def _build_requirement_dedupe_key(cls, row: MaterialRequirementModel) -> str:
        if row.scope_type == 'shared_group':
            # Shared-group rows can come from remote sync and later manual linking.
            # They should still collapse into one logical board record for the same mold/group.
            return '|'.join(
                [
                    str(row.mold_id or ''),
                    str(row.scope_type or ''),
                    str(row.shared_group_code or ''),
                    str(row.board_part_code or ''),
                    str(row.material_category or ''),
                    str(row.material_name or ''),
                ]
            )

        return '|'.join(
            [
                str(row.mold_id or ''),
                str(row.scope_type or ''),
                str(row.source_job_id or ''),
                str(row.shared_group_code or ''),
                str(row.board_part_code or ''),
                str(row.part_id or ''),
            ]
        )

    @classmethod
    def _score_requirement_model(cls, row: MaterialRequirementModel) -> int:
        score = 0
        if row.scope_type == 'shared_group' and cls._parse_decimal(row.quantity) and cls._parse_decimal(row.quantity) > 0:
            score += 3
        if row.source_job_id:
            score += 1
        if row.mold_no or row.mold_name:
            score += 1
        if row.board_part_name:
            score += 1
        if row.material_name:
            score += 1
        if row.length is not None:
            score += 1
        if row.width is not None:
            score += 1
        if row.height is not None:
            score += 1
        if row.weight is not None:
            score += 1
        return score

    @classmethod
    def _merge_requirement_links(
        cls,
        left: list[MaterialRequirementPartLinkModel] | None,
        right: list[MaterialRequirementPartLinkModel] | None,
    ) -> list[MaterialRequirementPartLinkModel]:
        result: dict[str, MaterialRequirementPartLinkModel] = {}
        for item in [*(left or []), *(right or [])]:
            key = '|'.join(
                [
                    str(item.part_id or ''),
                    str(item.part_no or item.source_part_code or ''),
                    str(item.part_name or item.source_part_name or ''),
                ]
            )
            if key not in result:
                result[key] = item
        return list(result.values())

    @classmethod
    def _score_board_candidate(cls, row: dict[str, Any]) -> int:
        score = 0
        if cls._clean(row.get('part_name')):
            score += 1
        if cls._clean(row.get('material')):
            score += 1
        if cls._parse_decimal(row.get('length_mm')) is not None:
            score += 1
        if cls._parse_decimal(row.get('width_mm')) is not None:
            score += 1
        if cls._parse_decimal(row.get('thickness_mm')) is not None:
            score += 1
        if cls._parse_decimal(row.get('calculated_weight_kg')) is not None:
            score += 1
        return score

    @classmethod
    def _build_board_type_label(cls, scope_type: str | None) -> str:
        return '\u5171\u6599\u677f' if cls._clean(scope_type) == 'shared_group' else '\u72ec\u6599\u677f'

    @staticmethod
    def _format_identity_segment(value: Decimal | str | None) -> str:
        if value in (None, ''):
            return '-'
        if isinstance(value, Decimal):
            text = format(value, 'f')
            if '.' in text:
                text = text.rstrip('0').rstrip('.')
            return text or '0'
        return str(value).strip() or '-'

    @classmethod
    def _build_inventory_identity_key(
        cls,
        *,
        material_no: str | None,
        scope_type: str | None,
        shared_group_code: str | None,
        board_part_code: str | None,
        length: Decimal | None,
        width: Decimal | None,
        height: Decimal | None,
    ) -> str:
        return '|'.join(
            [
                cls._clean(material_no) or '-',
                cls._clean(scope_type) or '-',
                cls._clean(shared_group_code) or '-',
                cls._clean(board_part_code) or '-',
                cls._format_identity_segment(length),
                cls._format_identity_segment(width),
                cls._format_identity_segment(height),
            ]
        )

    @classmethod
    def _build_requirement_snapshot(
        cls,
        *,
        material_name: str | None,
        scope_type: str | None,
        shared_group_code: str | None,
        board_part_code: str | None,
        length: Decimal | None,
        width: Decimal | None,
        height: Decimal | None,
    ) -> dict[str, Any]:
        material_no = cls._clean(material_name)
        board_type_label = cls._build_board_type_label(scope_type)
        return {
            'material_no': material_no,
            'material_name': cls._clean(material_name),
            'material_category': MaterialService.MATERIAL_CATEGORY_STEEL,
            'unit': 'PCS',
            'board_type_label': board_type_label,
            'inventory_identity_key': cls._build_inventory_identity_key(
                material_no=material_no,
                scope_type=scope_type,
                shared_group_code=shared_group_code,
                board_part_code=board_part_code,
                length=length,
                width=width,
                height=height,
            ),
            'length': length,
            'width': width,
            'height': height,
        }

    @classmethod
    def _build_material_specification(
        cls,
        *,
        length: Decimal | None,
        width: Decimal | None,
        height: Decimal | None,
    ) -> str | None:
        values = [length, width, height]
        if all(value in (None, '') for value in values):
            return None
        segments = [cls._format_identity_segment(value) for value in values]
        return ' * '.join(segments)

    @classmethod
    def _build_scoped_inventory_identity_key(
        cls,
        *,
        inventory_identity_key: str | None,
        mold_id: int,
        part_id: int | None,
    ) -> str:
        base_key = cls._clean(inventory_identity_key) or '-'
        return f'{base_key}|mold:{mold_id}|part:{part_id or "-"}'

    @classmethod
    async def _ensure_material_master_for_requirement(
        cls,
        db: AsyncSession,
        *,
        mold_id: int,
        part_id: int | None,
        material_name: str | None,
        material_category: str | None,
        inventory_identity_key: str | None,
        length: Decimal | None,
        width: Decimal | None,
        height: Decimal | None,
        unit: str | None,
        created_by: int | None,
        remark: str | None,
        current_material_id: int | None = None,
        updated_by: int | None = None,
    ):
        normalized_material_category = MaterialService.normalize_material_category(
            material_category or MaterialService.MATERIAL_CATEGORY_STEEL
        )
        normalized_unit = cls._clean(unit) or 'PCS'
        identity_key = cls._build_scoped_inventory_identity_key(
            inventory_identity_key=inventory_identity_key,
            mold_id=mold_id,
            part_id=part_id,
        )
        normalized_material_name = (
            MaterialService.resolve_material_token_from_identity(identity_key)
            or cls._clean(material_name)
            or '钢料'
        )
        specification = cls._build_material_specification(length=length, width=width, height=height)

        candidate_material_ids: list[int] = []
        if part_id is not None:
            sibling_materials = await MaterialDao.list_by_mold_part(db, mold_id, int(part_id))
            for sibling_material in sibling_materials:
                if MaterialService._candidate_matches_identity(
                    sibling_material,
                    material_token=normalized_material_name,
                    board_part_code=None,
                    length=length,
                    width=width,
                    height=height,
                    specification=specification,
                ):
                    return sibling_material
            candidate_material_ids.extend(
                int(getattr(item, 'id')) for item in sibling_materials if getattr(item, 'id', None) is not None
            )
        if current_material_id is not None:
            candidate_material_ids.append(int(current_material_id))
        seen_candidate_ids: set[int] = set()
        for candidate_material_id in candidate_material_ids:
            if candidate_material_id in seen_candidate_ids:
                continue
            seen_candidate_ids.add(candidate_material_id)
            candidate_material = await MaterialDao.get_by_id(db, int(candidate_material_id))
            if not candidate_material:
                continue
            cleanup_summary = await MaterialDao.get_cleanup_relation_summary(db, [int(candidate_material_id)])
            candidate_summary = cleanup_summary.get(int(candidate_material_id), {})
            if (
                int(candidate_summary.get('total_usage_count', 0) or 0) == 0
                and int(candidate_summary.get('bom_count', 0) or 0) == 0
                and int(candidate_summary.get('material_supplier_count', 0) or 0) == 0
                and int(candidate_summary.get('material_requirement_count', 0) or 0) <= 1
            ):
                await MaterialDao.edit(
                    db,
                    {
                        'id': int(candidate_material_id),
                        'material_name': normalized_material_name,
                        'category': MaterialService.label_material_category(normalized_material_category),
                        'material_type': MaterialService.MATERIAL_TYPE_CUSTOM,
                        'material_category': normalized_material_category,
                        'inventory_mode': MaterialService.INVENTORY_MODE_BY_INSTANCE,
                        'ownership_mode': MaterialService.OWNERSHIP_MODE_DIRECT_ASSIGN,
                        'is_standard': 0,
                        'mold_id': mold_id,
                        'part_id': part_id,
                        'inventory_identity_key': identity_key,
                        'specification': specification,
                        'unit': normalized_unit,
                        'remark': remark,
                        'updated_by': updated_by or created_by,
                    },
                )
                await db.flush()
                reused_material = await MaterialDao.get_by_id(db, int(candidate_material_id))
                if reused_material:
                    return reused_material
        if identity_key:
            existing_material = await MaterialDao.get_by_inventory_identity_key(db, identity_key)
            if existing_material:
                return existing_material

        material_model = await MaterialService.prepare_model_for_create(
            db,
            MaterialModel(
                material_name=normalized_material_name,
                material_category=normalized_material_category,
                category=MaterialService.label_material_category(normalized_material_category),
                material_type=MaterialService.MATERIAL_TYPE_CUSTOM,
                inventory_mode=MaterialService.INVENTORY_MODE_BY_INSTANCE,
                ownership_mode=MaterialService.OWNERSHIP_MODE_DIRECT_ASSIGN,
                is_standard=0,
                mold_id=mold_id,
                part_id=part_id,
                inventory_identity_key=identity_key,
                specification=specification,
                unit=normalized_unit,
                stock_quantity=Decimal('0'),
                safety_stock=Decimal('0'),
                remark=remark,
                created_by=created_by,
            ),
        )
        return await MaterialDao.add(db, material_model)

    @staticmethod
    def _clean(value: Any) -> str | None:
        text = str(value or '').strip()
        return text or None

    @staticmethod
    def _parse_decimal(value: Any) -> Decimal | None:
        if value in (None, ''):
            return None
        if isinstance(value, Decimal):
            return value
        try:
            return Decimal(str(value).strip())
        except Exception:
            return None
