"""初始化委外加工商「分类→工序」映射，并同步供应商能力。"""
import asyncio
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from config.database import async_engine
from module_entrust.entity.do.entrust_do import EntrustCategoryProcessMapping, EntrustProcessCode
from module_entrust.service.supplier_service import SupplierService


# 分类名称 → 工序名称列表（按 entrust_process_codes.name 精确匹配）
CATEGORY_PROCESS_NAMES: dict[str, list[str]] = {
    # 全工艺
    '全加工零件': '__ALL__',
    # 线切割
    '快丝': ['快丝'],
    '中丝': ['中丝'],
    '慢丝': ['慢丝'],
    '快走丝': ['快丝'],
    '中走丝': ['中丝'],
    '慢走丝': ['慢丝'],
    '沙迪克慢丝': ['慢丝'],
    '沙迪克慢丝（较贵）': ['慢丝'],
    '沙迪克慢丝(较贵)': ['慢丝'],
    '沙迪克慢丝（收费）': ['慢丝'],
    '沙迪克慢丝(收费)': ['慢丝'],
    # 组合分类中的单项（supplier.category 按 /、,， 拆分后匹配）
    '小磨床': ['小磨床'],
}


async def load_process_name_to_id(db: AsyncSession) -> dict[str, int]:
    rows = (await db.execute(
        select(EntrustProcessCode).where(EntrustProcessCode.is_active == 1)
    )).scalars().all()
    return {r.name: r.id for r in rows}


async def resolve_process_ids(name_to_id: dict[str, int], process_names) -> list[int]:
    if process_names == '__ALL__':
        return sorted(name_to_id.values())
    ids: list[int] = []
    for name in process_names:
        pid = name_to_id.get(name)
        if pid is None:
            raise KeyError(f'工序不存在: {name}')
        if pid not in ids:
            ids.append(pid)
    return ids


async def upsert_mappings(db: AsyncSession) -> int:
    name_to_id = await load_process_name_to_id(db)
    if not name_to_id:
        raise RuntimeError('entrust_process_codes 为空，请先维护工序字典')

    existing = {
        r.category_name: r
        for r in (await db.execute(select(EntrustCategoryProcessMapping))).scalars().all()
    }

    changed = 0
    for category_name, process_names in CATEGORY_PROCESS_NAMES.items():
        code_ids = await resolve_process_ids(name_to_id, process_names)
        row = existing.get(category_name)
        if row:
            if sorted(row.process_code_ids or []) != sorted(code_ids):
                row.process_code_ids = code_ids
                row.is_active = 1
                changed += 1
            continue
        db.add(EntrustCategoryProcessMapping(
            category_name=category_name,
            process_code_ids=code_ids,
            is_active=1,
            remark='系统初始化',
        ))
        changed += 1

    await db.flush()
    return changed


async def main():
    async with AsyncSession(async_engine) as db:
        name_to_id = await load_process_name_to_id(db)
        print('当前工序:', ', '.join(f'{n}(id={i})' for n, i in sorted(name_to_id.items(), key=lambda x: x[1])))

        changed = await upsert_mappings(db)
        await db.commit()
        print(f'分类映射 upsert 完成，变更 {changed} 条')

        synced = await SupplierService.sync_all_suppliers_capabilities(db)
        print(f'已同步 {synced} 家加工商能力')


if __name__ == '__main__':
    asyncio.run(main())
