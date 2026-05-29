"""
工序代码与工艺路线解析服务（数据来自 entrust_process_codes / entrust_process_routes）
"""
from __future__ import annotations

import re

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from module_entrust.entity.do.entrust_do import EntrustProcessCode, EntrustProcessMethod, EntrustProcessRoute

# 路线分隔：M-WC-QC；兼容中文破折号
_ROUTE_SPLIT = re.compile(r'[-－—]')


class ProcessService:
    """工序字典与路线展示"""

    @staticmethod
    async def get_code_map(db: AsyncSession) -> dict[str, dict]:
        stmt = (
            select(EntrustProcessCode)
            .where(EntrustProcessCode.is_active == 1)
            .order_by(EntrustProcessCode.sort_no, EntrustProcessCode.id)
        )
        rows = (await db.execute(stmt)).scalars().all()
        return {
            r.code: {
                'id': r.id,
                'code': r.code,
                'name': r.name,
                'equipment': r.equipment,
                'tolerance': r.tolerance,
                'price_note': r.price_note,
            }
            for r in rows
        }

    @staticmethod
    def parse_route_codes(route_str: str | None) -> list[str]:
        if not route_str or not str(route_str).strip():
            return []
        return [p.strip() for p in _ROUTE_SPLIT.split(str(route_str).strip()) if p.strip()]

    @staticmethod
    def format_route_display(route_str: str | None, code_map: dict[str, dict]) -> str:
        """将 M-WC-QC 转为「大水磨-快丝-质检」"""
        parts = ProcessService.parse_route_codes(route_str)
        if not parts:
            return route_str or ''
        names = []
        for code in parts:
            info = code_map.get(code)
            names.append(info['name'] if info else code)
        return '-'.join(names)

    @staticmethod
    async def list_codes(db: AsyncSession) -> list[dict]:
        code_map = await ProcessService.get_code_map(db)
        return list(code_map.values())

    @staticmethod
    async def list_routes(db: AsyncSession, keyword: str | None = None, limit: int = 200) -> list[dict]:
        stmt = select(EntrustProcessRoute).order_by(EntrustProcessRoute.sort_no, EntrustProcessRoute.id)
        if keyword:
            stmt = stmt.where(EntrustProcessRoute.route_code.ilike(f'%{keyword}%'))
        if limit > 0:
            stmt = stmt.limit(limit)
        rows = (await db.execute(stmt)).scalars().all()
        code_map = await ProcessService.get_code_map(db)
        out = []
        for r in rows:
            out.append({
                'id': r.id,
                'routeCode': r.route_code,
                'displayName': ProcessService.format_route_display(r.route_code, code_map),
                'sortNo': r.sort_no,
            })
        return out

    @staticmethod
    async def explain_route(db: AsyncSession, route_str: str) -> dict:
        code_map = await ProcessService.get_code_map(db)
        codes = ProcessService.parse_route_codes(route_str)
        steps = []
        for code in codes:
            info = code_map.get(code)
            steps.append({
                'code': code,
                'name': info['name'] if info else code,
                'equipment': info.get('equipment') if info else None,
                'known': code in code_map,
            })
        return {
            'routeCode': route_str,
            'displayName': ProcessService.format_route_display(route_str, code_map),
            'steps': steps,
        }

    @staticmethod
    async def map_route_to_method_ids(db: AsyncSession, route_str: str | None) -> list[int]:
        """将核算工艺路线（如 M-WC-QC）映射为 entrust_process_methods 的 id 列表。"""
        codes = ProcessService.parse_route_codes(route_str)
        if not codes:
            return []
        code_map = await ProcessService.get_code_map(db)
        pm_rows = (await db.execute(select(EntrustProcessMethod))).scalars().all()
        name_to_id = {r.name: r.id for r in pm_rows}
        ids: list[int] = []
        for code in codes:
            info = code_map.get(code)
            name = (info['name'] if info else None) or code
            mid = name_to_id.get(name)
            if mid is None and info is None:
                mid = name_to_id.get(code)
            if mid is not None and mid not in ids:
                ids.append(mid)
        return ids

    @staticmethod
    async def map_route_to_code_ids(db: AsyncSession, route_str: str | None) -> list[int]:
        """将核算工艺路线（如 M-WC-QC）直接映射为 entrust_process_codes 的 id 列表。
        用于匹配加工商能力时使用，全程数字ID不经过字符串匹配。"""
        codes = ProcessService.parse_route_codes(route_str)
        if not codes:
            return []
        code_map = await ProcessService.get_code_map(db)
        ids: list[int] = []
        for code in codes:
            info = code_map.get(code)
            if info and info['id'] not in ids:
                ids.append(info['id'])
        return ids
