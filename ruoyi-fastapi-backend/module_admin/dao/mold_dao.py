from sqlalchemy import Integer, case, cast, delete, func, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_admin.entity.do.mold_do import Mold, MoldAmount
from module_admin.entity.do.project_do import Project
from module_admin.entity.vo.mold_vo import MoldAmountModel, MoldModel, MoldPageQueryModel
from utils.page_util import PageUtil


class MoldDao:
    @staticmethod
    def _build_mold_sequence_order():
        return case(
            (
                Mold.mold_no.op('~')(r'\.P\d+$'),
                cast(func.substring(Mold.mold_no, r'\.P(\d+)$'), Integer),
            ),
            else_=2147483647,
        )

    @classmethod
    async def get_mold_by_id(cls, db: AsyncSession, mold_id: int) -> Mold | None:
        return (await db.execute(select(Mold).where(Mold.id == mold_id))).scalars().first()

    @classmethod
    async def get_mold_by_mold_no(cls, db: AsyncSession, mold_no: str) -> Mold | None:
        if not mold_no:
            return None
        return (
            await db.execute(select(Mold).where(Mold.mold_no == mold_no, Mold.is_deleted == 0))
        ).scalars().first()

    @classmethod
    async def get_mold_list_by_ids(cls, db: AsyncSession, mold_ids: list[int]) -> list[Mold]:
        if not mold_ids:
            return []
        result = await db.execute(select(Mold).where(Mold.id.in_(mold_ids), Mold.is_deleted == 0))
        return list(result.scalars().all())

    @classmethod
    async def get_mold_list(
        cls, db: AsyncSession, query_object: MoldPageQueryModel, is_page: bool = False
    ) -> PageModel | list[Mold]:
        latest_project_mold_activity = (
            select(
                Mold.project_id.label('project_id'),
                func.max(func.coalesce(Mold.updated_at, Mold.created_at)).label('latest_activity_at'),
            )
            .where(Mold.is_deleted == 0, Mold.project_id.is_not(None))
            .group_by(Mold.project_id)
            .subquery()
        )
        project_sort_time = func.coalesce(
            latest_project_mold_activity.c.latest_activity_at,
            Mold.updated_at,
            Mold.created_at,
        )
        mold_sequence_order = cls._build_mold_sequence_order()
        delivery_date_expr = func.coalesce(Project.end_date, Project.production_end_date, Mold.planned_end_time).label(
            'delivery_date'
        )
        query = (
            select(
                *Mold.__table__.c,
                Project.project_name.label('project_name'),
                delivery_date_expr,
            )
            .outerjoin(latest_project_mold_activity, Mold.project_id == latest_project_mold_activity.c.project_id)
            .outerjoin(Project, Mold.project_id == Project.id)
            .where(
                Mold.mold_no.like(f'%{query_object.mold_no}%') if query_object.mold_no else True,
                Mold.mold_name.like(f'%{query_object.mold_name}%') if query_object.mold_name else True,
                Mold.project_id == query_object.project_id if query_object.project_id is not None else True,
                Mold.project_no.like(f'%{query_object.project_no}%') if query_object.project_no else True,
                Mold.status == query_object.status if query_object.status else True,
                Mold.is_deleted == 0 if query_object.is_deleted is None else Mold.is_deleted == query_object.is_deleted,
            )
            .order_by(
                project_sort_time.desc().nullslast(),
                Mold.project_id.desc().nullslast(),
                mold_sequence_order.asc(),
                Mold.mold_no.asc(),
                Mold.id.asc(),
            )
        )
        return await PageUtil.paginate(db, query, query_object.page_num, query_object.page_size, is_page)

    @classmethod
    async def add_mold_dao(cls, db: AsyncSession, mold: MoldModel) -> Mold:
        db_mold = Mold(**mold.model_dump(exclude={'id', 'created_at', 'updated_at'}, exclude_none=True))
        db.add(db_mold)
        await db.flush()
        return db_mold

    @classmethod
    async def edit_mold_dao(cls, db: AsyncSession, mold: dict) -> None:
        await db.execute(update(Mold).where(Mold.id == mold.get('id')).values(**mold))

    @classmethod
    async def delete_mold_dao(cls, db: AsyncSession, mold_ids: list[int]) -> None:
        await db.execute(delete(Mold).where(Mold.id.in_(mold_ids)))

    @classmethod
    async def get_molds_by_project_id(cls, db: AsyncSession, project_id: int) -> list[Mold]:
        query = select(Mold).where(Mold.project_id == project_id, Mold.is_deleted == 0)
        return list((await db.execute(query)).scalars().all())

    @classmethod
    async def get_molds_by_project_ids(cls, db: AsyncSession, project_ids: list[int]) -> list[Mold]:
        if not project_ids:
            return []
        query = select(Mold).where(Mold.project_id.in_(project_ids)).order_by(Mold.id.desc())
        return list((await db.execute(query)).scalars().all())

    @classmethod
    async def fill_empty_mold_type_by_project_id(cls, db: AsyncSession, project_id: int, mold_type: str) -> None:
        if project_id is None or not mold_type:
            return
        await db.execute(
            update(Mold)
            .where(
                Mold.project_id == project_id,
                Mold.is_deleted == 0,
                or_(Mold.mold_type.is_(None), Mold.mold_type == ''),
            )
            .values(mold_type=mold_type)
        )

    @classmethod
    async def sync_mold_type_by_project_id(cls, db: AsyncSession, project_id: int, mold_type: str | None) -> None:
        if project_id is None:
            return
        await db.execute(
            update(Mold)
            .where(
                Mold.project_id == project_id,
                Mold.is_deleted == 0,
            )
            .values(mold_type=mold_type)
        )

    @classmethod
    async def get_mold_amount(cls, db: AsyncSession, mold_id: int) -> MoldAmount | None:
        query = select(MoldAmount).where(MoldAmount.mold_id == mold_id, MoldAmount.is_deleted == 0)
        return (await db.execute(query)).scalars().first()

    @classmethod
    async def get_mold_amount_list_by_mold_id(cls, db: AsyncSession, mold_id: int) -> list[MoldAmount]:
        query = (
            select(MoldAmount)
            .where(MoldAmount.mold_id == mold_id, MoldAmount.is_deleted == 0)
            .order_by(MoldAmount.id)
        )
        return list((await db.execute(query)).scalars().all())

    @classmethod
    async def get_mold_amount_list(cls, db: AsyncSession, project_id: int) -> list[MoldAmount]:
        query = (
            select(MoldAmount)
            .where(MoldAmount.project_id == project_id, MoldAmount.is_deleted == 0)
            .order_by(MoldAmount.id)
        )
        return list((await db.execute(query)).scalars().all())

    @classmethod
    async def add_mold_amount_dao(cls, db: AsyncSession, amount: MoldAmountModel) -> MoldAmount:
        db_amount = MoldAmount(**amount.model_dump(exclude={'id', 'created_at', 'updated_at'}, exclude_none=True))
        db.add(db_amount)
        await db.flush()
        return db_amount

    @classmethod
    async def edit_mold_amount_dao(cls, db: AsyncSession, amount: dict) -> None:
        await db.execute(update(MoldAmount).where(MoldAmount.id == amount.get('id')).values(**amount))

    @classmethod
    async def delete_mold_amount_dao(cls, db: AsyncSession, amount_id: int) -> None:
        await db.execute(update(MoldAmount).where(MoldAmount.id == amount_id).values(is_deleted=1))

    @classmethod
    async def delete_mold_amounts_by_relation_ids(
        cls,
        db: AsyncSession,
        contract_ids: list[int] | None = None,
        project_ids: list[int] | None = None,
        mold_ids: list[int] | None = None,
    ) -> None:
        conditions = []
        if contract_ids:
            conditions.append(MoldAmount.contract_id.in_(contract_ids))
        if project_ids:
            conditions.append(MoldAmount.project_id.in_(project_ids))
        if mold_ids:
            conditions.append(MoldAmount.mold_id.in_(mold_ids))
        if not conditions:
            return
        await db.execute(delete(MoldAmount).where(or_(*conditions)))
