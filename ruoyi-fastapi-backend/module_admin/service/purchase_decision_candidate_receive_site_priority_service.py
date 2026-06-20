from __future__ import annotations

import sys

from sqlalchemy.ext.asyncio import AsyncSession

from module_admin.dao.partner_dao import PartnerDao
from module_admin.dao.receive_site_dao import ReceiveSiteDao
from module_admin.dao.supplier_receive_site_priority_dao import SupplierReceiveSitePriorityDao


class PurchaseDecisionCandidateReceiveSitePriorityService:
    """按收货地和供应商地理位置调整采购候选排序。"""

    @staticmethod
    def _decision_service(decision_service=None):
        if decision_service is not None:
            return decision_service
        from module_admin.service.purchase_decision_candidate_service import PurchaseDecisionCandidateService

        return PurchaseDecisionCandidateService

    @staticmethod
    def _facade_module_attr(decision_service, name: str, fallback):
        if decision_service is None:
            return fallback
        module_name = getattr(decision_service, '__module__', None)
        if not module_name:
            return fallback
        module = sys.modules.get(module_name)
        return getattr(module, name, fallback) if module is not None else fallback

    @staticmethod
    def normalize_region_tuple(obj) -> tuple[str | None, str | None, str | None]:
        if obj is None:
            return None, None, None
        province = getattr(obj, 'province_code', None) if not isinstance(obj, dict) else obj.get('province_code')
        city = getattr(obj, 'city_code', None) if not isinstance(obj, dict) else obj.get('city_code')
        district = getattr(obj, 'district_code', None) if not isinstance(obj, dict) else obj.get('district_code')
        return province, city, district

    @classmethod
    def calculate_geo_rank_score(cls, receive_site, partner) -> tuple[int, str]:
        site_province, site_city, _site_district = cls.normalize_region_tuple(receive_site)
        partner_province, partner_city, _partner_district = cls.normalize_region_tuple(partner)
        if site_city and partner_city and site_city == partner_city:
            return 1, 'same_city'
        if site_province and partner_province and site_province == partner_province:
            return 2, 'same_province'
        return 3, 'cross_province'

    @classmethod
    async def apply_receive_site_priority(
        cls,
        db: AsyncSession,
        group,
        payloads: list[dict],
        *,
        decision_service=None,
    ) -> list[dict]:
        service = cls._decision_service(decision_service)
        supplier_receive_site_priority_dao = cls._facade_module_attr(
            service,
            'SupplierReceiveSitePriorityDao',
            SupplierReceiveSitePriorityDao,
        )
        receive_site_dao = cls._facade_module_attr(service, 'ReceiveSiteDao', ReceiveSiteDao)
        partner_dao = cls._facade_module_attr(service, 'PartnerDao', PartnerDao)

        receive_site_id = service._get_group_value(group, 'receive_site_id', None)
        if not payloads:
            return payloads
        if receive_site_id is None:
            for item in payloads:
                item['ranking_reason'] = item.get('ranking_reason') or 'existing_rank'
            return payloads

        supplier_ids = [int(item.get('partner_id')) for item in payloads if item.get('partner_id') is not None]
        site_priorities = await supplier_receive_site_priority_dao.list_by_receive_site_and_suppliers(
            db, int(receive_site_id), supplier_ids
        )
        priority_map = {
            int(item.supplier_id): item
            for item in site_priorities
            if getattr(item, 'supplier_id', None) is not None
        }
        receive_site = await receive_site_dao.get_by_id(db, int(receive_site_id))
        partner_rows = await partner_dao.list_partners_by_ids(db, supplier_ids)
        partner_map = {int(item.id): item for item in partner_rows if getattr(item, 'id', None) is not None}

        for item in payloads:
            partner_id = int(item.get('partner_id'))
            priority = priority_map.get(partner_id)
            if priority is not None:
                item['site_priority_level'] = int(getattr(priority, 'priority_level', 9) or 9)
                item['site_priority_type'] = getattr(priority, 'priority_type', None)
                item['ranking_reason'] = 'receive_site_priority'
                continue

            item['site_priority_level'] = None
            item['site_priority_type'] = None
            partner = partner_map.get(partner_id)
            if receive_site is not None and partner is not None:
                geo_rank, geo_reason = cls.calculate_geo_rank_score(receive_site, partner)
                item['geo_rank'] = geo_rank
                item['ranking_reason'] = geo_reason
            else:
                item['geo_rank'] = 99
                item['ranking_reason'] = 'existing_rank'

        payloads = sorted(
            payloads,
            key=lambda item: (
                int(item.get('site_priority_level') or 999999),
                int(item.get('geo_rank') or 999999),
                int(item.get('rank_no') or 999999),
                -float(item.get('total_score') or 0),
                str(item.get('partner_name') or ''),
            ),
        )
        for index, payload in enumerate(payloads, start=1):
            payload['rank_no'] = index
            payload.pop('geo_rank', None)
        return payloads
