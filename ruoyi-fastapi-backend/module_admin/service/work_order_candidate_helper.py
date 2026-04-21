def resolve_effective_bom_summary(
    part_id: int | None,
    mold_id: int | None,
    part_bom_summary_map: dict[int, dict],
    mold_bom_summary_map: dict[int, dict],
) -> dict | None:
    if part_id is not None:
        part_summary = part_bom_summary_map.get(int(part_id))
        if part_summary:
            return {**part_summary, 'bom_scope': 'part', 'bom_scope_label': '零件BOM'}
    if mold_id is not None:
        mold_summary = mold_bom_summary_map.get(int(mold_id))
        if mold_summary:
            return {**mold_summary, 'bom_scope': 'mold', 'bom_scope_label': '模具公共BOM'}
    return None


def resolve_candidate_block(
    *,
    bom_count: int,
    shortage_item_count: int,
    simulated_plan_quantity: int | float | None = None,
    process_id: int | str | None,
    operation_count: int,
    has_missing_nc_program: bool = False,
    remaining_quantity: int | float | None = None,
    part_id: int | None,
    open_part_ids: set[int | None] | None = None,
    ignore_open_work_order: bool = False,
) -> tuple[bool, str | None, str | None]:
    if bom_count <= 0:
        return False, 'missing_bom', '未配置BOM'
    if process_id in (None, ''):
        return False, 'missing_process', '未配置工艺'
    if operation_count <= 0:
        return False, 'missing_operation', '工艺未配置工序'
    if has_missing_nc_program:
        return False, 'missing_program', '缺NC程序'
    if shortage_item_count > 0 and float(simulated_plan_quantity or 0) <= 0:
        return False, 'material_shortage', 'BOM存在缺料'
    if remaining_quantity is not None and float(remaining_quantity) <= 0:
        return False, 'part_completed', '零件已完成'
    if not ignore_open_work_order and open_part_ids and part_id in open_part_ids:
        return False, 'open_work_order', '已有未关闭工单'
    return True, None, None
