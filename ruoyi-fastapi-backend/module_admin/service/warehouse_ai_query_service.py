from __future__ import annotations

from decimal import Decimal
from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from exceptions.exception import ServiceException
from module_admin.service.material_service import MaterialService


class WarehouseAiQueryService:
    """Read-only warehouse inventory queries for ERP-backed AI conversations."""

    WAREHOUSE_NAMES = ["物料库", "半成品库", "成品库", "闲置库", "车间临时库"]
    WAREHOUSE_ALIASES = {
        "材料库": "物料库",
        "原料库": "物料库",
        "物料库存": "物料库",
        "半成品库存": "半成品库",
        "成品库存": "成品库",
        "闲置库存": "闲置库",
        "临时库": "车间临时库",
        "车间临时库存": "车间临时库",
        "车间库": "车间临时库",
    }

    PART_INVENTORY_TYPE = {
        "半成品库": "semi_finished",
        "成品库": "finished",
    }
    INVENTORY_STATUS_LABELS = {
        "available": "可用",
        "locked": "锁定",
        "waiting_full_return": "等待全部回齐",
        "depleted": "已耗尽",
        "quality_hold": "质量锁定",
        "reserved": "已占用",
        "used": "已使用",
        "disabled": "停用",
    }

    MOLD_COLUMNS = [
        {"key": "moldNo", "label": "模具号"},
        {"key": "count", "label": "有效库存数"},
    ]
    WAREHOUSE_COLUMNS = [{"key": "warehouseName", "label": "仓库"}]
    MOLD_WAREHOUSE_COLUMNS = [
        {"key": "warehouseName", "label": "仓库"},
        {"key": "moldNo", "label": "模具号"},
        {"key": "count", "label": "有效库存数"},
    ]
    MATERIAL_COLUMNS = [
        {"key": "materialNo", "label": "物料编号"},
        {"key": "partNo", "label": "零件编号"},
        {"key": "partName", "label": "零件名称"},
        {"key": "materialCategoryLabel", "label": "物料种类"},
        {"key": "demandTypeLabel", "label": "需求类型"},
        {"key": "ownershipModeLabel", "label": "归属方式"},
        {"key": "sharedGroupCode", "label": "共料组编码"},
        {"key": "sharedBoardPartCode", "label": "拼料板编码"},
        {"key": "materialMark", "label": "材质"},
        {"key": "specification", "label": "规格/尺寸"},
        {"key": "stockQuantity", "label": "库存数量"},
        {"key": "unit", "label": "单位"},
        {"key": "status", "label": "状态"},
    ]
    PART_COLUMNS = [
        {"key": "partNo", "label": "零件编号"},
        {"key": "partName", "label": "零件名称"},
        {"key": "quantity", "label": "数量"},
        {"key": "completedOperation", "label": "已完成工序"},
    ]
    VIRTUAL_COLUMNS = [
        {"key": "status", "label": "状态"},
        {"key": "partNo", "label": "零件编号"},
        {"key": "partName", "label": "零件名称"},
        {"key": "currentQuantity", "label": "当前数量"},
        {"key": "completedOperation", "label": "完成工序"},
        {"key": "targetOperation", "label": "目标工序"},
    ]
    SCRAP_COLUMNS = [
        {"key": "materialCategory", "label": "物料种类"},
        {"key": "materialName", "label": "物料名称"},
        {"key": "materialMark", "label": "材质"},
        {"key": "specification", "label": "规格/尺寸"},
        {"key": "quantity", "label": "总数量"},
        {"key": "availableQuantity", "label": "可用"},
        {"key": "reservedQuantity", "label": "占用"},
        {"key": "usedQuantity", "label": "已用"},
    ]

    @classmethod
    async def query(cls, db: AsyncSession, request: dict[str, Any]) -> dict[str, Any]:
        intent = cls._clean_text(request.get("intent")) or "list_warehouses"
        warehouse_name = cls.normalize_warehouse_name(request.get("warehouseName"))
        mold_no = cls._clean_text(request.get("moldNo"))
        if request.get("readOnly") is False:
            raise ServiceException(message="仓库 AI 查询仅支持只读请求")
        if intent not in {"list_warehouses", "list_molds", "list_parts", "find_mold_warehouses"}:
            raise ServiceException(message="不支持的仓库查询意图")

        if intent == "list_warehouses":
            return cls._warehouse_list_result(request)

        if intent == "find_mold_warehouses":
            if not mold_no:
                raise ServiceException(message="查找模具号所在仓库需要提供模具号")
            return await cls._find_mold_warehouses(db, request, mold_no)

        if not warehouse_name:
            raise ServiceException(message="请指定仓库：物料库、半成品库、成品库、闲置库或车间临时库")

        if warehouse_name == "闲置库" and intent == "list_molds":
            intent = "list_parts"

        if intent == "list_molds":
            return await cls._list_molds(db, request, warehouse_name)

        if warehouse_name != "闲置库" and not mold_no:
            raise ServiceException(message="查询该仓库零件信息需要提供模具号")
        return await cls._list_parts(db, request, warehouse_name, mold_no)

    @classmethod
    def normalize_warehouse_name(cls, value: Any) -> str:
        name = cls._clean_text(value)
        if not name:
            return ""
        if name in cls.WAREHOUSE_NAMES:
            return name
        return cls.WAREHOUSE_ALIASES.get(name, name if name in cls.WAREHOUSE_NAMES else "")

    @classmethod
    def _warehouse_list_result(cls, request: dict[str, Any]) -> dict[str, Any]:
        rows = [{"warehouseName": name} for name in cls.WAREHOUSE_NAMES]
        return {
            "status": "ok",
            "intent": "list_warehouses",
            "question": cls._clean_text(request.get("question")),
            "readOnly": True,
            "warehouses": cls.WAREHOUSE_NAMES,
            "columns": cls.WAREHOUSE_COLUMNS,
            "rows": rows,
            "total": len(rows),
        }

    @classmethod
    async def _list_molds(
        cls,
        db: AsyncSession,
        request: dict[str, Any],
        warehouse_name: str,
    ) -> dict[str, Any]:
        sql = cls._mold_query_sql(warehouse_name)
        if not sql:
            rows: list[dict[str, Any]] = []
        else:
            result = await db.execute(text(sql), cls._mold_query_params(warehouse_name))
            rows = [
                cls._normalize_mold_stat_row(dict(row))
                for row in result.mappings().all()
                if warehouse_name == "物料库" or cls._clean_text(row.get("mold_no"))
            ]
        mold_nos = [row["moldNo"] for row in rows]
        return {
            "status": "ok",
            "intent": "list_molds",
            "question": cls._clean_text(request.get("question")),
            "warehouseName": warehouse_name,
            "readOnly": True,
            "moldNos": mold_nos,
            "columns": cls.MOLD_COLUMNS,
            "rows": rows,
            "total": len(rows),
        }

    @classmethod
    async def _find_mold_warehouses(
        cls,
        db: AsyncSession,
        request: dict[str, Any],
        mold_no: str,
    ) -> dict[str, Any]:
        rows: list[dict[str, Any]] = []
        for warehouse_name in cls.WAREHOUSE_NAMES:
            sql = cls._mold_warehouse_count_sql(warehouse_name)
            if not sql:
                continue
            result = await db.execute(text(sql), cls._mold_query_params(warehouse_name, mold_no))
            count = int(result.scalar() or 0)
            if count <= 0:
                continue
            rows.append(
                {
                    "warehouseName": warehouse_name,
                    "moldNo": mold_no,
                    "count": count,
                }
            )
        return {
            "status": "ok",
            "intent": "find_mold_warehouses",
            "question": cls._clean_text(request.get("question")),
            "moldNo": mold_no,
            "readOnly": True,
            "warehouses": rows,
            "columns": cls.MOLD_WAREHOUSE_COLUMNS,
            "rows": rows,
            "total": len(rows),
        }

    @classmethod
    async def _list_parts(
        cls,
        db: AsyncSession,
        request: dict[str, Any],
        warehouse_name: str,
        mold_no: str,
    ) -> dict[str, Any]:
        sql, columns = cls._part_query_sql_and_columns(warehouse_name)
        result = await db.execute(text(sql), cls._part_query_params(warehouse_name, mold_no))
        if warehouse_name == "物料库":
            material_rows = [dict(row) for row in result.mappings().all()]
            if cls._is_material_unknown_mold(mold_no):
                requirement_rows = []
                link_rows = []
            else:
                requirement_rows = await cls._material_requirement_rows(db, mold_no)
                link_rows = await cls._material_requirement_link_rows(db, mold_no)
            rows = cls._normalize_material_rows(material_rows, requirement_rows, link_rows)
            total = cls._tree_row_count(rows)
        else:
            rows = [cls._normalize_row(dict(row), warehouse_name) for row in result.mappings().all()]
            total = len(rows)
        return {
            "status": "ok",
            "intent": "list_parts",
            "question": cls._clean_text(request.get("question")),
            "warehouseName": warehouse_name,
            "moldNo": mold_no or None,
            "readOnly": True,
            "columns": columns,
            "rows": rows,
            "total": total,
        }

    @classmethod
    def _material_warehouse_mold_sources_sql(cls) -> str:
        return """
            WITH mold_sources AS (
                SELECT TRIM(COALESCE(mold.mold_no, part.mold_no, '')) AS mold_no
                FROM material
                LEFT JOIN mold
                  ON material.mold_id = mold.id
                 AND COALESCE(mold.is_deleted, 0) = 0
                LEFT JOIN part
                  ON material.part_id = part.id
                 AND COALESCE(part.is_deleted, 0) = 0
                WHERE COALESCE(material.is_deleted, 0) = 0
                  AND TRIM(COALESCE(mold.mold_no, part.mold_no, '')) <> ''
            )
        """

    @classmethod
    def _mold_query_sql(cls, warehouse_name: str) -> str:
        if warehouse_name == "物料库":
            return f"""
                {cls._material_warehouse_mold_sources_sql()}
                SELECT mold_no, COUNT(1) AS count
                FROM mold_sources
                GROUP BY mold_no
                ORDER BY mold_no
            """
        if warehouse_name in cls.PART_INVENTORY_TYPE:
            return """
                SELECT TRIM(mold_no) AS mold_no, COUNT(1) AS count
                FROM part_inventory
                WHERE inventory_type = :inventory_type
                  AND mold_no IS NOT NULL
                  AND TRIM(mold_no) <> ''
                  AND COALESCE(quantity, 0) > 0
                  AND COALESCE(inventory_status, status, 'available') <> 'depleted'
                GROUP BY TRIM(mold_no)
                ORDER BY TRIM(mold_no)
            """
        if warehouse_name == "车间临时库":
            return """
                SELECT TRIM(mold_no) AS mold_no, COUNT(1) AS count
                FROM virtual_inventory
                WHERE mold_no IS NOT NULL
                  AND TRIM(mold_no) <> ''
                  AND COALESCE(available_quantity, quantity, 0) > 0
                  AND COALESCE(status, 'available') <> 'depleted'
                GROUP BY TRIM(mold_no)
                ORDER BY TRIM(mold_no)
            """
        return ""

    @classmethod
    def _mold_warehouse_count_sql(cls, warehouse_name: str) -> str:
        if warehouse_name == "物料库":
            return f"""
                {cls._material_warehouse_mold_sources_sql()}
                SELECT COUNT(1)
                FROM mold_sources
                WHERE mold_no = :mold_no
            """
        if warehouse_name in cls.PART_INVENTORY_TYPE:
            return """
                SELECT COUNT(1)
                FROM part_inventory
                WHERE inventory_type = :inventory_type
                  AND TRIM(COALESCE(mold_no, '')) = :mold_no
                  AND COALESCE(quantity, 0) > 0
                  AND COALESCE(inventory_status, status, 'available') <> 'depleted'
            """
        if warehouse_name == "车间临时库":
            return """
                SELECT COUNT(1)
                FROM virtual_inventory
                WHERE TRIM(COALESCE(mold_no, '')) = :mold_no
                  AND COALESCE(available_quantity, quantity, 0) > 0
                  AND COALESCE(status, 'available') <> 'depleted'
            """
        return ""

    @classmethod
    def _mold_query_params(cls, warehouse_name: str, mold_no: str | None = None) -> dict[str, Any]:
        inventory_type = cls.PART_INVENTORY_TYPE.get(warehouse_name)
        params: dict[str, Any] = {"warehouse_name": warehouse_name}
        if mold_no is not None:
            params["mold_no"] = mold_no
        if inventory_type:
            params["inventory_type"] = inventory_type
        return params

    @classmethod
    def _part_query_sql_and_columns(cls, warehouse_name: str) -> tuple[str, list[dict[str, str]]]:
        if warehouse_name == "物料库":
            return (
                """
                SELECT
                    material.id AS material_id,
                    material.mold_id,
                    material.part_id,
                    material.material_no,
                    material.material_name,
                    part.part_no AS board_part_code,
                    part.part_name AS board_part_name,
                    material.material_category,
                    material.ownership_mode,
                    material.specification,
                    material.stock_quantity,
                    material.unit,
                    material.status
                FROM material
                LEFT JOIN mold
                  ON material.mold_id = mold.id
                 AND COALESCE(mold.is_deleted, 0) = 0
                LEFT JOIN part
                  ON material.part_id = part.id
                 AND COALESCE(part.is_deleted, 0) = 0
                WHERE COALESCE(material.is_deleted, 0) = 0
                  AND (
                        (
                            :mold_no IN ('-', 'unknown')
                            AND material.mold_id IS NULL
                            AND TRIM(COALESCE(mold.mold_no, mold.mold_name, '')) = ''
                        )
                     OR (
                            :mold_no NOT IN ('-', 'unknown')
                            AND TRIM(COALESCE(mold.mold_no, '')) = :mold_no
                        )
                  )
                ORDER BY material.id DESC
                """,
                cls.MATERIAL_COLUMNS,
            )
        if warehouse_name in cls.PART_INVENTORY_TYPE:
            return (
                """
                SELECT part_no, part_name, quantity, completed_operation_text
                FROM part_inventory
                WHERE inventory_type = :inventory_type
                  AND mold_no = :mold_no
                ORDER BY id
                """,
                cls.PART_COLUMNS,
            )
        if warehouse_name == "车间临时库":
            return (
                """
                SELECT
                    status,
                    part_no,
                    part_name,
                    COALESCE(available_quantity, quantity, 0) AS current_quantity,
                    COALESCE(source_operation_name, operation_name) AS completed_operation,
                    target_operation_name AS target_operation
                FROM virtual_inventory
                WHERE mold_no = :mold_no
                ORDER BY id DESC
                """,
                cls.VIRTUAL_COLUMNS,
            )
        if warehouse_name == "闲置库":
            return (
                """
                SELECT
                    material_category,
                    material_name,
                    material_mark,
                    specification,
                    length,
                    width,
                    height,
                    quantity,
                    available_quantity,
                    reserved_quantity,
                    used_quantity
                FROM scrap_inventory
                WHERE is_deleted = 0
                ORDER BY id DESC
                """,
                cls.SCRAP_COLUMNS,
            )
        raise ServiceException(message="不支持的仓库类型")

    @classmethod
    def _part_query_params(cls, warehouse_name: str, mold_no: str) -> dict[str, Any]:
        params: dict[str, Any] = {
            "mold_no": mold_no,
            "warehouse_name": warehouse_name,
        }
        inventory_type = cls.PART_INVENTORY_TYPE.get(warehouse_name)
        if inventory_type:
            params["inventory_type"] = inventory_type
        return params

    @classmethod
    async def _material_requirement_rows(cls, db: AsyncSession, mold_no: str) -> list[dict[str, Any]]:
        result = await db.execute(
            text(
                """
                SELECT
                    material_requirement.id AS requirement_id,
                    material_requirement.mold_id,
                    material_requirement.part_id,
                    material_requirement.scope_type,
                    material_requirement.shared_group_code,
                    material_requirement.board_part_code,
                    material_requirement.board_part_name,
                    material_requirement.material_id,
                    material_requirement.material_no,
                    material_requirement.material_name,
                    material_requirement.material_category,
                    material_requirement.material_specification,
                    material_requirement.unit,
                    material_requirement.inventory_identity_key,
                    part.part_no AS requirement_part_no,
                    part.part_name AS requirement_part_name
                FROM material_requirement
                LEFT JOIN mold
                  ON material_requirement.mold_id = mold.id
                 AND COALESCE(mold.is_deleted, 0) = 0
                LEFT JOIN part
                  ON material_requirement.part_id = part.id
                 AND COALESCE(part.is_deleted, 0) = 0
                WHERE COALESCE(material_requirement.is_deleted, 0) = 0
                  AND (
                        TRIM(COALESCE(mold.mold_no, '')) = :mold_no
                     OR TRIM(COALESCE(part.mold_no, '')) = :mold_no
                  )
                ORDER BY
                    material_requirement.scope_type ASC,
                    CASE WHEN material_requirement.shared_group_code IS NULL THEN 1 ELSE 0 END ASC,
                    material_requirement.shared_group_code ASC,
                    material_requirement.id ASC
                """
            ),
            {"mold_no": mold_no},
        )
        return [dict(row) for row in result.mappings().all()]

    @classmethod
    async def _material_requirement_link_rows(cls, db: AsyncSession, mold_no: str) -> list[dict[str, Any]]:
        result = await db.execute(
            text(
                """
                SELECT
                    material_requirement_part_link.requirement_id,
                    material_requirement_part_link.part_id,
                    COALESCE(material_requirement_part_link.source_part_code, linked_part.part_no) AS source_part_code,
                    COALESCE(material_requirement_part_link.source_part_name, linked_part.part_name) AS source_part_name
                FROM material_requirement_part_link
                JOIN material_requirement
                  ON material_requirement_part_link.requirement_id = material_requirement.id
                 AND COALESCE(material_requirement.is_deleted, 0) = 0
                LEFT JOIN mold
                  ON material_requirement.mold_id = mold.id
                 AND COALESCE(mold.is_deleted, 0) = 0
                LEFT JOIN part AS requirement_part
                  ON material_requirement.part_id = requirement_part.id
                 AND COALESCE(requirement_part.is_deleted, 0) = 0
                LEFT JOIN part AS linked_part
                  ON material_requirement_part_link.part_id = linked_part.id
                 AND COALESCE(linked_part.is_deleted, 0) = 0
                WHERE COALESCE(material_requirement_part_link.is_deleted, 0) = 0
                  AND (
                        TRIM(COALESCE(mold.mold_no, '')) = :mold_no
                     OR TRIM(COALESCE(requirement_part.mold_no, '')) = :mold_no
                  )
                ORDER BY material_requirement_part_link.requirement_id ASC, material_requirement_part_link.id ASC
                """
            ),
            {"mold_no": mold_no},
        )
        return [dict(row) for row in result.mappings().all()]

    @classmethod
    def _normalize_row(cls, row: dict[str, Any], warehouse_name: str) -> dict[str, Any]:
        if warehouse_name == "物料库":
            return cls._normalize_material_row(row)
        if warehouse_name in cls.PART_INVENTORY_TYPE:
            return {
                "partNo": cls._clean_text(row.get("part_no")),
                "partName": cls._clean_text(row.get("part_name")),
                "quantity": cls._number(row.get("quantity")),
                "completedOperation": cls._clean_text(row.get("completed_operation_text")),
            }
        if warehouse_name == "车间临时库":
            return {
                "status": cls._inventory_status_label(row.get("status")),
                "partNo": cls._clean_text(row.get("part_no")),
                "partName": cls._clean_text(row.get("part_name")),
                "currentQuantity": cls._number(row.get("current_quantity")),
                "completedOperation": cls._clean_text(row.get("completed_operation")),
                "targetOperation": cls._clean_text(row.get("target_operation")),
            }
        return {
            "materialCategory": cls._material_category_label(row.get("material_category")),
            "materialName": cls._clean_text(row.get("material_name")),
            "materialMark": cls._clean_text(row.get("material_mark")),
            "specification": cls._scrap_specification(row),
            "quantity": cls._number(row.get("quantity")),
            "availableQuantity": cls._number(row.get("available_quantity")),
            "reservedQuantity": cls._number(row.get("reserved_quantity")),
            "usedQuantity": cls._number(row.get("used_quantity")),
        }

    @classmethod
    def _normalize_mold_stat_row(cls, row: dict[str, Any]) -> dict[str, Any]:
        return {
            "moldNo": cls._clean_text(row.get("mold_no")) or "-",
            "count": cls._number(row.get("count")) or 0,
        }

    @classmethod
    def _is_material_unknown_mold(cls, mold_no: str | None) -> bool:
        return cls._clean_text(mold_no).lower() in {"-", "unknown"}

    @classmethod
    def _normalize_material_rows(
        cls,
        material_rows: list[dict[str, Any]],
        requirement_rows: list[dict[str, Any]] | None = None,
        link_rows: list[dict[str, Any]] | None = None,
    ) -> list[dict[str, Any]]:
        requirements = cls._prepare_material_requirements(requirement_rows or [], link_rows or [])
        enriched_rows: list[dict[str, Any]] = []
        for material_row in material_rows:
            row = cls._normalize_material_row(material_row)
            requirement = cls._match_material_requirement(row, requirements)
            row = cls._apply_material_requirement(row, requirement)
            enriched_rows.append(row)

        master_by_key: dict[str, dict[str, Any]] = {}
        for row in enriched_rows:
            if row.get("scopeType") == "shared_group" and not cls._is_shared_follower_row(row):
                key = cls._shared_group_key(row)
                if key:
                    master_by_key[key] = row

        output_rows: list[dict[str, Any]] = []
        child_keys_by_parent: dict[str, set[str]] = {}
        for row in enriched_rows:
            key = cls._shared_group_key(row)
            parent = master_by_key.get(key) if key else None
            if parent is not None and parent is not row and cls._is_shared_follower_row(row):
                cls._append_material_child(parent, cls._material_child_row(row, parent), child_keys_by_parent)
                continue
            output_rows.append(row)

        for requirement in requirements:
            if requirement.get("scope_type") != "shared_group":
                continue
            key = cls._shared_group_key_from_requirement(requirement)
            parent = master_by_key.get(key)
            if parent is None:
                continue
            for child in cls._requirement_child_rows(requirement, parent):
                cls._append_material_child(parent, child, child_keys_by_parent)

        for row in output_rows:
            children = row.get("children")
            if isinstance(children, list):
                children.sort(key=lambda item: (str(item.get("partNo") or ""), str(item.get("partName") or "")))
        return output_rows

    @classmethod
    def _normalize_material_row(cls, row: dict[str, Any]) -> dict[str, Any]:
        material_category = cls._clean_text(row.get("material_category"))
        return {
            "materialId": cls._number(row.get("material_id")),
            "moldId": cls._number(row.get("mold_id")),
            "partId": cls._number(row.get("part_id")),
            "materialNo": cls._clean_text(row.get("material_no")),
            "materialName": cls._clean_text(row.get("material_name")),
            "partNo": cls._clean_text(row.get("board_part_code")),
            "partName": cls._clean_text(row.get("board_part_name")),
            "materialCategory": material_category,
            "materialCategoryLabel": cls._material_category_label(material_category),
            "ownershipMode": cls._clean_text(row.get("ownership_mode")),
            "ownershipModeLabel": cls._ownership_mode_label(row.get("ownership_mode"), material_category),
            "materialMark": cls._clean_text(row.get("material_name")),
            "specification": cls._clean_text(row.get("specification")),
            "stockQuantity": cls._number(row.get("stock_quantity")),
            "unit": cls._clean_text(row.get("unit")),
            "status": cls._material_status_label(row.get("status")),
            "rowKind": "material",
            "scopeType": "",
            "sharedGroupCode": "",
            "sharedBoardPartCode": "",
            "sharedBoardPartName": "",
            "parentMaterialNo": "",
            "sourceMaterialNo": "",
            "children": [],
        }

    @classmethod
    def _prepare_material_requirements(
        cls,
        requirement_rows: list[dict[str, Any]],
        link_rows: list[dict[str, Any]],
    ) -> list[dict[str, Any]]:
        links_by_requirement: dict[Any, list[dict[str, Any]]] = {}
        for link in link_rows:
            links_by_requirement.setdefault(link.get("requirement_id"), []).append(link)
        requirements: list[dict[str, Any]] = []
        for requirement in requirement_rows:
            payload = dict(requirement)
            payload["links"] = links_by_requirement.get(requirement.get("requirement_id"), [])
            requirements.append(payload)
        return requirements

    @classmethod
    def _match_material_requirement(
        cls,
        row: dict[str, Any],
        requirements: list[dict[str, Any]],
    ) -> dict[str, Any] | None:
        best_requirement: dict[str, Any] | None = None
        best_score = 0
        material_id = row.get("materialId")
        part_id = row.get("partId")
        part_no = cls._normalize_code(row.get("partNo"))
        for requirement in requirements:
            score = 0
            if material_id not in (None, "") and cls._ids_equal(requirement.get("material_id"), material_id):
                score += 8
            if part_id not in (None, "") and cls._ids_equal(requirement.get("part_id"), part_id):
                score += 6
            requirement_part_no = cls._normalize_code(
                requirement.get("board_part_code") or requirement.get("requirement_part_no")
            )
            if part_no and requirement_part_no == part_no:
                score += 3
            if cls._requirement_links_part(requirement, part_id, part_no):
                score += 3
            if score > 0 and requirement.get("scope_type") == "shared_group":
                score += 1
            if score > best_score:
                best_score = score
                best_requirement = requirement
        return best_requirement if best_score > 0 else None

    @classmethod
    def _apply_material_requirement(
        cls,
        row: dict[str, Any],
        requirement: dict[str, Any] | None,
    ) -> dict[str, Any]:
        if requirement is None:
            row["demandTypeLabel"] = cls._fallback_demand_type_label(row)
            return row
        scope_type = cls._clean_text(requirement.get("scope_type"))
        shared_group_code = cls._clean_text(requirement.get("shared_group_code"))
        shared_board_code = cls._clean_text(requirement.get("board_part_code")) or shared_group_code
        row["scopeType"] = scope_type
        row["sharedGroupCode"] = shared_group_code
        row["sharedBoardPartCode"] = shared_board_code
        row["sharedBoardPartName"] = cls._clean_text(requirement.get("board_part_name"))
        row["demandTypeLabel"] = cls._material_demand_type_label(row, scope_type, shared_board_code)
        return row

    @classmethod
    def _requirement_child_rows(cls, requirement: dict[str, Any], parent: dict[str, Any]) -> list[dict[str, Any]]:
        child_rows: list[dict[str, Any]] = []
        parent_part_no = cls._normalize_code(parent.get("partNo"))
        links = requirement.get("links") if isinstance(requirement.get("links"), list) else []
        sources = links or [requirement]
        for source in sources:
            part_no = cls._clean_text(
                source.get("source_part_code")
                or source.get("part_no")
                or requirement.get("requirement_part_no")
                or requirement.get("board_part_code")
            )
            if not part_no or cls._normalize_code(part_no) == parent_part_no:
                continue
            part_name = cls._clean_text(
                source.get("source_part_name")
                or source.get("part_name")
                or requirement.get("requirement_part_name")
                or requirement.get("board_part_name")
            )
            child_rows.append(
                {
                    "materialId": requirement.get("material_id"),
                    "partId": source.get("part_id") or requirement.get("part_id"),
                    "materialNo": "",
                    "materialName": "",
                    "partNo": part_no,
                    "partName": part_name,
                    "materialCategory": parent.get("materialCategory") or cls._clean_text(requirement.get("material_category")),
                    "materialCategoryLabel": parent.get("materialCategoryLabel")
                    or cls._material_category_label(requirement.get("material_category")),
                    "demandTypeLabel": "拼料板",
                    "ownershipMode": parent.get("ownershipMode") or "",
                    "ownershipModeLabel": parent.get("ownershipModeLabel") or "",
                    "materialMark": "",
                    "specification": "",
                    "stockQuantity": None,
                    "unit": "",
                    "status": "",
                    "rowKind": "shared_follower",
                    "scopeType": "shared_group",
                    "sharedGroupCode": parent.get("sharedGroupCode") or cls._clean_text(requirement.get("shared_group_code")),
                    "sharedBoardPartCode": parent.get("sharedBoardPartCode")
                    or cls._clean_text(requirement.get("board_part_code")),
                    "sharedBoardPartName": parent.get("sharedBoardPartName")
                    or cls._clean_text(requirement.get("board_part_name")),
                    "parentMaterialNo": parent.get("materialNo") or "",
                    "sourceMaterialNo": cls._clean_text(requirement.get("material_no")),
                    "children": [],
                }
            )
        return child_rows

    @classmethod
    def _material_child_row(cls, row: dict[str, Any], parent: dict[str, Any]) -> dict[str, Any]:
        return {
            **row,
            "materialNo": "",
            "materialName": "",
            "materialMark": "",
            "specification": "",
            "stockQuantity": None,
            "unit": "",
            "status": "",
            "rowKind": "shared_follower",
            "demandTypeLabel": "拼料板",
            "ownershipModeLabel": parent.get("ownershipModeLabel") or "",
            "parentMaterialNo": parent.get("materialNo") or "",
            "sourceMaterialNo": row.get("materialNo") or "",
            "children": [],
        }

    @classmethod
    def _append_material_child(
        cls,
        parent: dict[str, Any],
        child: dict[str, Any],
        child_keys_by_parent: dict[str, set[str]],
    ) -> None:
        parent_key = str(parent.get("materialNo") or parent.get("materialId") or cls._shared_group_key(parent))
        child_key = str(child.get("partNo") or child.get("partId") or child.get("sourceMaterialNo") or "")
        if not child_key:
            return
        existing = child_keys_by_parent.setdefault(parent_key, set())
        if child_key in existing:
            return
        existing.add(child_key)
        children = parent.get("children")
        if not isinstance(children, list):
            children = []
            parent["children"] = children
        children.append(child)

    @classmethod
    def _requirement_links_part(cls, requirement: dict[str, Any], part_id: Any, part_no: str) -> bool:
        links = requirement.get("links") if isinstance(requirement.get("links"), list) else []
        for link in links:
            if part_id not in (None, "") and cls._ids_equal(link.get("part_id"), part_id):
                return True
            link_part_no = cls._normalize_code(link.get("source_part_code") or link.get("part_no"))
            if part_no and link_part_no == part_no:
                return True
        return False

    @classmethod
    def _material_demand_type_label(cls, row: dict[str, Any], scope_type: str, shared_board_code: str) -> str:
        if row.get("materialCategory") != MaterialService.MATERIAL_CATEGORY_STEEL:
            return "标准需求"
        if scope_type == "shared_group":
            if cls._normalize_code(row.get("partNo")) and cls._normalize_code(row.get("partNo")) != cls._normalize_code(shared_board_code):
                return "拼料板"
            return "共料主板"
        if scope_type == "part":
            return "独占料"
        return cls._fallback_demand_type_label(row)

    @classmethod
    def _fallback_demand_type_label(cls, row: dict[str, Any]) -> str:
        if row.get("materialCategory") != MaterialService.MATERIAL_CATEGORY_STEEL:
            return "标准需求"
        if row.get("partId") not in (None, ""):
            return "独占料"
        return "共料板"

    @classmethod
    def _is_shared_follower_row(cls, row: dict[str, Any]) -> bool:
        shared_board_code = row.get("sharedBoardPartCode") or row.get("sharedGroupCode")
        return (
            row.get("scopeType") == "shared_group"
            and bool(cls._normalize_code(row.get("partNo")))
            and bool(cls._normalize_code(shared_board_code))
            and cls._normalize_code(row.get("partNo")) != cls._normalize_code(shared_board_code)
        )

    @classmethod
    def _shared_group_key(cls, row: dict[str, Any]) -> str:
        return cls._normalize_code(row.get("sharedBoardPartCode") or row.get("sharedGroupCode"))

    @classmethod
    def _shared_group_key_from_requirement(cls, requirement: dict[str, Any]) -> str:
        return cls._normalize_code(requirement.get("board_part_code") or requirement.get("shared_group_code"))

    @classmethod
    def _material_category_label(cls, value: Any) -> str:
        material_category = cls._clean_text(value)
        if not material_category:
            return "-"
        return MaterialService.label_material_category(material_category)

    @classmethod
    def _ownership_mode_label(cls, ownership_mode: Any, material_category: str | None = None) -> str:
        normalized = MaterialService.normalize_ownership_mode(
            cls._clean_text(ownership_mode),
            material_category=material_category,
        )
        return MaterialService.OWNERSHIP_MODE_LABEL_MAP.get(normalized, normalized)

    @classmethod
    def _tree_row_count(cls, rows: list[dict[str, Any]]) -> int:
        return sum(1 + len(row.get("children") if isinstance(row.get("children"), list) else []) for row in rows)

    @staticmethod
    def _normalize_code(value: Any) -> str:
        return str(value or "").strip().upper()

    @staticmethod
    def _ids_equal(left: Any, right: Any) -> bool:
        if left in (None, "") or right in (None, ""):
            return False
        try:
            return int(left) == int(right)
        except (TypeError, ValueError):
            return str(left) == str(right)

    @classmethod
    def _scrap_specification(cls, row: dict[str, Any]) -> str:
        specification = cls._clean_text(row.get("specification"))
        if specification:
            return specification
        dimensions = [cls._clean_text(row.get(key)) for key in ("length", "width", "height")]
        dimensions = [item for item in dimensions if item]
        return " x ".join(dimensions)

    @classmethod
    def _material_status_label(cls, value: Any) -> str:
        status = cls._clean_text(value)
        if status == "disabled":
            return "停用"
        if status == "active":
            return "启用"
        return status

    @classmethod
    def _inventory_status_label(cls, value: Any) -> str:
        status = cls._clean_text(value)
        if not status:
            return "-"
        return cls.INVENTORY_STATUS_LABELS.get(status.lower(), status)

    @staticmethod
    def _clean_text(value: Any) -> str:
        return str(value or "").strip()

    @staticmethod
    def _number(value: Any) -> int | float | None:
        if value in (None, ""):
            return None
        if isinstance(value, Decimal):
            value = float(value)
        if isinstance(value, float) and value.is_integer():
            return int(value)
        return value
