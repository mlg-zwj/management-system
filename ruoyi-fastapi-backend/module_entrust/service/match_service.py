"""
委外加工 — 加工方匹配 Service

两种匹配模式：
- 工序委外（operation）：同一工序的单子，优先匹配只做该工序的加工商，多工序加工商排后面
- 零件委外（part）：只匹配能做全部工序的加工商，部分匹配的不展示

匹配逻辑（基于 process_code_id 数字ID）：
1. 从 upload_lines 表收集项目所有零件行的 accounting_process
2. 解析英文代码串，映射为 entrust_process_codes.id 集合
3. 查询所有启用状态的加工方及其能力（supplier_capabilities.process_code_id）
4. 对每个加工方计算覆盖率：能力ID集合 ∩ 所需ID集合
5. 根据 outsource_type 选择匹配策略和分组方式
"""
from collections import defaultdict

from sqlalchemy import select, or_
from sqlalchemy.ext.asyncio import AsyncSession

from module_entrust.entity.do.entrust_do import (
    EntrustProject,
    EntrustUploadLine, EntrustUploadBatch,
    EntrustProcessCode,
    EntrustProcessMethod,
    EntrustPart,
    EntrustSupplier, EntrustSupplierCapability,
    EntrustCategoryProcessMapping,
    EntrustOutsourceRequest, EntrustInvitation, EntrustOutsourceOrder,
)
from module_entrust.service.process_service import ProcessService

# 本地优先排序参考地区
LOCAL_PROVINCE = '山东'
LOCAL_CITY = '青岛'


def _location_rank(province: str, city: str) -> int:
    """地区排序优先级：同城(0) > 同省(1) > 其他(2)"""
    # 兼容"山东省"/"山东"两种写法
    p = (province or '').replace('省', '').replace('市', '').strip()
    c = (city or '').replace('市', '').replace('区', '').strip()
    if c == LOCAL_CITY and p == LOCAL_PROVINCE:
        return 0
    if p == LOCAL_PROVINCE:
        return 1
    return 2


