from typing import Annotated

from fastapi import Query, WebSocket, WebSocketDisconnect, status
from sqlalchemy.ext.asyncio import AsyncSession

from common.aspect.db_seesion import DBSessionDependency
from common.router import APIRouterPro
from module_admin.service.material_inbound_push_service import MaterialInboundPushService
from utils.log_util import logger


material_inbound_push_controller = APIRouterPro(
    prefix='/material/inbound',
    order_num=23,
    tags=['Warehouse Management - Material Inbound Push'],
)


@material_inbound_push_controller.websocket('/ws')
async def material_inbound_ws(
    websocket: WebSocket,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    token: Annotated[str | None, Query()] = None,
) -> None:
    try:
        await MaterialInboundPushService.authenticate(websocket, query_db, token)
    except Exception as exc:
        logger.warning(f'material inbound websocket auth failed: {exc}')
        await websocket.accept()
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION, reason='Unauthorized')
        return

    await MaterialInboundPushService.connect(websocket)
    try:
        await websocket.send_json({'event': 'connected', 'data': {'message': 'material inbound websocket connected'}})
        await MaterialInboundPushService.wait_for_disconnect(websocket)
    except WebSocketDisconnect:
        pass
    finally:
        await MaterialInboundPushService.disconnect(websocket)
