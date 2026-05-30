"""业务事件自动推送到消息沟通"""
from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from module_entrust.entity.do.entrust_do import (
    EntrustChatSession,
    EntrustOutsourceOrder,
    EntrustOutsourceRequest,
    EntrustSupplier,
)
from module_entrust.service.chat_service import ChatService
from module_entrust.service.ws_manager import WebSocketManager
from module_admin.entity.do.user_do import SysUser
from utils.log_util import logger


class ChatNotifyService:

    @staticmethod
    async def _resolve_our_user_id(
        db: AsyncSession,
        *,
        order: EntrustOutsourceOrder | None = None,
        inquiry_id: int | None = None,
    ) -> int | None:
        request_id = order.request_id if order else inquiry_id
        if request_id:
            uid = (await db.execute(
                select(EntrustOutsourceRequest.created_by).where(
                    EntrustOutsourceRequest.id == request_id
                )
            )).scalar_one_or_none()
            if uid:
                return int(uid)
        if order and order.created_by:
            return int(order.created_by)
        return None

    @staticmethod
    async def _receiver_user_id(
        db: AsyncSession,
        session_id: int,
        actor_side: str,
        our_user_id: int,
    ) -> int | None:
        session = (await db.execute(
            select(EntrustChatSession).where(EntrustChatSession.id == session_id)
        )).scalar_one_or_none()
        if not session:
            return None
        if actor_side == 'our':
            if session.supplier_user_id:
                exists = (await db.execute(
                    select(SysUser.user_id).where(SysUser.user_id == session.supplier_user_id)
                )).scalar_one_or_none()
                if exists:
                    return int(session.supplier_user_id)
            uid = await ChatNotifyService._supplier_login_user_id(db, session.supplier_id)
            if uid and uid != session.supplier_user_id:
                session.supplier_user_id = uid
            return int(uid) if uid else None
        return our_user_id

    @staticmethod
    async def _supplier_login_user_id(db: AsyncSession, supplier_id: int | None) -> int | None:
        if not supplier_id:
            return None
        uid = (await db.execute(
            select(EntrustSupplier.user_id).where(EntrustSupplier.id == supplier_id)
        )).scalar_one_or_none()
        if uid:
            exists = (await db.execute(
                select(SysUser.user_id).where(SysUser.user_id == uid)
            )).scalar_one_or_none()
            if exists:
                return int(uid)
        uid = (await db.execute(
            select(SysUser.user_id).where(
                SysUser.partner_id == supplier_id,
                SysUser.status == '0',
                SysUser.del_flag == '0',
            ).order_by(SysUser.user_id.desc())
        )).scalar_one_or_none()
        return int(uid) if uid else None

    @staticmethod
    def _msg_payload(msg_vo, actor_user_id: int) -> dict:
        msg_dict = msg_vo.model_dump(by_alias=True)
        msg_dict['sender_name'] = '系统通知'
        return {'receiver_id': None, 'msg': msg_dict, 'actor_id': actor_user_id}

    @staticmethod
    async def push_after_commit(payload: dict | None) -> None:
        if not payload:
            return
        receiver_id = payload.get('receiver_id')
        msg_data = payload.get('msg')
        actor_id = payload.get('actor_id')
        if receiver_id and msg_data and receiver_id != actor_id:
            try:
                await WebSocketManager.send_to_user(
                    int(receiver_id), {'type': 'new_message', 'data': msg_data},
                )
            except Exception as e:
                logger.warning(f'chat ws push failed: {e}')

    @staticmethod
    async def push_all_after_commit(payloads: list[dict | None]) -> None:
        for p in payloads:
            await ChatNotifyService.push_after_commit(p)

    @staticmethod
    async def notify_order(
        db: AsyncSession,
        order: EntrustOutsourceOrder,
        *,
        actor_user_id: int,
        actor_side: str,
        content: str,
        event: str,
        extra: dict | None = None,
    ) -> dict | None:
        try:
            our_user_id = await ChatNotifyService._resolve_our_user_id(db, order=order)
            if not our_user_id or not order.supplier_id:
                return None
            session_id = await ChatService.get_or_create_session(
                db,
                our_user_id,
                order.supplier_id,
                project_id=order.project_id,
                request_id=order.request_id,
            )
            if not session_id:
                return None
            msg_vo = await ChatService.send_message(
                db,
                actor_side,
                actor_user_id,
                session_id,
                content,
                'system',
                {
                    **(extra or {}),
                    'event': event,
                    'order_id': order.id,
                    'order_no': order.order_no,
                    'project_id': order.project_id,
                },
            )
            payload = ChatNotifyService._msg_payload(msg_vo, actor_user_id)
            payload['receiver_id'] = await ChatNotifyService._receiver_user_id(
                db, session_id, actor_side, our_user_id,
            )
            return payload
        except Exception as e:
            logger.warning(f'chat notify order failed: {e}')
            return None

    @staticmethod
    async def notify_inquiry_supplier(
        db: AsyncSession,
        *,
        inquiry_id: int,
        project_id: int | None,
        supplier_id: int,
        our_user_id: int,
        actor_user_id: int,
        actor_side: str,
        content: str,
        event: str,
        extra: dict | None = None,
    ) -> dict | None:
        try:
            session_id = await ChatService.get_or_create_session(
                db,
                our_user_id,
                supplier_id,
                project_id=project_id,
                request_id=inquiry_id,
            )
            if not session_id:
                return None
            msg_vo = await ChatService.send_message(
                db,
                actor_side,
                actor_user_id,
                session_id,
                content,
                'system',
                {
                    **(extra or {}),
                    'event': event,
                    'inquiry_id': inquiry_id,
                    'project_id': project_id,
                },
            )
            payload = ChatNotifyService._msg_payload(msg_vo, actor_user_id)
            payload['receiver_id'] = await ChatNotifyService._receiver_user_id(
                db, session_id, actor_side, our_user_id,
            )
            return payload
        except Exception as e:
            logger.warning(f'chat notify inquiry failed: {e}')
            return None
