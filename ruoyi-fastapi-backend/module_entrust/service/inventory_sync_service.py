"""
成品确认收货后 — 同步写入远程 part_inventory 入库记录
"""
import logging
from datetime import datetime

from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession

from config.external_db import get_outsource_db_session_factory
from module_entrust.entity.do.entrust_do import (
    EntrustOrderPart,
    EntrustProductShipmentLine,
    EntrustProject,
)

logger = logging.getLogger(__name__)

# 仓库映射：零件委外 → 成品仓库(WL03)，工序委外 → 半成品仓库(WL02)
_WAREHOUSE_MAP = {
    'finished': {'id': 920303, 'no': 'WL03', 'name': '成品库'},
    'semi_finished': {'id': 920302, 'no': 'WL02', 'name': '半成品库'},
}

_INSERT_SQL = text("""
    INSERT INTO part_inventory (
        inventory_no, inventory_type,
        warehouse_id, warehouse_no, warehouse_name,
        mold_no, part_no, part_name,
        quantity, unit,
        completed_operation_text,
        delivery_no, source_type, source_no, status,
        created_at, updated_at, created_by, updated_by
    ) VALUES (
        :inventory_no, :inventory_type,
        :warehouse_id, :warehouse_no, :warehouse_name,
        :mold_no, :part_no, :part_name,
        :quantity, :unit,
        :completed_operation_text,
        :delivery_no, :source_type, :source_no, :status,
        :created_at, :updated_at, :created_by, :updated_by
    )
""")


def _map_inventory_type(outsource_type: str, is_end_operation: bool | None = None) -> str:
    """委外类型 + 是否末道工序 → 库存类别"""
    if outsource_type == 'operation':
        if is_end_operation is True:
            return 'finished'
        return 'semi_finished'
    return 'finished'


async def _gen_inventory_no(remote_db: AsyncSession) -> str:
    """生成 inventory_no：PI-YYYYMMDD-NNN"""
    today_str = datetime.now().strftime('%Y%m%d')
    prefix = f'PI-{today_str}-'
    row = await remote_db.execute(
        text("SELECT MAX(inventory_no) FROM part_inventory WHERE inventory_no LIKE :p"),
        {'p': f'{prefix}%'},
    )
    max_no = row.scalar()
    if max_no:
        try:
            seq = int(max_no.split('-')[-1])
        except (ValueError, IndexError):
            seq = 0
    else:
        seq = 0
    return f'{prefix}{seq + 1:03d}'


