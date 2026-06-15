from types import SimpleNamespace
from typing import Any

from sqlalchemy import and_, delete, func, or_, select, text, update
from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_admin.entity.do.purchase_request_do import PurchaseRequest
from module_admin.entity.do.purchase_request_detail_do import PurchaseRequestDetail
from module_admin.entity.vo.purchase_request_vo import PurchaseRequestModel, PurchaseRequestPageQueryModel
from utils.page_util import PageUtil


class PurchaseRequestDao:
    """
    采购申请数据库操作层
    """

    _column_cache: set[str] | None = None
    _selectable_fields = (
        'id',
        'request_no',
        'request_type',
        'title',
        'total_amount',
        'status',
        'applicant_id',
        'applicant_name',
        'department',
        'expected_date',
        'approval_id',
        'approval_name',
        'approval_time',
        'workflow_instance_id',
        'approval_status',
        'approval_comment',
        'last_approval_time',
        'current_stage_code',
        'stage_snapshot',
        'abnormal_flag',
        'abnormal_reason',
        'abnormal_note',
        'source_system',
        'source_type',
        'change_reason_type',
        'change_reason_sub_type',
        'change_reason_text',
        'urgency_level',
        'source_file_name',
        'tech_requirements',
        'remark',
        'created_at',
        'updated_at',
        'is_deleted',
        'created_by',
        'updated_by',
    )

    @classmethod
    async def get_existing_columns(cls, db: AsyncSession) -> set[str]:
        if cls._column_cache is None:
            result = await db.execute(
                text(
                    """
                    SELECT column_name
                    FROM information_schema.columns
                    WHERE table_schema = current_schema()
                      AND table_name = 'purchase_request'
                    """
                )
            )
            cls._column_cache = {str(row[0]) for row in result.fetchall()}
        return cls._column_cache

    @classmethod
    async def _build_select_columns(cls, db: AsyncSession, field_names: tuple[str, ...] | None = None) -> list:
        existing_columns = await cls.get_existing_columns(db)
        selected_fields = field_names or cls._selectable_fields
        return [
            getattr(PurchaseRequest, field_name)
            for field_name in selected_fields
            if field_name in existing_columns and hasattr(PurchaseRequest, field_name)
        ]

    @staticmethod
    def _to_namespace(row_mapping) -> SimpleNamespace | None:
        if not row_mapping:
            return None
        return SimpleNamespace(**dict(row_mapping))

    @classmethod
    async def get_purchase_request_by_id(cls, db: AsyncSession, purchase_request_id: int) -> PurchaseRequest | None:
        select_columns = await cls._build_select_columns(db)
        purchase_request_info = (
            await db.execute(select(*select_columns).where(PurchaseRequest.id == purchase_request_id))
        ).mappings().first()
        return cls._to_namespace(purchase_request_info)

    @classmethod
    async def get_purchase_request_base_by_id(cls, db: AsyncSession, purchase_request_id: int) -> dict[str, Any] | None:
        base_fields = (
            'id',
            'request_no',
            'title',
            'status',
            'applicant_id',
            'applicant_name',
            'department',
            'total_amount',
            'expected_date',
            'remark',
            'approval_status',
            'workflow_instance_id',
            'source_system',
            'source_type',
            'current_stage_code',
            'stage_snapshot',
            'abnormal_flag',
            'abnormal_reason',
            'abnormal_note',
            'created_at',
        )
        select_columns = await cls._build_select_columns(db, base_fields)
        row = (
            await db.execute(select(*select_columns).where(PurchaseRequest.id == purchase_request_id, PurchaseRequest.is_deleted == 0))
        ).mappings().first()
        return dict(row) if row else None

    @classmethod
    async def get_purchase_request_map_by_ids(
        cls, db: AsyncSession, purchase_request_ids: list[int]
    ) -> dict[int, SimpleNamespace]:
        normalized_ids = [int(purchase_request_id) for purchase_request_id in purchase_request_ids if purchase_request_id]
        if not normalized_ids:
            return {}
        select_columns = await cls._build_select_columns(db)
        rows = (
            await db.execute(
                select(*select_columns).where(PurchaseRequest.id.in_(normalized_ids), PurchaseRequest.is_deleted == 0)
            )
        ).mappings().all()
        return {
            int(row['id']): cls._to_namespace(row)
            for row in rows
            if row.get('id') is not None
        }

    @classmethod
    async def get_legacy_pending_purchase_request_list(
        cls,
        db: AsyncSession,
        request_no: str | None = None,
        applicant_name: str | None = None,
    ) -> list[dict[str, Any]]:
        existing_columns = await cls.get_existing_columns(db)
        select_fields = (
            'id',
            'request_no',
            'title',
            'applicant_name',
            'department',
            'total_amount',
            'expected_date',
            'created_at',
            'approval_status',
            'workflow_instance_id',
            'source_system',
            'remark',
        )
        select_columns = await cls._build_select_columns(db, select_fields)
        conditions = [
            PurchaseRequest.status == 0,
            PurchaseRequest.is_deleted == 0,
        ]
        if request_no:
            conditions.append(PurchaseRequest.request_no.like(f'%{request_no}%'))
        if applicant_name:
            conditions.append(PurchaseRequest.applicant_name.like(f'%{applicant_name}%'))
        if 'workflow_instance_id' in existing_columns:
            conditions.append(PurchaseRequest.workflow_instance_id.is_(None))
        if 'source_system' in existing_columns and 'approval_status' in existing_columns:
            conditions.append(
                or_(
                    PurchaseRequest.source_system.is_(None),
                    PurchaseRequest.source_system != 'design_upload',
                    PurchaseRequest.approval_status == 'pending',
                )
            )
        rows = (
            await db.execute(select(*select_columns).where(*conditions).order_by(PurchaseRequest.created_at.desc()))
        ).mappings().all()
        return [dict(row) for row in rows]

    @classmethod
    async def get_unbootstrapped_design_upload_approval_request_list(
        cls,
        db: AsyncSession,
        request_no: str | None = None,
        applicant_name: str | None = None,
        limit: int = 1000,
    ) -> list[dict[str, Any]]:
        existing_columns = await cls.get_existing_columns(db)
        if not {'source_system', 'approval_status', 'workflow_instance_id'}.issubset(existing_columns):
            return []

        select_fields = (
            'id',
            'request_no',
            'title',
            'applicant_id',
            'applicant_name',
            'department',
            'total_amount',
            'expected_date',
            'created_at',
            'approval_status',
            'workflow_instance_id',
            'source_system',
            'current_stage_code',
            'remark',
        )
        select_columns = await cls._build_select_columns(db, select_fields)
        conditions = [
            PurchaseRequest.status == 0,
            PurchaseRequest.is_deleted == 0,
            PurchaseRequest.source_system == 'design_upload',
            PurchaseRequest.workflow_instance_id.is_(None),
            PurchaseRequest.approval_status.in_(('design_approved', 'pending')),
        ]
        if 'current_stage_code' in existing_columns:
            conditions.append(PurchaseRequest.current_stage_code.in_(('split_group', 'approval_confirm')))
        if request_no:
            conditions.append(PurchaseRequest.request_no.like(f'%{request_no}%'))
        if applicant_name:
            conditions.append(PurchaseRequest.applicant_name.like(f'%{applicant_name}%'))

        rows = (
            await db.execute(
                select(*select_columns)
                .where(*conditions)
                .order_by(PurchaseRequest.created_at.desc())
                .limit(max(int(limit or 1000), 1))
            )
        ).mappings().all()
        return [dict(row) for row in rows]

    @classmethod
    async def get_purchase_request_list(
        cls, db: AsyncSession, query_object: PurchaseRequestPageQueryModel, is_page: bool = False
    ) -> PageModel | list[dict[str, Any]]:
        request_types: set[int] = set()
        if query_object.request_type is not None:
            request_types.add(int(query_object.request_type))
        if query_object.request_type_list:
            for value in str(query_object.request_type_list).split(','):
                value = value.strip()
                if not value:
                    continue
                try:
                    request_types.add(int(value))
                except ValueError:
                    continue

        detail_subquery = (
            select(
                PurchaseRequestDetail.request_id,
                func.max(PurchaseRequestDetail.mold_no).label('mold_no'),
            )
            .group_by(PurchaseRequestDetail.request_id)
            .subquery()
        )
        query = (
            select(
                PurchaseRequest.id,
                PurchaseRequest.request_no,
                PurchaseRequest.request_type,
                PurchaseRequest.title,
                detail_subquery.c.mold_no.label('mold_no'),
                PurchaseRequest.total_amount,
                PurchaseRequest.status,
                PurchaseRequest.applicant_id,
                PurchaseRequest.applicant_name,
                PurchaseRequest.department,
                PurchaseRequest.expected_date,
                PurchaseRequest.approval_id,
                PurchaseRequest.approval_name,
                PurchaseRequest.approval_time,
                PurchaseRequest.current_stage_code,
                PurchaseRequest.stage_snapshot,
                PurchaseRequest.abnormal_flag,
                PurchaseRequest.abnormal_reason,
                PurchaseRequest.abnormal_note,
                PurchaseRequest.remark,
                PurchaseRequest.created_at,
                PurchaseRequest.updated_at,
                PurchaseRequest.is_deleted,
                PurchaseRequest.created_by,
                PurchaseRequest.updated_by,
            )
            .outerjoin(detail_subquery, PurchaseRequest.id == detail_subquery.c.request_id)
            .where(
                PurchaseRequest.request_no.like(f'%{query_object.request_no}%') if query_object.request_no else True,
                detail_subquery.c.mold_no.like(f'%{query_object.mold_no}%') if query_object.mold_no else True,
                PurchaseRequest.title.like(f'%{query_object.title}%') if query_object.title else True,
                PurchaseRequest.status == query_object.status if query_object.status is not None else True,
                PurchaseRequest.request_type.in_(sorted(request_types)) if request_types else True,
                PurchaseRequest.applicant_id == query_object.applicant_id if query_object.applicant_id is not None else True,
                ~and_(
                    PurchaseRequest.source_system == 'design_upload',
                    PurchaseRequest.approval_status == 'design_pending',
                    PurchaseRequest.workflow_instance_id.is_(None),
                ),
                PurchaseRequest.is_deleted == 0,
            )
            .order_by(PurchaseRequest.id.desc())
            .distinct()
        )
        purchase_request_list: PageModel | list[dict[str, Any]] = await PageUtil.paginate(
            db, query, query_object.page_num, query_object.page_size, is_page
        )
        return purchase_request_list

    @classmethod
    async def add_purchase_request_dao(cls, db: AsyncSession, purchase_request: PurchaseRequestModel) -> PurchaseRequest:
        db_purchase_request = PurchaseRequest(
            **purchase_request.model_dump(exclude={'id', 'created_at', 'updated_at'}, exclude_none=True)
        )
        db.add(db_purchase_request)
        await db.flush()
        return db_purchase_request

    @classmethod
    async def edit_purchase_request_dao(cls, db: AsyncSession, purchase_request: dict) -> None:
        existing_columns = await cls.get_existing_columns(db)
        update_payload = {
            key: value
            for key, value in purchase_request.items()
            if key == 'id' or key in existing_columns
        }
        if set(update_payload.keys()) <= {'id'}:
            return
        await db.execute(
            update(PurchaseRequest).where(PurchaseRequest.id == update_payload.get('id')).values(**update_payload)
        )

    @classmethod
    async def delete_purchase_request_dao(cls, db: AsyncSession, purchase_request_ids: list[int]) -> None:
        await db.execute(delete(PurchaseRequest).where(PurchaseRequest.id.in_(purchase_request_ids)))
