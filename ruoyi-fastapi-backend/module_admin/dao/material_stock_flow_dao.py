from sqlalchemy import and_, or_, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_admin.entity.do.material_stock_flow_do import MaterialStockFlow
from module_admin.entity.vo.material_stock_flow_vo import MaterialStockFlowPageQueryModel
from utils.page_util import PageUtil


class MaterialStockFlowDao:
    _schema_ready = False

    @classmethod
    async def ensure_schema(cls, db: AsyncSession) -> None:
        if cls._schema_ready:
            return
        await db.execute(text("""
            CREATE TABLE IF NOT EXISTS public.material_stock_flow (
                id bigserial PRIMARY KEY,
                flow_no varchar(64) NOT NULL UNIQUE,
                flow_type varchar(20) NOT NULL,
                business_type varchar(50) NOT NULL,
                outbound_flag varchar(50),
                source_type varchar(50),
                source_id bigint,
                source_no varchar(100),
                source_line_id bigint,
                related_flow_id bigint,
                material_id bigint,
                material_no varchar(50),
                material_name varchar(200),
                specification varchar(200),
                unit varchar(20),
                quantity numeric(12, 3) NOT NULL DEFAULT 0,
                supplier_id bigint,
                supplier_name varchar(200),
                outsource_id bigint,
                outsource_name varchar(200),
                order_id bigint,
                order_no varchar(100),
                mold_no varchar(50),
                part_no varchar(64),
                part_name varchar(200),
                operator_id bigint,
                operator_name varchar(100),
                flow_time timestamp NOT NULL DEFAULT now(),
                remark text,
                created_at timestamp NOT NULL DEFAULT now()
            )
        """))
        await db.execute(text(
            'CREATE INDEX IF NOT EXISTS idx_material_stock_flow_source_line '
            'ON public.material_stock_flow (business_type, source_line_id, flow_type)'
        ))
        await db.execute(text(
            'CREATE INDEX IF NOT EXISTS idx_material_stock_flow_time ON public.material_stock_flow (flow_time DESC)'
        ))
        cls._schema_ready = True

    @classmethod
    async def get_list(
        cls,
        db: AsyncSession,
        query_object: MaterialStockFlowPageQueryModel,
        is_page: bool = False,
    ) -> PageModel | list[MaterialStockFlow]:
        await cls.ensure_schema(db)
        conditions = []
        if query_object.flow_type:
            conditions.append(MaterialStockFlow.flow_type == query_object.flow_type)
        if query_object.business_type:
            conditions.append(MaterialStockFlow.business_type == query_object.business_type)
        if query_object.outbound_flag:
            conditions.append(MaterialStockFlow.outbound_flag == query_object.outbound_flag)
        if query_object.source_no:
            conditions.append(MaterialStockFlow.source_no.like(f'%{query_object.source_no}%'))
        if query_object.order_no:
            conditions.append(MaterialStockFlow.order_no.like(f'%{query_object.order_no}%'))
        if query_object.mold_no:
            conditions.append(MaterialStockFlow.mold_no.like(f'%{query_object.mold_no}%'))
        if query_object.material_keyword:
            keyword = f'%{query_object.material_keyword}%'
            conditions.append(or_(
                MaterialStockFlow.material_no.like(keyword),
                MaterialStockFlow.material_name.like(keyword),
                MaterialStockFlow.specification.like(keyword),
                MaterialStockFlow.part_no.like(keyword),
                MaterialStockFlow.part_name.like(keyword),
            ))
        if query_object.begin_time and query_object.end_time:
            conditions.append(MaterialStockFlow.flow_time.between(query_object.begin_time, query_object.end_time))

        query = select(MaterialStockFlow).where(and_(*conditions) if conditions else True).order_by(
            MaterialStockFlow.flow_time.desc(),
            MaterialStockFlow.id.desc(),
        )
        return await PageUtil.paginate(db, query, query_object.page_num, query_object.page_size, is_page)

    @classmethod
    async def get_by_source_line_and_type(
        cls,
        db: AsyncSession,
        business_type: str,
        source_line_id: int,
        flow_type: str,
    ) -> MaterialStockFlow | None:
        await cls.ensure_schema(db)
        result = await db.execute(
            select(MaterialStockFlow).where(
                MaterialStockFlow.business_type == business_type,
                MaterialStockFlow.source_line_id == source_line_id,
                MaterialStockFlow.flow_type == flow_type,
            )
        )
        return result.scalars().first()

    @classmethod
    async def add(cls, db: AsyncSession, flow: MaterialStockFlow) -> MaterialStockFlow:
        await cls.ensure_schema(db)
        db.add(flow)
        await db.flush()
        return flow
