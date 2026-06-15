from datetime import date, datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import Select, and_, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from module_admin.entity.do.material_batch_do import MaterialBatch
from module_admin.entity.do.part_inventory_do import PartInventory
from module_admin.entity.do.scrap_inventory_do import ScrapInventory
from module_admin.entity.vo.user_vo import CurrentUserModel
from module_ai.entity.vo.warehouse_query_vo import WarehouseAiQueryRequestModel


class WarehouseQueryService:
    """Read-only warehouse inventory query service for Agent conversations."""

    WAREHOUSE_NAMES = ['物料库', '半成品库', '成品库', '闲置库', '车间临时库']
    WAREHOUSE_ALIASES = {
        '材料库': '物料库',
        '原料库': '物料库',
        '物料库存': '物料库',
        '半成品库存': '半成品库',
        '成品库存': '成品库',
        '闲置库存': '闲置库',
        '临时库': '车间临时库',
        '车间库': '车间临时库',
        '车间临时库存': '车间临时库',
    }

    @classmethod
    async def query_services(
        cls,
        db: AsyncSession,
        query: WarehouseAiQueryRequestModel,
        current_user: CurrentUserModel,
    ) -> dict[str, Any]:
        intent = query.intent or 'list_parts'
        warehouse_name = cls._normalize_warehouse_name(
            query.warehouse_name or cls._first_filter(query.filters, 'warehouseName', 'warehouse_name')
        )
        mold_no = cls._clean_text(query.mold_no or cls._first_filter(query.filters, 'moldNo', 'mold_no'))
        part_no = cls._clean_text(
            query.part_no
            or cls._first_filter(
                query.filters,
                'partNo',
                'part_no',
                'materialNo',
                'material_no',
                'itemCode',
                'item_code',
            )
        )

        if intent == 'list_warehouses':
            return cls._warehouse_list_result(query, current_user)
        if intent == 'find_mold_warehouses':
            return await cls._find_mold_warehouses(db, query, current_user, mold_no)
        if intent == 'list_molds':
            return await cls._list_molds(db, query, current_user, warehouse_name)
        return await cls._list_parts(db, query, current_user, warehouse_name, mold_no, part_no)

    @classmethod
    def _warehouse_list_result(
        cls,
        query: WarehouseAiQueryRequestModel,
        current_user: CurrentUserModel,
    ) -> dict[str, Any]:
        rows = [{'warehouseName': name} for name in cls.WAREHOUSE_NAMES]
        return cls._result(
            query,
            current_user,
            intent='list_warehouses',
            warehouse_name='',
            rows=rows,
            columns=[{'key': 'warehouseName', 'label': '仓库'}],
            warehouses=cls.WAREHOUSE_NAMES,
            total=len(rows),
        )

    @classmethod
    async def _list_molds(
        cls,
        db: AsyncSession,
        query: WarehouseAiQueryRequestModel,
        current_user: CurrentUserModel,
        warehouse_name: str,
    ) -> dict[str, Any]:
        rows: list[dict[str, Any]] = []
        target_warehouses = [warehouse_name] if warehouse_name else cls.WAREHOUSE_NAMES
        for name in target_warehouses:
            rows.extend(await cls._mold_rows_for_warehouse(db, name))
        rows = sorted(rows, key=lambda item: (str(item.get('warehouseName') or ''), str(item.get('moldNo') or '')))
        return cls._result(
            query,
            current_user,
            intent='list_molds',
            warehouse_name=warehouse_name,
            rows=rows,
            columns=[
                {'key': 'warehouseName', 'label': '仓库'},
                {'key': 'moldNo', 'label': '模具号'},
                {'key': 'recordCount', 'label': '记录'},
                {'key': 'quantity', 'label': '数量'},
            ],
            mold_nos=cls._unique_texts(row.get('moldNo') for row in rows),
            total=len(rows),
        )

    @classmethod
    async def _find_mold_warehouses(
        cls,
        db: AsyncSession,
        query: WarehouseAiQueryRequestModel,
        current_user: CurrentUserModel,
        mold_no: str,
    ) -> dict[str, Any]:
        if not mold_no:
            payload = cls._result(
                query,
                current_user,
                intent='find_mold_warehouses',
                warehouse_name='',
                rows=[],
                columns=cls._mold_warehouse_columns(),
                total=0,
            )
            payload['status'] = 'missing_mold_no'
            payload['message'] = '请在消息里提供模具号。'
            return payload

        rows: list[dict[str, Any]] = []
        for name in cls.WAREHOUSE_NAMES:
            rows.extend(await cls._mold_rows_for_warehouse(db, name, mold_no=mold_no))
        rows = sorted(rows, key=lambda item: str(item.get('warehouseName') or ''))
        return cls._result(
            query,
            current_user,
            intent='find_mold_warehouses',
            warehouse_name='',
            mold_no=mold_no,
            rows=rows,
            columns=cls._mold_warehouse_columns(),
            mold_nos=[mold_no] if rows else [],
            total=len(rows),
        )

    @classmethod
    async def _list_parts(
        cls,
        db: AsyncSession,
        query: WarehouseAiQueryRequestModel,
        current_user: CurrentUserModel,
        warehouse_name: str,
        mold_no: str,
        part_no: str,
    ) -> dict[str, Any]:
        if warehouse_name == '闲置库':
            rows, total = await cls._scrap_rows(db, query)
            columns = cls._scrap_columns()
        elif warehouse_name == '物料库':
            rows, total = await cls._material_batch_rows(db, query, mold_no=mold_no, part_no=part_no)
            columns = cls._material_batch_columns()
        elif not warehouse_name:
            material_rows, material_total = await cls._material_batch_rows(
                db,
                query,
                mold_no=mold_no,
                part_no=part_no,
            )
            inventory_rows, inventory_total = await cls._part_inventory_rows(
                db,
                query,
                warehouse_name='',
                mold_no=mold_no,
                part_no=part_no,
            )
            rows = [*material_rows, *inventory_rows]
            total = material_total + inventory_total
            columns = cls._combined_part_columns()
        else:
            rows, total = await cls._part_inventory_rows(
                db,
                query,
                warehouse_name=warehouse_name,
                mold_no=mold_no,
                part_no=part_no,
            )
            columns = cls._part_inventory_columns()
        return cls._result(
            query,
            current_user,
            intent='list_parts',
            warehouse_name=warehouse_name,
            mold_no=mold_no,
            part_no=part_no,
            rows=rows,
            columns=columns,
            mold_nos=cls._unique_texts(row.get('moldNo') for row in rows),
            total=total,
        )

    @classmethod
    async def _mold_rows_for_warehouse(
        cls,
        db: AsyncSession,
        warehouse_name: str,
        *,
        mold_no: str | None = None,
    ) -> list[dict[str, Any]]:
        if warehouse_name == '闲置库':
            return []
        if warehouse_name == '物料库':
            stmt = (
                select(
                    MaterialBatch.mold_no.label('mold_no'),
                    func.count(MaterialBatch.id).label('record_count'),
                    func.coalesce(func.sum(MaterialBatch.remaining_quantity), func.sum(MaterialBatch.quantity), 0).label('quantity'),
                )
                .where(
                    cls._non_empty(MaterialBatch.mold_no),
                    cls._material_batch_available_condition(),
                    cls._warehouse_condition(MaterialBatch.warehouse, warehouse_name, include_empty_for_material=True),
                    func.upper(func.trim(MaterialBatch.mold_no)) == mold_no.upper() if mold_no else True,
                )
                .group_by(MaterialBatch.mold_no)
            )
        else:
            stmt = (
                select(
                    PartInventory.mold_no.label('mold_no'),
                    func.count(PartInventory.id).label('record_count'),
                    func.coalesce(func.sum(PartInventory.quantity), 0).label('quantity'),
                )
                .where(
                    cls._non_empty(PartInventory.mold_no),
                    cls._part_inventory_available_condition(),
                    cls._warehouse_condition(PartInventory.warehouse_name, warehouse_name),
                    func.upper(func.trim(PartInventory.mold_no)) == mold_no.upper() if mold_no else True,
                )
                .group_by(PartInventory.mold_no)
            )
        result = await db.execute(stmt.order_by('mold_no'))
        rows = []
        for row in result.all():
            rows.append(
                {
                    'warehouseName': warehouse_name,
                    'moldNo': cls._row_value(row, 'mold_no', 0),
                    'recordCount': cls._json_value(cls._row_value(row, 'record_count', 1)),
                    'quantity': cls._json_value(cls._row_value(row, 'quantity', 2)),
                }
            )
        return [row for row in rows if row.get('moldNo')]

    @classmethod
    async def _material_batch_rows(
        cls,
        db: AsyncSession,
        query: WarehouseAiQueryRequestModel,
        *,
        mold_no: str,
        part_no: str = '',
    ) -> tuple[list[dict[str, Any]], int]:
        stmt = select(MaterialBatch).where(
            cls._material_batch_available_condition(),
            cls._warehouse_condition(MaterialBatch.warehouse, '物料库', include_empty_for_material=True),
            func.upper(func.trim(MaterialBatch.mold_no)) == mold_no.upper() if mold_no else True,
            cls._material_batch_part_condition(part_no),
        )
        total = await cls._count(db, stmt)
        rows = (
            await db.scalars(
                stmt.order_by(MaterialBatch.id.desc())
                .offset(cls._offset(query))
                .limit(query.page_size)
            )
        ).all()
        return [cls._material_batch_payload(row) for row in rows], total

    @classmethod
    async def _part_inventory_rows(
        cls,
        db: AsyncSession,
        query: WarehouseAiQueryRequestModel,
        *,
        warehouse_name: str,
        mold_no: str,
        part_no: str = '',
    ) -> tuple[list[dict[str, Any]], int]:
        stmt = select(PartInventory).where(
            cls._part_inventory_available_condition(),
            cls._warehouse_condition(PartInventory.warehouse_name, warehouse_name) if warehouse_name else True,
            func.upper(func.trim(PartInventory.mold_no)) == mold_no.upper() if mold_no else True,
            cls._part_inventory_part_condition(part_no),
        )
        total = await cls._count(db, stmt)
        rows = (
            await db.scalars(
                stmt.order_by(PartInventory.id.desc())
                .offset(cls._offset(query))
                .limit(query.page_size)
            )
        ).all()
        return [cls._part_inventory_payload(row) for row in rows], total

    @classmethod
    async def _scrap_rows(
        cls,
        db: AsyncSession,
        query: WarehouseAiQueryRequestModel,
    ) -> tuple[list[dict[str, Any]], int]:
        stmt = select(ScrapInventory).where(
            ScrapInventory.is_deleted == 0,
            cls._warehouse_condition(ScrapInventory.warehouse, '闲置库', include_empty_for_material=True),
            or_(ScrapInventory.available_quantity > 0, ScrapInventory.quantity > 0),
            ScrapInventory.status.notin_(('used', 'depleted', 'disabled')),
        )
        total = await cls._count(db, stmt)
        rows = (
            await db.scalars(
                stmt.order_by(ScrapInventory.id.desc())
                .offset(cls._offset(query))
                .limit(query.page_size)
            )
        ).all()
        return [cls._scrap_payload(row) for row in rows], total

    @classmethod
    def _result(
        cls,
        query: WarehouseAiQueryRequestModel,
        current_user: CurrentUserModel,
        *,
        intent: str,
        warehouse_name: str,
        mold_no: str = '',
        part_no: str = '',
        rows: list[dict[str, Any]] | None = None,
        columns: list[dict[str, Any]] | None = None,
        warehouses: list[str] | None = None,
        mold_nos: list[str] | None = None,
        total: int = 0,
    ) -> dict[str, Any]:
        return {
            'status': 'ok',
            'intent': intent,
            'scope': cls._scope_payload(current_user),
            'question': query.question,
            'warehouseName': warehouse_name,
            'moldNo': mold_no,
            'partNo': part_no,
            'warehouses': warehouses or [],
            'moldNos': mold_nos or [],
            'columns': columns or [],
            'rows': rows or [],
            'total': total,
            'pageNum': query.page_num,
            'pageSize': query.page_size,
        }

    @classmethod
    def _material_batch_payload(cls, row: MaterialBatch) -> dict[str, Any]:
        quantity = row.remaining_quantity if row.remaining_quantity is not None else row.quantity
        return {
            'warehouseName': row.warehouse or '物料库',
            'moldNo': row.mold_no,
            'partNo': row.board_part_code,
            'partName': row.board_part_name,
            'materialNo': row.material_no,
            'materialName': row.material_name,
            'specification': row.specification,
            'quantity': cls._json_value(quantity),
            'unit': row.unit,
            'batchNo': row.batch_no,
            'status': row.status,
            'location': row.location,
        }

    @classmethod
    def _part_inventory_payload(cls, row: PartInventory) -> dict[str, Any]:
        return {
            'warehouseName': row.warehouse_name,
            'moldNo': row.mold_no,
            'partNo': row.part_no,
            'partName': row.part_name,
            'quantity': cls._json_value(row.quantity),
            'unit': row.unit,
            'inventoryNo': row.inventory_no,
            'inventoryStatus': row.inventory_status,
            'qualityStatus': row.quality_status,
            'completedOperationText': row.completed_operation_text,
            'locationName': row.location_name,
            'status': row.inventory_status,
            'location': row.location_name,
        }

    @classmethod
    def _scrap_payload(cls, row: ScrapInventory) -> dict[str, Any]:
        return {
            'warehouseName': row.warehouse or '闲置库',
            'materialNo': row.material_no,
            'materialName': row.material_name,
            'materialMark': row.material_mark,
            'specification': row.specification,
            'quantity': cls._json_value(row.quantity),
            'availableQuantity': cls._json_value(row.available_quantity),
            'unit': row.unit,
            'scrapNo': row.scrap_no,
            'status': row.status,
            'location': row.location,
        }

    @classmethod
    def _mold_warehouse_columns(cls) -> list[dict[str, str]]:
        return [
            {'key': 'warehouseName', 'label': '仓库'},
            {'key': 'moldNo', 'label': '模具号'},
            {'key': 'recordCount', 'label': '记录'},
            {'key': 'quantity', 'label': '数量'},
        ]

    @classmethod
    def _material_batch_columns(cls) -> list[dict[str, str]]:
        return [
            {'key': 'moldNo', 'label': '模具号'},
            {'key': 'materialNo', 'label': '物料号'},
            {'key': 'partNo', 'label': '零件号'},
            {'key': 'materialName', 'label': '物料'},
            {'key': 'specification', 'label': '规格'},
            {'key': 'quantity', 'label': '数量'},
            {'key': 'unit', 'label': '单位'},
            {'key': 'batchNo', 'label': '批次'},
            {'key': 'status', 'label': '状态'},
            {'key': 'location', 'label': '位置'},
        ]

    @classmethod
    def _part_inventory_columns(cls) -> list[dict[str, str]]:
        return [
            {'key': 'moldNo', 'label': '模具号'},
            {'key': 'partNo', 'label': '零件号'},
            {'key': 'partName', 'label': '零件'},
            {'key': 'quantity', 'label': '数量'},
            {'key': 'unit', 'label': '单位'},
            {'key': 'inventoryStatus', 'label': '库存状态'},
            {'key': 'qualityStatus', 'label': '质检状态'},
            {'key': 'locationName', 'label': '库位'},
        ]

    @classmethod
    def _combined_part_columns(cls) -> list[dict[str, str]]:
        return [
            {'key': 'warehouseName', 'label': '仓库'},
            {'key': 'moldNo', 'label': '模具号'},
            {'key': 'materialNo', 'label': '物料号'},
            {'key': 'partNo', 'label': '零件号'},
            {'key': 'partName', 'label': '零件'},
            {'key': 'materialName', 'label': '物料'},
            {'key': 'specification', 'label': '规格'},
            {'key': 'quantity', 'label': '数量'},
            {'key': 'unit', 'label': '单位'},
            {'key': 'batchNo', 'label': '批次'},
            {'key': 'status', 'label': '状态'},
            {'key': 'location', 'label': '位置'},
        ]

    @classmethod
    def _scrap_columns(cls) -> list[dict[str, str]]:
        return [
            {'key': 'materialName', 'label': '物料'},
            {'key': 'materialMark', 'label': '材质'},
            {'key': 'specification', 'label': '规格'},
            {'key': 'availableQuantity', 'label': '可用数量'},
            {'key': 'unit', 'label': '单位'},
            {'key': 'status', 'label': '状态'},
            {'key': 'location', 'label': '位置'},
        ]

    @classmethod
    async def _count(cls, db: AsyncSession, query: Select) -> int:
        return int(
            await db.scalar(select(func.count()).select_from(query.order_by(None).subquery()))
            or 0
        )

    @classmethod
    def _material_batch_available_condition(cls) -> Any:
        return and_(
            or_(MaterialBatch.status.is_(None), MaterialBatch.status.notin_(('depleted', 'disabled'))),
            or_(
                MaterialBatch.remaining_quantity > 0,
                and_(MaterialBatch.remaining_quantity.is_(None), MaterialBatch.quantity > 0),
            ),
        )

    @classmethod
    def _part_inventory_available_condition(cls) -> Any:
        return and_(
            PartInventory.quantity > 0,
            or_(PartInventory.inventory_status.is_(None), PartInventory.inventory_status.notin_(('depleted', 'disabled'))),
        )

    @classmethod
    def _material_batch_part_condition(cls, part_no: str) -> Any:
        return cls._code_or_text_condition(
            part_no,
            exact_columns=(MaterialBatch.material_no, MaterialBatch.board_part_code),
            text_columns=(
                MaterialBatch.material_name,
                MaterialBatch.board_part_name,
                MaterialBatch.specification,
                MaterialBatch.batch_no,
            ),
        )

    @classmethod
    def _part_inventory_part_condition(cls, part_no: str) -> Any:
        return cls._code_or_text_condition(
            part_no,
            exact_columns=(PartInventory.part_no, PartInventory.inventory_no, PartInventory.source_no),
            text_columns=(PartInventory.part_name, PartInventory.batch_no, PartInventory.location_name),
        )

    @classmethod
    def _code_or_text_condition(
        cls,
        value: str,
        *,
        exact_columns: tuple[Any, ...],
        text_columns: tuple[Any, ...],
    ) -> Any:
        text = cls._clean_text(value)
        if not text:
            return True
        normalized = text.upper()
        pattern = f'%{text}%'
        return or_(
            *[func.upper(func.trim(column)) == normalized for column in exact_columns],
            *[column.ilike(pattern) for column in text_columns],
        )

    @classmethod
    def _warehouse_condition(
        cls,
        column: Any,
        warehouse_name: str,
        *,
        include_empty_for_material: bool = False,
    ) -> Any:
        if not warehouse_name:
            return True
        normalized = cls._normalize_warehouse_name(warehouse_name)
        equals = func.trim(column) == normalized
        if include_empty_for_material:
            return or_(equals, column.is_(None), func.trim(column) == '')
        return equals

    @classmethod
    def _non_empty(cls, column: Any) -> Any:
        return and_(column.is_not(None), func.trim(column) != '')

    @classmethod
    def _offset(cls, query: WarehouseAiQueryRequestModel) -> int:
        return max(int(query.page_num or 1) - 1, 0) * int(query.page_size or 20)

    @classmethod
    def _normalize_warehouse_name(cls, value: Any) -> str:
        name = cls._clean_text(value)
        if name in cls.WAREHOUSE_NAMES:
            return name
        return cls.WAREHOUSE_ALIASES.get(name, '')

    @classmethod
    def _first_filter(cls, filters: dict[str, Any] | None, *keys: str) -> Any:
        if not isinstance(filters, dict):
            return None
        for key in keys:
            value = filters.get(key)
            if value not in (None, ''):
                return value
        return None

    @classmethod
    def _scope_payload(cls, current_user: CurrentUserModel) -> dict[str, Any]:
        user = current_user.user
        if not user:
            return {'type': 'anonymous'}
        return {
            'type': 'admin' if user.admin else 'current_user',
            'userId': user.user_id,
            'userName': user.user_name,
            'nickName': user.nick_name,
            'roleKeys': sorted(cls._role_keys(current_user)),
        }

    @classmethod
    def _role_keys(cls, current_user: CurrentUserModel) -> set[str]:
        role_keys: set[str] = set()
        for role in current_user.roles or []:
            if isinstance(role, str) and role:
                role_keys.add(role)
            elif isinstance(role, dict):
                role_key = cls._clean_text(role.get('roleKey') or role.get('role_key'))
                if role_key:
                    role_keys.add(role_key)
            else:
                role_key = cls._clean_text(getattr(role, 'role_key', None) or getattr(role, 'roleKey', None))
                if role_key:
                    role_keys.add(role_key)
        return role_keys

    @classmethod
    def _unique_texts(cls, values: Any) -> list[str]:
        seen: set[str] = set()
        result: list[str] = []
        for value in values:
            text = cls._clean_text(value)
            if text and text not in seen:
                seen.add(text)
                result.append(text)
        return result

    @classmethod
    def _row_value(cls, row: Any, key: str, index: int) -> Any:
        if isinstance(row, dict):
            return row.get(key)
        mapping = getattr(row, '_mapping', None)
        if mapping is not None and key in mapping:
            return mapping[key]
        try:
            return row[index]
        except (IndexError, KeyError, TypeError):
            return getattr(row, key, None)

    @classmethod
    def _json_value(cls, value: Any) -> Any:
        if isinstance(value, Decimal):
            return float(value)
        if isinstance(value, datetime):
            return value.isoformat()
        if isinstance(value, date):
            return value.isoformat()
        return value

    @classmethod
    def _clean_text(cls, value: Any) -> str:
        return str(value or '').strip()
