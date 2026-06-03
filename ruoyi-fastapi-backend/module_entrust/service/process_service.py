"""
工序代码与工艺路线解析服务（数据来自 entrust_process_codes / entrust_process_routes）
"""
from __future__ import annotations

import re

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from module_entrust.entity.do.entrust_do import EntrustProcessCode, EntrustProcessMethod, EntrustProcessRoute, EntrustPart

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

    @staticmethod
    async def route_to_process_names(db: AsyncSession, route_str: str | None) -> list[str]:
        """将核算工艺路线转为工序名称列表（支持 SS / M-WC-QC 及 开粗→精铣 两种格式）"""
        if not route_str or not str(route_str).strip():
            return []

        raw = str(route_str).strip()
        tokens: list[str] = []
        if '→' in raw or '->' in raw:
            tokens = [p.strip() for p in re.split(r'→|->', raw) if p.strip()]
        else:
            tokens = ProcessService.parse_route_codes(raw)
            if len(tokens) == 1 and tokens[0] == raw and ('-' in raw or '－' in raw or '—' in raw):
                tokens = [p.strip() for p in _ROUTE_SPLIT.split(raw) if p.strip()]

        if not tokens:
            return []

        code_map = await ProcessService.get_code_map(db)
        names: list[str] = []
        for token in tokens:
            info = code_map.get(token)
            name = info['name'] if info else token
            if name and name not in names:
                names.append(name)
        return names

    @staticmethod
    async def enrich_scope_json(
        db: AsyncSession,
        scope_json: list | None,
        project_id: int | None = None,
    ) -> list:
        """补全 scope_json 中每行的 processes（兼容历史询价单）"""
        if not scope_json or not isinstance(scope_json, list):
            return []

        pm_rows = (await db.execute(select(EntrustProcessMethod))).scalars().all()
        pm_map = {r.id: r.name for r in pm_rows}

        parts_map: dict[str, EntrustPart] = {}
        if project_id:
            parts = (await db.execute(
                select(EntrustPart).where(EntrustPart.project_id == project_id)
            )).scalars().all()
            parts_map = {p.part_no: p for p in parts if p.part_no}

        enriched: list[dict] = []
        for raw in scope_json:
            item = dict(raw) if isinstance(raw, dict) else {}
            processes = item.get('processes') or []
            if isinstance(processes, list) and processes:
                enriched.append(item)
                continue

            part = parts_map.get(item.get('part_no') or '')

            if part and part.processes_json and isinstance(part.processes_json, list) and part.processes_json:
                item['processes'] = [str(p) for p in part.processes_json if p]
            elif part and part.process_method_ids:
                item['processes'] = [
                    pm_map.get(int(pid), '')
                    for pid in part.process_method_ids
                    if pm_map.get(int(pid))
                ]

            if not item.get('processes'):
                route = item.get('accounting_process') or (part.accounting_process if part else None)
                if route:
                    item['processes'] = await ProcessService.route_to_process_names(db, route)

            item['processes'] = item.get('processes') or []
            enriched.append(item)
        return enriched