class MatchService:
    """加工方匹配服务"""

    @staticmethod
    async def _get_project_outsource_type(db: AsyncSession, project_id: int) -> str:
        """获取项目的委外类型：'operation' 或 'part'"""
        proj = (await db.execute(
            select(EntrustProject).where(EntrustProject.id == project_id)
        )).scalar_one_or_none()
        if proj and proj.outsource_type:
            return proj.outsource_type
        return 'part'

    @staticmethod
    async def get_project_required_code_ids(db: AsyncSession, project_id: int) -> tuple[list[int], list[dict]]:
        """收集项目所有零件行需要的工序字典ID（去重）。
        来源：上传批次 accounting_process + 项目零件 accounting_process / process_method_ids。
        返回 (code_ids, code_details)，details 用于前端展示。"""
        code_id_set: set[int] = set()

        batch_stmt = select(EntrustUploadBatch).where(
            EntrustUploadBatch.project_id == project_id
        )
        batch = (await db.execute(batch_stmt)).scalar_one_or_none()
        if batch:
            line_stmt = select(EntrustUploadLine.accounting_process).where(
                EntrustUploadLine.batch_id == batch.id,
                EntrustUploadLine.accounting_process.isnot(None),
            )
            rows = (await db.execute(line_stmt)).scalars().all()
            for route_str in rows:
                if route_str and str(route_str).strip():
                    ids = await ProcessService.map_route_to_code_ids(db, route_str)
                    code_id_set.update(ids)

        part_stmt = select(
            EntrustPart.accounting_process,
            EntrustPart.process_method_ids,
        ).where(EntrustPart.project_id == project_id)
        part_rows = (await db.execute(part_stmt)).all()
        if part_rows:
            pm_rows = (await db.execute(select(EntrustProcessMethod))).scalars().all()
            pm_map = {r.id: r.name for r in pm_rows}
            code_rows = (await db.execute(
                select(EntrustProcessCode).where(EntrustProcessCode.is_active == 1)
            )).scalars().all()
            name_to_code_id = {r.name: r.id for r in code_rows}

            for accounting_process, process_method_ids in part_rows:
                if accounting_process and str(accounting_process).strip():
                    ids = await ProcessService.map_route_to_code_ids(db, accounting_process)
                    code_id_set.update(ids)
                for pid in (process_method_ids or []):
                    pm_name = pm_map.get(pid)
                    if pm_name and pm_name in name_to_code_id:
                        code_id_set.add(name_to_code_id[pm_name])

        if not code_id_set:
            return [], []

        code_stmt = select(EntrustProcessCode).where(
            EntrustProcessCode.id.in_(sorted(code_id_set)),
            EntrustProcessCode.is_active == 1,
        ).order_by(EntrustProcessCode.sort_no)
        code_rows = (await db.execute(code_stmt)).scalars().all()

        code_ids = []
        code_details = []
        for r in code_rows:
            code_ids.append(r.id)
            code_details.append({'id': r.id, 'code': r.code, 'name': r.name})

        return sorted(code_ids), code_details

    @staticmethod
    def _parse_category_parts(category_str: str | None) -> list[str]:
        from module_entrust.utils.category_mapping_util import split_supplier_category
        return split_supplier_category(category_str)

    @staticmethod
    async def _load_category_process_map(db: AsyncSession) -> dict[str, set[int]]:
        rows = (await db.execute(
            select(EntrustCategoryProcessMapping).where(
                EntrustCategoryProcessMapping.is_active == 1,
            )
        )).scalars().all()
        mapping: dict[str, set[int]] = {}
        for row in rows:
            ids = {int(i) for i in (row.process_code_ids or []) if i is not None}
            if ids:
                mapping[row.category_name] = ids
        return mapping

    @staticmethod
    def _resolve_supplier_category_ids(category_str: str | None, category_map: dict[str, set[int]]) -> set[int]:
        from module_entrust.utils.category_mapping_util import resolve_category_part
        result: set[int] = set()
        for part in MatchService._parse_category_parts(category_str):
            result.update(resolve_category_part(part, category_map))
        return result

    @staticmethod
    async def get_all_active_suppliers_with_capabilities(db: AsyncSession) -> list[dict]:
        """获取所有启用加工方及其能力（process_code_id 集合），排除模架类"""
        sup_stmt = select(EntrustSupplier).where(
            EntrustSupplier.status == 'active',
            EntrustSupplier.category != '模架',
            or_(
                EntrustSupplier.supplier_type == 'processor',
                EntrustSupplier.supplier_type.is_(None),
                EntrustSupplier.supplier_type == '',
            ),
        )
        suppliers = (await db.execute(sup_stmt)).scalars().all()

        cap_stmt = select(EntrustSupplierCapability)
        all_caps = (await db.execute(cap_stmt)).scalars().all()

        code_rows = (await db.execute(
            select(EntrustProcessCode).where(EntrustProcessCode.is_active == 1)
        )).scalars().all()
        name_to_code_id = {r.name: r.id for r in code_rows}
        category_map = await MatchService._load_category_process_map(db)

        cap_map: dict[int, set[int]] = defaultdict(set)
        for cap in all_caps:
            if cap.process_code_id:
                cap_map[cap.supplier_id].add(cap.process_code_id)
            elif cap.process_name:
                code_id = name_to_code_id.get(str(cap.process_name).strip())
                if code_id:
                    cap_map[cap.supplier_id].add(code_id)

        result = []
        for s in suppliers:
            capability_ids = set(cap_map.get(s.id, set()))
            capability_ids.update(MatchService._resolve_supplier_category_ids(s.category, category_map))

            result.append({
                'id': s.id,
                'name': s.name,
                'category': s.category,
                'province': s.province or '',
                'city': s.city or '',
                'contact_name': s.contact_name or '',
                'contact_phone': s.contact_phone or '',
                'rating': float(s.rating) if s.rating else None,
                'base_price': float(s.base_price) if s.base_price else None,
                'capability_code_ids': capability_ids,
            })
        return result

    @staticmethod
    def _match_operation(required_id_set: set, required_ids: list,
                         id_to_detail: dict, suppliers: list,
                         supplier_inquiry_status: dict) -> dict:
        """
        工序委外匹配策略：
        - 所有匹配到的加工商都展示（覆盖率 > 0）
        - 排序：单工序加工商（能力数==1且匹配）排前面，多工序排后面
        - 组内再按：有报价 > 地区 > 价格
        """
        total = len(required_id_set)
        matched_suppliers = []

        for s in suppliers:
            sup_cap_ids = s['capability_code_ids']
            covered_ids = required_id_set & sup_cap_ids
            cover_count = len(covered_ids)
            if cover_count == 0:
                continue

            coverage_ratio = cover_count / total if total > 0 else 0
            matched = [id_to_detail[i] for i in required_ids if i in sup_cap_ids]
            missing = [id_to_detail[i] for i in required_ids if i not in sup_cap_ids]
            has_price = s['base_price'] is not None
            # 加工商总能力工序数
            cap_count = len(sup_cap_ids)
            is_full_coverage = coverage_ratio >= 1.0

            matched_suppliers.append({
                'supplier_id': s['id'],
                'supplier_name': s['name'],
                'category': s['category'],
                'province': s['province'],
                'city': s['city'],
                'contact_name': s['contact_name'],
                'contact_phone': s['contact_phone'],
                'rating': s['rating'],
                'base_price': s['base_price'],
                'has_price': has_price,
                'coverage_ratio': round(coverage_ratio, 2),
                'covered_count': cover_count,
                'total_required': total,
                'matched_processes': matched,
                'missing_processes': missing,
                'inquiry_status': supplier_inquiry_status.get(s['id']),
                'is_single_process': cap_count <= 1,
                'is_full_coverage': is_full_coverage,
                'capability_count': cap_count,
            })

        # 排序：按能力工序数升序（单工序1道排最前，多的排后面）
        # 组内再按：有报价 → 地区 → 价格
        matched_suppliers.sort(key=lambda x: (
            x['capability_count'],
            0 if x['has_price'] else 1,
            _location_rank(x['province'], x['city']),
            x['base_price'] if x['base_price'] is not None else 999999,
        ))

        # 分组：全部放入 A 组（工序委外不做 A/B/C 区分，都展示）
        return {'A': matched_suppliers, 'B': [], 'C': []}

    @staticmethod
    def _match_part(required_id_set: set, required_ids: list,
                    id_to_detail: dict, suppliers: list,
                    supplier_inquiry_status: dict) -> dict:
        """
        零件委外匹配策略：
        - 只展示 100% 全覆盖的加工商
        - 部分匹配的不展示
        - 排序：有报价 → 地区 → 价格
        """
        total = len(required_id_set)
        group_a = []

        for s in suppliers:
            sup_cap_ids = s['capability_code_ids']
            covered_ids = required_id_set & sup_cap_ids
            cover_count = len(covered_ids)
            coverage_ratio = cover_count / total if total > 0 else 0

            # 零件委外：只保留全覆盖的加工商
            if coverage_ratio < 1.0:
                continue

            matched = [id_to_detail[i] for i in required_ids if i in sup_cap_ids]
            missing = [id_to_detail[i] for i in required_ids if i not in sup_cap_ids]
            has_price = s['base_price'] is not None

            group_a.append({
                'supplier_id': s['id'],
                'supplier_name': s['name'],
                'category': s['category'],
                'province': s['province'],
                'city': s['city'],
                'contact_name': s['contact_name'],
                'contact_phone': s['contact_phone'],
                'rating': s['rating'],
                'base_price': s['base_price'],
                'has_price': has_price,
                'coverage_ratio': round(coverage_ratio, 2),
                'covered_count': cover_count,
                'total_required': total,
                'matched_processes': matched,
                'missing_processes': missing,
                'inquiry_status': supplier_inquiry_status.get(s['id']),
            })

        # 排序：有报价 → 本地优先 → 价格
        group_a.sort(key=lambda x: (
            0 if x['has_price'] else 1,
            _location_rank(x['province'], x['city']),
            x['base_price'] if x['base_price'] is not None else 999999,
        ))

        # 零件委外只有 A 组（全覆盖），B/C 为空
        return {'A': group_a, 'B': [], 'C': []}

    @staticmethod
    async def match_suppliers(db: AsyncSession, project_id: int) -> dict:
        """
        核心匹配：根据项目 outsource_type 选择匹配策略
        - operation（工序委外）：优先单工序加工商，所有匹配到的都展示
        - part（零件委外）：只匹配全覆盖的加工商
        """
        # 0. 判断委外类型
        outsource_type = await MatchService._get_project_outsource_type(db, project_id)

        # 1. 获取项目所需工序字典ID
        required_ids, code_details = await MatchService.get_project_required_code_ids(db, project_id)
        if not required_ids:
            return {
                'outsource_type': outsource_type,
                'required_processes': [],
                'groups': {'A': [], 'B': [], 'C': []},
            }

        required_id_set = set(required_ids)
        id_to_detail = {d['id']: d for d in code_details}

        # 2. 获取所有加工方及其能力
        suppliers = await MatchService.get_all_active_suppliers_with_capabilities(db)

        # 3. 查询该项目已有询价邀请，按 supplier_id 汇总最新状态
        inv_stmt = (
            select(EntrustInvitation)
            .join(EntrustOutsourceRequest, EntrustInvitation.request_id == EntrustOutsourceRequest.id)
            .where(EntrustOutsourceRequest.project_id == project_id)
            .order_by(EntrustInvitation.sent_at.desc())
        )
        all_invitations = (await db.execute(inv_stmt)).scalars().all()
        supplier_inquiry_status = {}
        for inv in all_invitations:
            sid = inv.supplier_id
            if sid not in supplier_inquiry_status:
                supplier_inquiry_status[sid] = inv.status
            else:
                existing = supplier_inquiry_status[sid]
                if existing in ('sent', 'draft_quoted'):
                    pass
                else:
                    supplier_inquiry_status[sid] = inv.status

        # 4. 根据委外类型选择匹配策略
        if outsource_type == 'operation':
            groups = MatchService._match_operation(
                required_id_set, required_ids, id_to_detail,
                suppliers, supplier_inquiry_status,
            )
        else:
            groups = MatchService._match_part(
                required_id_set, required_ids, id_to_detail,
                suppliers, supplier_inquiry_status,
            )

        from module_entrust.service.order_fulfillment_constants import EFFECTIVE_ORDER_STATUSES

        effective_supplier_ids = {
            int(sid) for sid in (await db.execute(
                select(EntrustOutsourceOrder.supplier_id).where(
                    EntrustOutsourceOrder.project_id == project_id,
                    EntrustOutsourceOrder.status.in_(EFFECTIVE_ORDER_STATUSES),
                )
            )).scalars().all() if sid is not None
        }
        for group_key in ('A', 'B', 'C'):
            for row in groups.get(group_key, []):
                row['has_effective_order'] = row['supplier_id'] in effective_supplier_ids

        has_active_order = (await db.execute(
            select(EntrustOutsourceOrder.id).where(
                EntrustOutsourceOrder.project_id == project_id,
                EntrustOutsourceOrder.status.in_(EFFECTIVE_ORDER_STATUSES),
            ).limit(1)
        )).scalar() is not None

        return {
            'outsource_type': outsource_type,
            'required_processes': code_details,
            'groups': groups,
            'has_active_order': has_active_order,
            'total_active_suppliers': len(suppliers),
            'matched_count': sum(len(groups.get(g, [])) for g in ('A', 'B', 'C')),
        }
