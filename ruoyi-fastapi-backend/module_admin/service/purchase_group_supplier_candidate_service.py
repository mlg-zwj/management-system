from module_admin.dao.material_supplier_dao import MaterialSupplierDao
from module_admin.dao.partner_dao import PartnerDao
from module_admin.dao.supplier_split_category_config_dao import SupplierSplitCategoryConfigDao


class PurchaseGroupSupplierCandidateService:
    CATEGORY_LABELS = {
        "steel_plate": "钢料",
        "hardware_standard": "五金",
    }

    @staticmethod
    def _clean_text(value) -> str:
        return str(value or "").strip()

    @classmethod
    def _get_group_value(cls, group, key: str, default=None):
        return group.get(key, default) if isinstance(group, dict) else getattr(group, key, default)

    @classmethod
    def _get_detail_value(cls, detail, key: str, default=None):
        return detail.get(key, default) if isinstance(detail, dict) else getattr(detail, key, default)

    @classmethod
    def _category_label(cls, biz_type: str | None) -> str | None:
        normalized = cls._clean_text(biz_type)
        return cls.CATEGORY_LABELS.get(normalized) or normalized or None

    @classmethod
    def _base_payload(
        cls,
        *,
        group,
        supplier_id: int,
        supplier_name: str | None,
        source_type: str,
        rank_no: int,
        detail_ids: list[int],
        operator_id: int | None,
    ):
        return {
            "request_id": int(cls._get_group_value(group, "request_id")),
            "split_group_id": int(cls._get_group_value(group, "id")),
            "group_uid": cls._get_group_value(group, "group_uid"),
            "biz_type": cls._get_group_value(group, "biz_type"),
            "category_name": cls._get_group_value(group, "category_name"),
            "partner_id": int(supplier_id),
            "partner_name": supplier_name,
            "rank_no": rank_no,
            "match_score": 0,
            "price_score": 0,
            "delivery_score": 0,
            "quality_score": 0,
            "cooperation_score": 0,
            "total_score": 0,
            "price": None,
            "status": "pending",
            "source_type": source_type,
            "match_rule_id": None,
            "match_reason": source_type,
            "metadata": {"detailIds": detail_ids},
            "created_by": operator_id,
            "updated_by": operator_id,
        }

    @classmethod
    async def build_payloads(cls, db, *, group, details: list, operator_id: int | None = None) -> list[dict]:
        detail_ids = [
            int(cls._get_detail_value(detail, "request_detail_id"))
            for detail in details
            if cls._get_detail_value(detail, "request_detail_id") is not None
        ]
        biz_type = cls._clean_text(cls._get_group_value(group, "biz_type"))
        category_name = cls._clean_text(cls._get_group_value(group, "category_name"))

        config_rows = await SupplierSplitCategoryConfigDao.list_by_category(
            db,
            material_category=biz_type,
            category_name=category_name,
        )
        enabled_configs = [
            row
            for row in config_rows
            if int(getattr(row, "enabled", 0) or 0) == 1 and getattr(row, "supplier_id", None) is not None
        ]
        if enabled_configs:
            enabled_configs.sort(
                key=lambda item: (
                    getattr(item, "priority_no", None) is None,
                    int(getattr(item, "priority_no", 999999) or 999999),
                    int(getattr(item, "supplier_id")),
                )
            )
            supplier_ids = [int(getattr(item, "supplier_id")) for item in enabled_configs]
            partners = await PartnerDao.list_partners_by_ids(db, supplier_ids)
            partner_map = {int(item.id): item for item in partners if getattr(item, "id", None) is not None}
            payloads = []
            for index, config in enumerate(enabled_configs, start=1):
                supplier_id = int(getattr(config, "supplier_id"))
                partner = partner_map.get(supplier_id)
                if partner is None:
                    continue
                supplier_name = getattr(partner, "partner_name", None) or getattr(config, "supplier_name", None)
                payloads.append(
                    cls._base_payload(
                        group=group,
                        supplier_id=supplier_id,
                        supplier_name=supplier_name,
                        source_type="category_config",
                        rank_no=index,
                        detail_ids=detail_ids,
                        operator_id=operator_id,
                    )
                )
            return payloads

        category_label = cls._category_label(biz_type)
        partners = await PartnerDao.list_procure_suppliers_by_category(db, category_label)
        payloads = []
        for index, partner in enumerate(partners, start=1):
            payloads.append(
                cls._base_payload(
                    group=group,
                    supplier_id=int(partner.id),
                    supplier_name=getattr(partner, "partner_name", None),
                    source_type="supplier_master",
                    rank_no=index,
                    detail_ids=detail_ids,
                    operator_id=operator_id,
                )
            )
        return payloads
