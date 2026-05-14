from datetime import date, datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from exceptions.exception import ServiceWarning
from module_admin.dao.material_supplier_dao import MaterialSupplierDao
from module_admin.dao.partner_dao import PartnerDao
from module_admin.dao.purchase_request_dao import PurchaseRequestDao
from module_admin.dao.purchase_request_detail_dao import PurchaseRequestDetailDao
from module_admin.dao.purchase_request_supplier_candidate_dao import PurchaseRequestSupplierCandidateDao
from module_admin.dao.purchase_request_supplier_decision_dao import PurchaseRequestSupplierDecisionDao
from module_admin.entity.do.partner_do import Partner
from module_admin.entity.vo.purchase_request_supplier_candidate_vo import (
    PurchaseRequestSupplierBatchMatchResultModel,
    PurchaseRequestSupplierCandidateModel,
    PurchaseRequestSupplierDecisionConfirmModel,
    PurchaseRequestSupplierDecisionModel,
    PurchaseRequestSupplierDecisionResultModel,
    PurchaseRequestSupplierMatchResultModel,
)
from module_admin.service.message_center_service import MessageCenterService


class PurchaseRequestSupplierMatchService:
    RULE_VERSION = 'stage4_v2'
    CATEGORY_LABELS = {
        'project_custom': '项目非标',
        'mold': '模具',
        'hardware_standard': '五金',
        'steel_plate': '钢料',
        'trial_material': '试模料',
        'fixed_asset': '固定资产',
        'auxiliary': '辅料',
        'office_supply': '办公用品',
        'service': '服务',
        'misc': '杂项',
        'packaging_material': '包装物料',
        'outsource_supply': '委外供料',
    }

    @staticmethod
    def _clean_text(value: str | None) -> str:
        return str(value or '').strip()

    @classmethod
    def _split_rule_keywords(cls, value: str | None) -> list[str]:
        text = cls._clean_text(value)
        if not text:
            return []
        normalized = (
            text.replace('，', ',')
            .replace('、', ',')
            .replace('；', ',')
            .replace(';', ',')
            .replace('\n', ',')
            .replace('\r', ',')
            .replace('\t', ',')
        )
        result: list[str] = []
        for item in normalized.split(','):
            keyword = cls._clean_text(item)
            if keyword and keyword not in result:
                result.append(keyword)
        return result

    @classmethod
    def _is_fallback_keyword_rule(cls, rule) -> bool:
        keywords = cls._split_rule_keywords(getattr(rule, 'keyword_text', None))
        fallback_keywords = {'剩余其它', '剩余其他', '其它', '其他'}
        return any(
            keyword in fallback_keywords or any(marker in keyword for marker in fallback_keywords)
            for keyword in keywords
        )

    @classmethod
    def _build_detail_search_fields(cls, detail) -> list[str]:
        fields = [
            getattr(detail, 'material_no', None),
            getattr(detail, 'material_name', None),
            getattr(detail, 'specification', None),
            getattr(detail, 'part_name', None),
            getattr(detail, 'remark', None),
            getattr(detail, 'mold_no', None),
        ]
        return [field for field in (cls._clean_text(item) for item in fields) if field]

    @classmethod
    def _match_rule_keywords(cls, detail, rule) -> list[str]:
        keywords = cls._split_rule_keywords(getattr(rule, 'keyword_text', None))
        if not keywords:
            return []
        detail_fields = cls._build_detail_search_fields(detail)
        if not detail_fields:
            return []
        is_exact = int(getattr(rule, 'is_exact', 0) or 0) == 1
        detail_text = ' | '.join(detail_fields).lower()
        matched: list[str] = []
        for keyword in keywords:
            keyword_text = keyword.lower()
            if is_exact:
                if any(field.lower() == keyword_text for field in detail_fields):
                    matched.append(keyword)
            elif keyword_text in detail_text:
                matched.append(keyword)
        if not matched and cls._is_fallback_keyword_rule(rule):
            matched.append('fallback')
        return matched

    @classmethod
    def _label_material_category(cls, value: str | None) -> str | None:
        normalized = cls._clean_text(value).lower()
        return cls.CATEGORY_LABELS.get(normalized) or cls._clean_text(value) or None

    @classmethod
    def _build_match_rule_reason(cls, rule, *, matched_keywords: list[str], material_category: str | None) -> str:
        parts: list[str] = []
        if material_category and cls._clean_text(getattr(rule, 'material_category', None)).lower() == cls._clean_text(
            material_category
        ).lower():
            category_label = cls._label_material_category(material_category)
            if category_label:
                parts.append(f'分类={category_label}')
        if material_category is not None and getattr(rule, 'material_id', None) is not None:
            parts.append('物料=精确匹配')
        if matched_keywords:
            if matched_keywords == ['fallback']:
                parts.append('兜底规则=其它')
            else:
                keyword_list = [keyword for keyword in matched_keywords if keyword != 'fallback']
                if keyword_list:
                    parts.append(f"关键词={'、'.join(keyword_list[:3])}")
                elif 'fallback' in matched_keywords:
                    parts.append('兜底规则=其它')
        if int(getattr(rule, 'force_split', 0) or 0) == 1:
            parts.append('拆分=独立')
        return '，'.join(parts) or '规则命中'

    @classmethod
    def _normalize_match_rule_reason_text(cls, reason: str | None, material_category: str | None) -> str | None:
        text = cls._clean_text(reason)
        if not text:
            return None
        if '分类=' in text or '关键词=' in text or '兜底规则=' in text:
            return text

        parts: list[str] = []
        if '物料分类匹配' in text:
            category_label = cls._label_material_category(material_category)
            if category_label:
                parts.append(f'分类={category_label}')
        if '物料精确匹配' in text:
            parts.append('物料=精确匹配')

        matched_keywords: list[str] = []
        for segment in text.replace(';', '；').split('；'):
            marker = '关键词命中:'
            if marker not in segment:
                continue
            keyword = cls._clean_text(segment.split(marker, 1)[1])
            if keyword:
                matched_keywords.append(keyword)
        if matched_keywords:
            if matched_keywords == ['fallback']:
                parts.append('兜底规则=其它')
            else:
                keyword_list = [keyword for keyword in matched_keywords if keyword != 'fallback']
                if keyword_list:
                    parts.append(f"关键词={'、'.join(keyword_list[:3])}")
                elif 'fallback' in matched_keywords:
                    parts.append('兜底规则=其它')
        if '规则要求独立拆分' in text:
            parts.append('拆分=独立')
        return '，'.join(parts) or text

    @classmethod
    def _rule_is_active_on_date(cls, rule, today: date | None = None) -> bool:
        effective_day = today or date.today()
        start_date = getattr(rule, 'start_date', None)
        end_date = getattr(rule, 'end_date', None)
        if start_date and start_date > effective_day:
            return False
        if end_date and end_date < effective_day:
            return False
        return True

    @classmethod
    async def _get_active_supplier(cls, db: AsyncSession, supplier_id: int) -> Partner | None:
        supplier = await PartnerDao.get_partner_by_id(db, supplier_id)
        if not supplier:
            return None
        if int(getattr(supplier, 'is_deleted', 0) or 0) == 1:
            return None
        if getattr(supplier, 'status', None) != 'active':
            return None
        if int(getattr(supplier, 'partner_type', 0) or 0) != 2:
            return None
        return supplier

    @classmethod
    async def _list_active_suppliers(cls, db: AsyncSession) -> list[Partner]:
        rows = await db.execute(
            select(Partner)
            .where(
                Partner.partner_type == 2,
                Partner.status == 'active',
                Partner.is_deleted == 0,
            )
            .order_by(Partner.partner_code.asc(), Partner.id.asc())
        )
        return list(rows.scalars().all())

    @classmethod
    def _build_empty_candidate(
        cls,
        *,
        detail,
        request_id: int | None,
        material_id: int | None,
        material_category: str | None,
        supplier_id: int,
        supplier_name: str | None,
    ) -> dict:
        return {
            'request_id': request_id,
            'request_detail_id': int(detail.id),
            'material_id': material_id,
            'material_category': material_category,
            'partner_id': supplier_id,
            'partner_name': supplier_name,
            'match_score': 0.0,
            'price_score': 0.0,
            'delivery_score': 0.0,
            'quality_score': 0.0,
            'cooperation_score': 0.0,
            'manual_adjust_score': 0.0,
            'rank_score': 0.0,
            'total_score': 0.0,
            'match_reason_list': [],
            'source_type_list': [],
            'is_final': 0,
            'rule_version': cls.RULE_VERSION,
            'existing_detail_flag': False,
            'material_supplier_flag': False,
            'default_relation_flag': False,
            'rule_hit_flag': False,
            'best_priority': None,
        }

    @classmethod
    def _apply_rank_scores(cls, candidate_map: dict[int, dict]) -> None:
        for candidate in candidate_map.values():
            best_priority = int(candidate.get('best_priority') or 100)
            priority_bonus = max(0.0, 20.0 - min(best_priority, 100) / 5)

            price_score = 0.0
            delivery_score = 0.0
            quality_score = 0.0
            cooperation_score = 0.0
            manual_adjust_score = float(candidate.get('manual_adjust_score') or 0)

            if candidate.get('existing_detail_flag'):
                cooperation_score += 35
                delivery_score += 12
            if candidate.get('material_supplier_flag'):
                quality_score += 18
                cooperation_score += 15
                delivery_score += 10
            if candidate.get('default_relation_flag'):
                price_score += 16
                delivery_score += 10
            if candidate.get('rule_hit_flag'):
                price_score += 8
                quality_score += 8
                cooperation_score += 5

            price_score += round(priority_bonus * 0.45, 2)
            delivery_score += round(priority_bonus * 0.35, 2)
            cooperation_score += round(priority_bonus * 0.2, 2)

            candidate['price_score'] = round(price_score, 2)
            candidate['delivery_score'] = round(delivery_score, 2)
            candidate['quality_score'] = round(quality_score, 2)
            candidate['cooperation_score'] = round(cooperation_score, 2)
            candidate['manual_adjust_score'] = round(manual_adjust_score, 2)
            candidate['rank_score'] = round(
                price_score + delivery_score + quality_score + cooperation_score + manual_adjust_score,
                2,
            )
            candidate['total_score'] = round(
                float(candidate.get('match_score') or 0) + float(candidate.get('rank_score') or 0),
                2,
            )

    @classmethod
    def _sort_candidates_for_urgency(cls, candidates: list[dict], urgency_level: str | None):
        normalized = cls._clean_text(urgency_level).lower()
        if normalized not in {'urgent', '加急'}:
            return sorted(
                candidates,
                key=lambda item: (
                    -float(item.get('totalScore') or item.get('total_score') or 0),
                    -float(item.get('deliveryScore') or item.get('delivery_score') or 0),
                    str(item.get('partnerName') or item.get('partner_name') or ''),
                ),
            )
        return sorted(
            candidates,
            key=lambda item: (
                -float(item.get('deliveryScore') or item.get('delivery_score') or 0),
                -float(item.get('totalScore') or item.get('total_score') or 0),
                -float(item.get('priceScore') or item.get('price_score') or 0),
                str(item.get('partnerName') or item.get('partner_name') or ''),
            ),
        )

    @classmethod
    async def _build_candidate_map(cls, db: AsyncSession, detail) -> dict[int, dict]:
        candidate_map: dict[int, dict] = {}
        material_category = cls._clean_text(getattr(detail, 'material_category', None)).lower() or None
        material_id = int(detail.material_id) if getattr(detail, 'material_id', None) is not None else None
        request_id = int(detail.request_id) if getattr(detail, 'request_id', None) is not None else None

        def append_candidate(
            supplier_id: int,
            supplier_name: str | None,
            *,
            source_type: str,
            score: float,
            reason: str,
            best_priority: int | None = None,
            existing_detail_flag: bool = False,
            material_supplier_flag: bool = False,
            default_relation_flag: bool = False,
            rule_hit_flag: bool = False,
        ) -> None:
            current = candidate_map.get(supplier_id)
            if not current:
                current = cls._build_empty_candidate(
                    detail=detail,
                    request_id=request_id,
                    material_id=material_id,
                    material_category=material_category,
                    supplier_id=supplier_id,
                    supplier_name=supplier_name,
                )
                candidate_map[supplier_id] = current
            current['partner_name'] = current.get('partner_name') or supplier_name
            current['match_score'] = round(float(current.get('match_score') or 0) + score, 2)
            current['existing_detail_flag'] = bool(current.get('existing_detail_flag') or existing_detail_flag)
            current['material_supplier_flag'] = bool(current.get('material_supplier_flag') or material_supplier_flag)
            current['default_relation_flag'] = bool(current.get('default_relation_flag') or default_relation_flag)
            current['rule_hit_flag'] = bool(current.get('rule_hit_flag') or rule_hit_flag)
            if best_priority is not None:
                current_priority = current.get('best_priority')
                current['best_priority'] = (
                    best_priority
                    if current_priority is None
                    else min(int(current_priority), int(best_priority))
                )
            if source_type == 'match_rule':
                reason = cls._normalize_match_rule_reason_text(reason, material_category)
            if reason and reason not in current['match_reason_list']:
                current['match_reason_list'].append(reason)
            if source_type and source_type not in current['source_type_list']:
                current['source_type_list'].append(source_type)

        if getattr(detail, 'supplier_id', None) is not None:
            supplier_id = int(detail.supplier_id)
            supplier = await cls._get_active_supplier(db, supplier_id)
            if supplier:
                append_candidate(
                    supplier_id,
                    getattr(supplier, 'partner_name', None),
                    source_type='existing_detail',
                    score=120,
                    reason='采购明细当前已带出供应商',
                    existing_detail_flag=True,
                    best_priority=1,
                )

        if material_id is not None:
            relations = await MaterialSupplierDao.get_active_by_material_id(db, material_id)
            for relation in relations:
                supplier_id = int(relation.supplier_id)
                supplier = await cls._get_active_supplier(db, supplier_id)
                if not supplier:
                    continue
                score = 80.0
                reason_list = ['物料已维护供应商关系']
                is_default = int(getattr(relation, 'is_default', 0) or 0) == 1
                if is_default:
                    score += 20
                    reason_list.append('默认供应商')
                priority = int(getattr(relation, 'priority', 100) or 100)
                score += max(0, 20 - min(priority, 100) / 5)
                append_candidate(
                    supplier_id,
                    getattr(supplier, 'partner_name', None),
                    source_type='material_supplier',
                    score=score,
                    reason='；'.join(reason_list),
                    best_priority=priority,
                    material_supplier_flag=True,
                    default_relation_flag=is_default,
                )

        rules = await PurchaseRequestSupplierCandidateDao.list_rules(db, material_category, material_id)
        for rule in rules:
            if not cls._rule_is_active_on_date(rule):
                continue
            supplier_id = int(rule.supplier_id)
            supplier = await cls._get_active_supplier(db, supplier_id)
            if not supplier:
                continue
            matched_keywords = cls._match_rule_keywords(detail, rule)
            rule_keywords = cls._split_rule_keywords(getattr(rule, 'keyword_text', None))
            if rule_keywords and not matched_keywords:
                continue
            score = 60.0
            reason_list = ['命中供应商匹配规则']
            if material_category and cls._clean_text(getattr(rule, 'material_category', None)).lower() == material_category:
                score += 10
                reason_list.append('物料分类匹配')
            if material_id is not None and getattr(rule, 'material_id', None) is not None and int(rule.material_id) == material_id:
                score += 20
                reason_list.append('物料精确匹配')
            if matched_keywords:
                score += min(20, 8 + len(matched_keywords) * 4)
                keyword_preview = '、'.join(matched_keywords[:3])
                if len(matched_keywords) > 3:
                    keyword_preview = f'{keyword_preview}等{len(matched_keywords)}项'
                reason_list.append(f'关键词命中:{keyword_preview}')
            if int(getattr(rule, 'force_split', 0) or 0) == 1:
                score += 3
                reason_list.append('规则要求独立拆分')
            priority = int(getattr(rule, 'priority', 100) or 100)
            score += max(0, 10 - min(priority, 100) / 10)
            append_candidate(
                supplier_id,
                getattr(supplier, 'partner_name', None),
                source_type='match_rule',
                score=score,
                reason='；'.join(reason_list),
                best_priority=priority,
                rule_hit_flag=True,
            )

        cls._apply_rank_scores(candidate_map)
        if candidate_map:
            return candidate_map

        active_suppliers = await cls._list_active_suppliers(db)
        for index, supplier in enumerate(active_suppliers, start=1):
            supplier_id = int(supplier.id)
            append_candidate(
                supplier_id,
                getattr(supplier, 'partner_name', None),
                source_type='supplier_master',
                score=max(1.0, 15.0 - (index - 1) * 0.1),
                reason='供应商主数据兜底候选',
                best_priority=900 + index,
            )
        cls._apply_rank_scores(candidate_map)
        return candidate_map

    @classmethod
    def _resolve_supplier_source(
        cls,
        candidate,
        *,
        manual_outside_list: bool = False,
    ) -> str:
        source_type = cls._clean_text(getattr(candidate, 'source_type', None))
        rank_no = int(getattr(candidate, 'rank_no', 0) or 0)
        if manual_outside_list:
            return 'manual_assign'
        if rank_no > 1:
            return 'manual_assign'
        source_set = {item.strip() for item in source_type.split(',') if item.strip()}
        if 'existing_detail' in source_set:
            return 'manual_assign'
        if 'material_supplier' in source_set and 'match_rule' not in source_set:
            return 'default_material'
        if 'match_rule' in source_set and 'material_supplier' not in source_set:
            return 'rule_match'
        return 'ranking_first'

    @classmethod
    async def match_request_detail_services(
        cls,
        db: AsyncSession,
        request_detail_id: int,
        operator_id: int | None = None,
    ) -> PurchaseRequestSupplierMatchResultModel:
        detail = await PurchaseRequestDetailDao.get_purchase_request_detail_by_id(db, request_detail_id)
        if not detail:
            raise ServiceWarning(message=f'采购申请明细不存在或已被删除：{request_detail_id}')

        candidate_map = await cls._build_candidate_map(db, detail)
        await PurchaseRequestSupplierCandidateDao.delete_candidates_by_detail_id(db, request_detail_id)

        sorted_candidates = sorted(
            candidate_map.values(),
            key=lambda item: (
                -float(item.get('total_score') or 0),
                -float(item.get('match_score') or 0),
                str(item.get('partner_name') or ''),
                int(item.get('partner_id') or 0),
            ),
        )
        confirmed_supplier_id = int(detail.supplier_id) if getattr(detail, 'supplier_id', None) is not None else None
        confirmed_flag = int(getattr(detail, 'supplier_confirmed_flag', 0) or 0)
        for index, candidate in enumerate(sorted_candidates, start=1):
            is_final = 1 if confirmed_flag == 1 and confirmed_supplier_id == int(candidate.get('partner_id') or 0) else 0
            await PurchaseRequestSupplierCandidateDao.add_candidate(
                db,
                {
                    'request_id': candidate.get('request_id'),
                    'request_detail_id': candidate.get('request_detail_id'),
                    'material_id': candidate.get('material_id'),
                    'material_category': candidate.get('material_category'),
                    'partner_id': candidate.get('partner_id'),
                    'partner_name': candidate.get('partner_name'),
                    'match_score': candidate.get('match_score'),
                    'price_score': candidate.get('price_score'),
                    'delivery_score': candidate.get('delivery_score'),
                    'quality_score': candidate.get('quality_score'),
                    'cooperation_score': candidate.get('cooperation_score'),
                    'manual_adjust_score': candidate.get('manual_adjust_score'),
                    'rank_score': candidate.get('rank_score'),
                    'total_score': candidate.get('total_score'),
                    'match_reason': '；'.join(candidate.get('match_reason_list') or []),
                    'source_type': ','.join(candidate.get('source_type_list') or []),
                    'rank_no': index,
                    'is_final': is_final,
                    'rule_version': cls.RULE_VERSION,
                    'created_by': operator_id,
                    'created_at': datetime.now(),
                    'updated_by': operator_id,
                    'updated_at': datetime.now(),
                },
            )

        result = PurchaseRequestSupplierMatchResultModel(
            request_id=int(detail.request_id) if getattr(detail, 'request_id', None) is not None else None,
            request_detail_id=request_detail_id,
            matched_count=len(sorted_candidates),
            message='Matched supplier candidates successfully' if sorted_candidates else 'No supplier candidates matched',
        )
        await db.commit()
        return result

    @classmethod
    async def match_request_services(
        cls,
        db: AsyncSession,
        request_id: int,
        operator_id: int | None = None,
    ) -> PurchaseRequestSupplierBatchMatchResultModel:
        detail_list = await PurchaseRequestDetailDao.get_purchase_request_detail_list_by_request_id(db, request_id)
        detail_id_list = [int(detail.id) for detail in detail_list if getattr(detail, 'id', None) is not None]
        results: list[PurchaseRequestSupplierMatchResultModel] = []
        matched_detail_count = 0
        total_candidate_count = 0
        for detail_id in detail_id_list:
            result = await cls.match_request_detail_services(db, detail_id, operator_id=operator_id)
            results.append(result)
            if result.matched_count > 0:
                matched_detail_count += 1
            total_candidate_count += int(result.matched_count or 0)
        return PurchaseRequestSupplierBatchMatchResultModel(
            request_id=request_id,
            detail_count=len(detail_id_list),
            matched_detail_count=matched_detail_count,
            total_candidate_count=total_candidate_count,
            results=results,
        )

    @classmethod
    async def list_candidates_by_detail_services(
        cls,
        db: AsyncSession,
        request_detail_id: int,
    ) -> list[PurchaseRequestSupplierCandidateModel]:
        detail = await PurchaseRequestDetailDao.get_purchase_request_detail_by_id(db, request_detail_id)
        if not detail:
            raise ServiceWarning(message=f'采购申请明细不存在或已被删除：{request_detail_id}')

        rows = await PurchaseRequestSupplierCandidateDao.list_candidates_by_detail_id(db, request_detail_id)
        if not rows:
            await cls.match_request_detail_services(db, request_detail_id)
            rows = await PurchaseRequestSupplierCandidateDao.list_candidates_by_detail_id(db, request_detail_id)
        return [PurchaseRequestSupplierCandidateModel.model_validate(row) for row in rows]

    @classmethod
    async def list_decisions_by_detail_services(
        cls,
        db: AsyncSession,
        request_detail_id: int,
    ) -> list[PurchaseRequestSupplierDecisionModel]:
        rows = await PurchaseRequestSupplierDecisionDao.list_by_detail_id(db, request_detail_id)
        return [PurchaseRequestSupplierDecisionModel.model_validate(row) for row in rows]

    @classmethod
    async def confirm_request_detail_supplier_services(
        cls,
        db: AsyncSession,
        request_detail_id: int,
        payload: PurchaseRequestSupplierDecisionConfirmModel,
        *,
        operator_id: int,
        operator_name: str | None = None,
    ) -> PurchaseRequestSupplierDecisionResultModel:
        detail = await PurchaseRequestDetailDao.get_purchase_request_detail_by_id(db, request_detail_id)
        if not detail:
            raise ServiceWarning(message=f'采购申请明细不存在或已被删除：{request_detail_id}')

        purchase_request = (
            await PurchaseRequestDao.get_purchase_request_by_id(db, int(detail.request_id))
            if getattr(detail, 'request_id', None) is not None
            else None
        )
        if purchase_request and int(getattr(purchase_request, 'status', 0) or 0) in (3, 4):
            raise ValueError('Closed or cancelled purchase request does not support supplier confirmation')

        selected_candidate = await PurchaseRequestSupplierCandidateDao.get_candidate_by_detail_partner(
            db, request_detail_id, int(payload.partner_id)
        )
        manual_outside_list = False
        if not selected_candidate:
            supplier = await cls._get_active_supplier(db, int(payload.partner_id))
            if not supplier:
                raise ValueError('Supplier does not exist or is inactive')
            candidate_rows = await PurchaseRequestSupplierCandidateDao.list_candidates_by_detail_id(db, request_detail_id)
            next_rank_no = len(candidate_rows) + 1
            selected_candidate = await PurchaseRequestSupplierCandidateDao.add_candidate(
                db,
                {
                    'request_id': int(detail.request_id) if getattr(detail, 'request_id', None) is not None else None,
                    'request_detail_id': request_detail_id,
                    'material_id': int(detail.material_id) if getattr(detail, 'material_id', None) is not None else None,
                    'material_category': getattr(detail, 'material_category', None),
                    'partner_id': int(supplier.id),
                    'partner_name': getattr(supplier, 'partner_name', None),
                    'match_score': 0,
                    'price_score': 0,
                    'delivery_score': 0,
                    'quality_score': 0,
                    'cooperation_score': 0,
                    'manual_adjust_score': 0,
                    'rank_score': 0,
                    'total_score': 0,
                    'match_reason': '采购人工指定供应商',
                    'source_type': 'manual_assign',
                    'rank_no': next_rank_no,
                    'is_final': 0,
                    'rule_version': cls.RULE_VERSION,
                    'created_by': operator_id,
                    'created_at': datetime.now(),
                    'updated_by': operator_id,
                    'updated_at': datetime.now(),
                },
            )
            manual_outside_list = True

        await PurchaseRequestSupplierCandidateDao.clear_final_flags_by_detail_id(db, request_detail_id)
        await PurchaseRequestSupplierCandidateDao.update_candidate(
            db,
            int(selected_candidate.id),
            {
                'is_final': 1,
                'updated_by': operator_id,
                'updated_at': datetime.now(),
            },
        )

        supplier_source = cls._resolve_supplier_source(selected_candidate, manual_outside_list=manual_outside_list)
        decision_type = 'manual_override' if manual_outside_list or int(getattr(selected_candidate, 'rank_no', 0) or 0) > 1 else 'confirm_top'
        await PurchaseRequestDetailDao.edit_purchase_request_detail_dao(
            db,
            {
                'id': request_detail_id,
                'supplier_id': int(selected_candidate.partner_id),
                'supplier_name': getattr(selected_candidate, 'partner_name', None),
                'supplier_source': supplier_source,
                'supplier_confirmed_flag': 1,
                'selection_rule_version': getattr(selected_candidate, 'rule_version', None) or cls.RULE_VERSION,
                'updated_by': operator_id,
                'updated_at': datetime.now(),
            },
        )

        decision_remark = cls._clean_text(payload.decision_remark) or None
        await PurchaseRequestSupplierDecisionDao.add_decision(
            db,
            {
                'request_id': int(detail.request_id) if getattr(detail, 'request_id', None) is not None else None,
                'request_detail_id': request_detail_id,
                'candidate_id': int(selected_candidate.id) if getattr(selected_candidate, 'id', None) is not None else None,
                'partner_id': int(selected_candidate.partner_id),
                'partner_name': getattr(selected_candidate, 'partner_name', None),
                'decision_type': decision_type,
                'supplier_source': supplier_source,
                'source_type': getattr(selected_candidate, 'source_type', None),
                'rank_no': int(getattr(selected_candidate, 'rank_no', 0) or 0) or None,
                'match_score': float(getattr(selected_candidate, 'match_score', 0) or 0),
                'rank_score': float(getattr(selected_candidate, 'rank_score', 0) or 0),
                'total_score': float(getattr(selected_candidate, 'total_score', 0) or 0),
                'decision_remark': decision_remark,
                'confirmed_by': operator_id,
                'confirmed_at': datetime.now(),
                'created_at': datetime.now(),
            },
        )

        if purchase_request:
            trace_operator_name = operator_name or str(operator_id)
            material_name = cls._clean_text(getattr(detail, 'material_name', None)) or f'明细#{request_detail_id}'
            supplier_name = cls._clean_text(getattr(selected_candidate, 'partner_name', None)) or str(payload.partner_id)
            remark_text = f'，说明：{decision_remark}' if decision_remark else ''
            await MessageCenterService.create_business_trace(
                db,
                title=f'采购申请供应商确认-{getattr(purchase_request, "request_no", "")}',
                content=f'{trace_operator_name} 已为采购申请明细 {material_name} 确认最终供应商为 {supplier_name}{remark_text}。',
                module_name='采购申请',
                business_type='purchase_request',
                business_id=int(purchase_request.id),
                business_no=getattr(purchase_request, 'request_no', None),
                operator_name=trace_operator_name,
                operation_type='supplier_confirm',
                operation_type_label='确认最终供应商',
                operation_status='confirmed',
                operation_status_label='已确认供应商',
                message_type='business',
            )

        result = PurchaseRequestSupplierDecisionResultModel(
            request_id=int(detail.request_id) if getattr(detail, 'request_id', None) is not None else None,
            request_detail_id=request_detail_id,
            partner_id=int(selected_candidate.partner_id),
            partner_name=getattr(selected_candidate, 'partner_name', None),
            supplier_source=supplier_source,
            supplier_confirmed_flag=1,
            decision_type=decision_type,
        )
        await db.commit()
        return result
