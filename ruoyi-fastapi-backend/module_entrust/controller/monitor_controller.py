"""
委外加工 — 全流程监控 Controller
"""
from typing import Annotated

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from common.aspect.db_seesion import DBSessionDependency
from common.aspect.pre_auth import PreAuthDependency
from common.router import APIRouterPro
from common.vo import DataResponseModel
from module_entrust.entity.do.entrust_do import EntrustProject, EntrustOutsourceRequest, EntrustOutsourceOrder
from utils.response_util import ResponseUtil

monitor_controller = APIRouterPro(
    prefix='/entrust/monitor',
    order_num=11,
    tags=['委外管理-全流程监控'],
    dependencies=[PreAuthDependency()],
)


@monitor_controller.get('/project-monitor', summary='全流程监控看板')
async def get_project_monitor(
    query_db: Annotated[AsyncSession, DBSessionDependency()],
):
    """返回每个项目及其关联工单的全流程进度"""
    projects = (await query_db.execute(
        select(EntrustProject).order_by(EntrustProject.created_at.desc()).limit(50)
    )).scalars().all()

    result = []
    for p in projects:
        inquiries = (await query_db.execute(
            select(EntrustOutsourceRequest).where(EntrustOutsourceRequest.project_id == p.id)
        )).scalars().all()

        orders = (await query_db.execute(
            select(EntrustOutsourceOrder).where(EntrustOutsourceOrder.project_id == p.id)
        )).scalars().all()

        order_list = [{'order_id': o.id, 'order_no': o.order_no, 'stage': o.stage, 'status': o.status} for o in orders]

        flow_status = 'created'
        if p.status == 'pending_decision':
            flow_status = 'created'
        elif inquiries:
            has_sent = any(i.status in ('sent', 'quoted') for i in inquiries)
            has_won = any(i.winning_quote_id for i in inquiries)
            if has_won:
                flow_status = 'ordered'
            elif has_sent:
                flow_status = 'inquiring'
            else:
                flow_status = 'inquiry_created'
        if orders:
            stages = [o.stage for o in orders]
            if 'delivered' in stages or all(s == 'delivered' for s in stages):
                flow_status = 'delivered'
            elif 'shipping' in stages:
                flow_status = 'shipping'
            elif 'producing' in stages:
                flow_status = 'producing'
            elif 'material_receiving' in stages:
                flow_status = 'material_receiving'
            elif 'accepted' in stages:
                flow_status = 'accepted'

        result.append({
            'project_id': p.id,
            'project_no': p.project_no,
            'project_name': p.name,
            'customer': p.customer,
            'project_status': p.status,
            'outsource_type': p.outsource_type,
            'flow_status': flow_status,
            'inquiry_count': len(inquiries),
            'order_count': len(orders),
            'orders': order_list,
            'created_at': p.created_at.isoformat() if p.created_at else None,
        })

    return ResponseUtil.success(data=result)
