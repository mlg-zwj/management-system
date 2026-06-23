from inspect import isawaitable

from sqlalchemy import select

from module_admin.dao.material_supplier_dao import MaterialSupplierDao
from module_admin.dao.partner_dao import PartnerDao
from module_admin.dao.supplier_split_category_config_dao import SupplierSplitCategoryConfigDao
from module_admin.entity.do.user_do import SysUser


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

    @staticmethod
    def _optional_int(value) -> int | None:
        try:
            if value is None or value == "":
                return None
            return int(value)
        except (TypeError, ValueError):
            return None

    @classmethod
    async def resolve_supplier_partner_refs(cls, db, supplier_ids: list[int] | set[int]) -> dict[int, dict]:
        normalized_ids = []
        seen_ids = set()
        for supplier_id in supplier_ids:
            normalized_id = cls._optional_int(supplier_id)
            if normalized_id is None or normalized_id in seen_ids:
                continue
            normalized_ids.append(normalized_id)
            seen_ids.add(normalized_id)
        if not normalized_ids:
            return {}

        direct_partners = await PartnerDao.list_partners_by_ids(db, normalized_ids)
        partner_map = {
            int(item.id): item
            for item in direct_partners
            if getattr(item, "id", None) is not None
        }
        resolved = {
            partner_id: {
                "partner_id": partner_id,
                "partner_name": getattr(partner, "partner_name", None),
                "partner": partner,
                "user": None,
            }
            for partner_id, partner in partner_map.items()
        }

        missing_ids = [supplier_id for supplier_id in normalized_ids if supplier_id not in resolved]
        if not missing_ids:
            return resolved
        if not hasattr(db, "execute"):
            return resolved

        try:
            user_rows = await db.execute(
                select(SysUser).where(
                    SysUser.user_id.in_(missing_ids),
                    SysUser.status == "0",
                    SysUser.del_flag == "0",
                )
            )
            user_scalars = user_rows.scalars()
            if isawaitable(user_scalars):
                if hasattr(user_scalars, "close"):
                    user_scalars.close()
                return resolved
            users = user_scalars.all()
            if isawaitable(users):
                if hasattr(users, "close"):
                    users.close()
                return resolved
            users = list(users)
        except (AttributeError, TypeError):
            return resolved
        user_partner_ids = {
            int(getattr(user, "partner_id"))
            for user in users
            if cls._optional_int(getattr(user, "partner_id", None)) is not None
        }
        user_partners = await PartnerDao.list_partners_by_ids(db, user_partner_ids)
        user_partner_map = {
            int(item.id): item
            for item in user_partners
            if getattr(item, "id", None) is not None
        }

        for user in users:
            user_id = cls._optional_int(getattr(user, "user_id", None))
            partner_id = cls._optional_int(getattr(user, "partner_id", None))
            if user_id is None or partner_id is None:
                continue
            partner = user_partner_map.get(partner_id)
            if partner is None:
                continue
            resolved[user_id] = {
                "partner_id": partner_id,
                "partner_name": getattr(partner, "partner_name", None) or getattr(user, "partner_name", None),
                "partner": partner,
                "user": user,
            }
        return resolved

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
        request_id = cls._optional_int(cls._get_group_value(group, "request_id"))
        split_group_id = cls._optional_int(cls._get_group_value(group, "id"))
        if request_id is None:
            raise ValueError("拆单组缺少 request_id，不能生成候选供应商。")
        if split_group_id is None:
            raise ValueError("拆单组缺少 id，不能生成候选供应商。")
        return {
            "request_id": request_id,
            "split_group_id": split_group_id,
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
            "ranking_reason": source_type,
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
            supplier_ref_map = await cls.resolve_supplier_partner_refs(db, supplier_ids)
            payloads = []
            for config in enabled_configs:
                supplier_id = int(getattr(config, "supplier_id"))
                supplier_ref = supplier_ref_map.get(supplier_id)
                if supplier_ref is None:
                    continue
                supplier_name = supplier_ref.get("partner_name") or getattr(config, "supplier_name", None)
                payloads.append(
                    cls._base_payload(
                        group=group,
                        supplier_id=int(supplier_ref["partner_id"]),
                        supplier_name=supplier_name,
                        source_type="category_config",
                        rank_no=len(payloads) + 1,
                        detail_ids=detail_ids,
                        operator_id=operator_id,
                    )
                )
                supplier_priority_no = getattr(config, "priority_no", None)
                if supplier_priority_no is not None:
                    payloads[-1]["metadata"]["supplierPriorityNo"] = supplier_priority_no
            if payloads:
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