async def sync_receipt_to_inventory(
    local_db: AsyncSession,
    tracking_no: str,
    order_no: str,
    project_id: int | None,
    line_receipts: list[dict],
    user_id: int | None = None,
    outsource_type: str | None = None,
) -> int:
    """
    确认收货后，将收货零件批量写入远程 part_inventory。

    返回写入的行数，失败返回 0（不抛异常，不影响收货主流程）。
    """
    try:
        factory = get_outsource_db_session_factory()
        if not factory:
            logger.warning('[入库同步] 未配置 OUTSOURCE_DB 连接，跳过')
            return 0

        default_inventory_type = _map_inventory_type(outsource_type or 'part')
        if project_id and not outsource_type:
            project = (await local_db.execute(
                select(EntrustProject.outsource_type).where(EntrustProject.id == project_id)
            )).scalar_one_or_none()
            if project:
                default_inventory_type = _map_inventory_type(project)
        delivery_no = tracking_no or ''
        source_no = order_no or ''
        now = datetime.now()

        # 1. 收集所有发货明细 line_id → 查出 order_part_id + part_no + part_name
        line_ids = [item['line_id'] for item in line_receipts if item.get('line_id')]
        if not line_ids:
            return 0

        lines_result = (await local_db.execute(
            select(
                EntrustProductShipmentLine.id,
                EntrustProductShipmentLine.order_part_id,
                EntrustProductShipmentLine.part_no,
                EntrustProductShipmentLine.part_name,
            ).where(EntrustProductShipmentLine.id.in_(line_ids))
        )).mappings().all()

        # line_id → { order_part_id, part_no, part_name }
        line_map = {r['id']: r for r in lines_result}

        # 2. 批量查 EntrustOrderPart → mold_code
        part_ids = list({r['order_part_id'] for r in lines_result if r['order_part_id']})
        part_mold_map: dict[int, str] = {}
        if part_ids:
            parts_result = (await local_db.execute(
                select(
                    EntrustOrderPart.id,
                    EntrustOrderPart.mold_code,
                ).where(EntrustOrderPart.id.in_(part_ids))
            )).mappings().all()
            part_mold_map = {r['id']: (r['mold_code'] or '') for r in parts_result}

        # 3. 批量查 entrust_upload_lines → accounting_process
        #    收集所有 (mold_no, part_no) 对
        lookup_pairs = set()
        for item in line_receipts:
            line_id = item.get('line_id')
            line_info = line_map.get(line_id)
            if not line_info:
                continue
            op_id = line_info['order_part_id']
            mold = part_mold_map.get(op_id, '')
            pno = line_info['part_no'] or ''
            if mold and pno:
                lookup_pairs.add((mold, pno))

        process_map: dict[tuple, str] = {}
        if lookup_pairs:
            # 构建 OR 条件
            conditions = []
            params = {}
            for i, (m, p) in enumerate(lookup_pairs):
                conditions.append(
                    f"(UPPER(TRIM(mold_no)) = UPPER(TRIM(:m{i})) AND UPPER(TRIM(part_no)) = UPPER(TRIM(:p{i})))"
                )
                params[f'm{i}'] = m
                params[f'p{i}'] = p
            where_clause = ' OR '.join(conditions)
            upload_sql = text(f"""
                SELECT DISTINCT ON (UPPER(TRIM(mold_no)), UPPER(TRIM(part_no)))
                    UPPER(TRIM(mold_no)) AS m, UPPER(TRIM(part_no)) AS p,
                    accounting_process
                FROM entrust_upload_lines
                WHERE accounting_process IS NOT NULL AND accounting_process != ''
                  AND ({where_clause})
                ORDER BY UPPER(TRIM(mold_no)), UPPER(TRIM(part_no)), id DESC
            """)
            upload_result = (await local_db.execute(upload_sql, params)).mappings().all()
            for r in upload_result:
                key = (r['m'].upper().strip(), r['p'].upper().strip())
                process_map[key] = r['accounting_process'] or ''

        # 4. 组装数据并批量 INSERT
        rows_to_insert = []
        for item in line_receipts:
            status = item.get('receipt_status', 'received')
            if status == 'problem':
                continue
            received_qty = int(item.get('received_qty') or 0)
            if received_qty <= 0:
                continue

            line_id = item.get('line_id')
            line_info = line_map.get(line_id)
            if not line_info:
                continue

            op_id = line_info['order_part_id']
            mold_no = part_mold_map.get(op_id, '')
            pno = line_info['part_no'] or ''
            pname = line_info['part_name'] or ''

            is_end_operation = item.get('is_end_operation')
            inventory_type = _map_inventory_type(
                outsource_type or 'part',
                is_end_operation if is_end_operation is not None else None,
            )
            warehouse = _WAREHOUSE_MAP[inventory_type]

            completed_op = ''
            if mold_no and pno:
                completed_op = process_map.get((mold_no.upper().strip(), pno.upper().strip()), '')

            rows_to_insert.append({
                'inventory_type': inventory_type,
                'warehouse_id': warehouse['id'],
                'warehouse_no': warehouse['no'],
                'warehouse_name': warehouse['name'],
                'mold_no': mold_no,
                'part_no': pno,
                'part_name': pname,
                'quantity': received_qty,
                'unit': '件',
                'completed_operation_text': completed_op,
                'delivery_no': delivery_no,
                'source_type': 'outsource',
                'source_no': source_no,
                'status': 'pending_quality',
                'created_at': now,
                'updated_at': now,
                'created_by': user_id,
                'updated_by': user_id,
            })

        if not rows_to_insert:
            return 0

        # 写入远程数据库
        async with factory() as remote_db:
            for row_data in rows_to_insert:
                row_data['inventory_no'] = await _gen_inventory_no(remote_db)
                await remote_db.execute(_INSERT_SQL, row_data)
            await remote_db.commit()

        logger.info(f'[入库同步] 工单 {source_no} 写入 {len(rows_to_insert)} 条入库记录')
        return len(rows_to_insert)

    except Exception as e:
        logger.error(f'[入库同步] 失败: {e}', exc_info=True)
        return 0
