"""
委外工单生成时 — 导出原料收货信息 JSON
"""
import json
import logging
import os

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from module_entrust.entity.do.entrust_do import (
    EntrustOutsourceRequest,
    EntrustSupplier,
)

logger = logging.getLogger(__name__)


def _format_spec(spec: str) -> str:
    """将 '264.00×37.00×38.00' 格式转为 '264.00L×37.00W×38.00T'"""
    if not spec:
        return ''
    parts = spec.split('×')
    if len(parts) == 3:
        return f'{parts[0]}L×{parts[1]}W×{parts[2]}T'
    return spec

# 输出目录（相对于项目根目录）
OUTPUT_DIR = os.path.normpath(os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))),
    'uploads', '委外原料收货信息',
))


async def generate_order_receiving_json(db: AsyncSession, order) -> list[str]:
    """
    生成委外工单的原料收货信息 JSON 文件，按模具号拆分。
    每个模具号生成一个独立 JSON 文件。

    返回写入的文件路径列表，失败返回空列表。
    """
    try:
        # 1. 查供应商地址
        address = ''
        if order.supplier_id:
            sup = (await db.execute(
                select(EntrustSupplier).where(EntrustSupplier.id == order.supplier_id)
            )).scalar_one_or_none()
            if sup:
                parts = [sup.province, sup.city, sup.district, sup.address]
                address = ''.join(a for a in parts if a)

        # 2. 查询价单 scope_json，按模具号分组
        mold_map = {}
        if order.request_id:
            req = (await db.execute(
                select(EntrustOutsourceRequest).where(EntrustOutsourceRequest.id == order.request_id)
            )).scalar_one_or_none()
            if req and req.scope_json:
                for item in req.scope_json:
                    mc = item.get('mold_code', '')
                    if mc not in mold_map:
                        mold_map[mc] = []
                    mold_map[mc].append({
                        'part_no': item.get('part_no', ''),
                        'part_name': item.get('part_name', ''),
                        'qty': item.get('qty', 1),
                        'spec': _format_spec(item.get('spec', '')),
                        'material': item.get('material', ''),
                    })

        # 3. 每个模具号生成一个 JSON 文件
        os.makedirs(OUTPUT_DIR, exist_ok=True)
        paths = []
        for mc, parts in mold_map.items():
            data = {
                'order_no': order.order_no,
                'supplier_address': address,
                'mold_code': mc,
                'parts': parts,
            }
            suffix = f'_{mc}' if mc else ''
            filename = f'{order.order_no}{suffix}.json'
            filepath = os.path.join(OUTPUT_DIR, filename)
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            paths.append(filepath)
            logger.info(f'[原料收货JSON] 已生成: {filepath}')

        # 没有零件时也生成一个基础文件
        if not mold_map:
            data = {
                'order_no': order.order_no,
                'supplier_address': address,
                'mold_code': '',
                'parts': [],
            }
            filename = f'{order.order_no}.json'
            filepath = os.path.join(OUTPUT_DIR, filename)
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            paths.append(filepath)

        return paths

    except Exception as e:
        logger.error(f'[原料收货JSON] 生成失败 order={getattr(order, "order_no", "?")}: {e}')
        return []


def delete_order_json(order_no: str) -> bool:
    """删除指定工单号的所有原料收货 JSON 文件（含多模具拆分文件）"""
    try:
        deleted = False
        if not os.path.isdir(OUTPUT_DIR):
            return False
        for fname in os.listdir(OUTPUT_DIR):
            if fname.startswith(f'{order_no}_') and fname.endswith('.json'):
                os.remove(os.path.join(OUTPUT_DIR, fname))
                deleted = True
            elif fname == f'{order_no}.json':
                os.remove(os.path.join(OUTPUT_DIR, fname))
                deleted = True
        if deleted:
            logger.info(f'[原料收货JSON] 已删除工单 {order_no} 的所有JSON文件')
        return deleted
    except Exception as e:
        logger.error(f'[原料收货JSON] 删除失败 order_no={order_no}: {e}')
        return False
