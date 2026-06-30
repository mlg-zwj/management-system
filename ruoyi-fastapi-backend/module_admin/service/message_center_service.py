import re
import json
from datetime import datetime

from sqlalchemy import and_, desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from exceptions.exception import ServiceException
from module_admin.dao.message_read_dao import MessageReadDao
from module_admin.dao.material_inbound_dao import MaterialInboundDao
from module_admin.dao.notice_dao import NoticeDao
from module_admin.dao.notice_read_dao import NoticeReadDao
from module_admin.dao.purchase_request_dao import PurchaseRequestDao
from module_admin.entity.do.notice_do import SysNotice
from module_admin.entity.do.workflow_do import TodoTask
from module_admin.entity.vo.message_center_vo import (
    MessageCenterDeleteModel,
    MessageCenterDetailQueryModel,
    MessageCenterItemModel,
    MessageCenterPageQueryModel,
    MessageCenterReadModel,
)
from module_admin.entity.vo.notice_vo import NoticeModel
from module_admin.entity.vo.user_vo import CurrentUserModel
from module_admin.service.notification_recipient_service import NotificationRecipientService


class MessageCenterService:
    TODO_SOURCE_SET = {
        'todo',
        'purchase_request',
        'purchase_order',
        'material_inbound',
        'bom_pending_purchase',
        'purchase_price_approval',
    }
    META_PREFIX = '[MSG_META]'
    META_KEY_ALIAS = {
        'scene': 'sc',
        'module': 'm',
        'bizType': 'bt',
        'bizId': 'bi',
        'bizNo': 'bn',
        'actor': 'a',
        'op': 'op',
        'opLabel': 'ol',
        'status': 'st',
        'statusLabel': 'sl',
        'msgType': 'mt',
        'action': 'ac',
        'actionLabel': 'al',
        'routePath': 'rp',
        'routeQuery': 'rq',
        'recipientUserIds': 'ru',
    }
    META_KEY_REVERSE_ALIAS = {value: key for key, value in META_KEY_ALIAS.items()}

    @classmethod
    async def create_notice(
        cls,
        db: AsyncSession,
        *,
        title: str,
        content: str,
        create_by: str = 'system',
        remark: str | None = None,
    ) -> None:
        notice = NoticeModel(
            notice_title=title[:50],
            notice_type='1',
            notice_content=content.encode('utf-8'),
            status='0',
            create_by=create_by,
            create_time=datetime.now(),
            update_by=create_by,
            update_time=datetime.now(),
            remark=remark,
        )
        await NoticeDao.add_notice_dao(db, notice)

    @classmethod
    async def create_business_trace(
        cls,
        db: AsyncSession,
        *,
        title: str,
        content: str,
        module_name: str,
        business_type: str,
        business_id: int,
        business_no: str | None,
        operator_name: str,
        operation_type: str,
        operation_type_label: str,
        operation_status: str,
        operation_status_label: str,
        message_type: str = 'approval',
        action_code: str | None = None,
    ) -> None:
        meta = {
            'scene': 'business_trace',
            'module': module_name,
            'bizType': business_type,
            'bizId': business_id,
            'bizNo': business_no,
            'actor': operator_name,
            'op': operation_type,
            'opLabel': operation_type_label,
            'status': operation_status,
            'statusLabel': operation_status_label,
            'msgType': message_type,
            'action': action_code,
        }
        await cls.create_notice(
            db,
            title=title,
            content=content,
            create_by=operator_name,
            remark=cls._encode_message_meta(meta),
        )

    @classmethod
    async def create_targeted_business_notice(
        cls,
        db: AsyncSession,
        *,
        title: str,
        content: str,
        module_name: str,
        business_type: str,
        business_id: int,
        business_no: str | None,
        operator_name: str,
        operation_type: str,
        operation_type_label: str,
        operation_status: str,
        operation_status_label: str,
        recipient_user_ids: list[int],
        message_type: str = 'business',
        action_code: str | None = None,
        route_path: str | None = None,
        route_query: dict | None = None,
        action_label: str | None = None,
    ) -> None:
        normalized_recipient_ids = sorted({int(item) for item in recipient_user_ids if item})
        if not normalized_recipient_ids:
            return
        meta = {
            'scene': 'business_trace',
            'module': module_name,
            'bizType': business_type,
            'bizId': business_id,
            'bizNo': business_no,
            'actor': operator_name,
            'op': operation_type,
            'opLabel': operation_type_label,
            'status': operation_status,
            'statusLabel': operation_status_label,
            'msgType': message_type,
            'action': action_code,
            'actionLabel': action_label,
            'routePath': route_path,
            'routeQuery': route_query,
            'recipientUserIds': normalized_recipient_ids,
        }
        await cls.create_notice(
            db,
            title=title,
            content=content,
            create_by=operator_name,
            remark=cls._encode_message_meta(meta),
        )

    @classmethod
    async def upsert_todo_task(
        cls,
        db: AsyncSession,
        *,
        business_type: str,
        business_id: int,
        business_no: str | None,
        title: str,
        assignee_id: int,
        assignee_name: str,
        node_name: str,
        due_time: datetime | None = None,
    ) -> None:
        existed = (
            await db.execute(
                select(TodoTask).where(
                    and_(
                        TodoTask.business_type == business_type,
                        TodoTask.business_id == business_id,
                        TodoTask.assignee_id == assignee_id,
                        TodoTask.node_name == node_name,
                        TodoTask.is_deleted == 0,
                    )
                )
            )
        ).scalars().first()

        if existed:
            existed.title = title
            existed.business_no = business_no
            existed.assignee_name = assignee_name
            existed.status = 'pending'
            existed.due_time = due_time
            existed.updated_at = datetime.now()
            return

        db.add(
            TodoTask(
                instance_id=0,
                node_id=0,
                node_name=node_name,
                business_type=business_type,
                business_id=business_id,
                business_no=business_no,
                title=title,
                assignee_id=assignee_id,
                assignee_name=assignee_name,
                status='pending',
                due_time=due_time,
                created_at=datetime.now(),
                updated_at=datetime.now(),
                is_deleted=0,
            )
        )
        await db.flush()

    @classmethod
    async def finish_todo_tasks(
        cls,
        db: AsyncSession,
        *,
        business_type: str,
        business_id: int,
        assignee_id: int | None = None,
    ) -> None:
        stmt = select(TodoTask).where(
            and_(
                TodoTask.business_type == business_type,
                TodoTask.business_id == business_id,
                TodoTask.status == 'pending',
                TodoTask.is_deleted == 0,
            )
        )
        if assignee_id is not None:
            stmt = stmt.where(TodoTask.assignee_id == assignee_id)
        tasks = (await db.execute(stmt)).scalars().all()
        for task in tasks:
            task.status = 'done'
            task.updated_at = datetime.now()

    @classmethod
    async def get_message_center_list_services(
        cls,
        db: AsyncSession,
        query_object: MessageCenterPageQueryModel,
        current_user: CurrentUserModel,
    ) -> PageModel[MessageCenterItemModel]:
        user_id = cls._get_current_user_id(current_user)
        notices = []
        for item in await cls._get_active_notices(db):
            if await cls._is_notice_visible_to_current_user(db, item, user_id, current_user):
                notices.append(item)
        todo_tasks = await cls._get_user_pending_todo_tasks(db, user_id)

        notice_read_map = await NoticeReadDao.get_notice_read_map(
            db,
            user_id,
            [int(item.notice_id) for item in notices if getattr(item, 'notice_id', None) is not None],
        )
        items = [cls._build_notice_item(item, notice_read_map.get(int(item.notice_id))) for item in notices]
        items.extend(cls._build_todo_item(item) for item in todo_tasks)
        cls._normalize_actionable_items(items)

        filtered_items = cls._filter_message_items(items, query_object)
        sorted_items = sorted(
            filtered_items,
            key=lambda item: item.create_time or datetime.min,
            reverse=True,
        )

        page_num = max(int(query_object.page_num or 1), 1)
        page_size = max(int(query_object.page_size or 10), 1)
        start = (page_num - 1) * page_size
        end = start + page_size
        page_rows = sorted_items[start:end]

        return PageModel(
            rows=page_rows,
            pageNum=page_num,
            pageSize=page_size,
            total=len(sorted_items),
            hasNext=end < len(sorted_items),
        )

    @classmethod
    async def get_message_center_detail_services(
        cls,
        db: AsyncSession,
        query_object: MessageCenterDetailQueryModel,
        current_user: CurrentUserModel,
    ) -> MessageCenterItemModel:
        user_id = cls._get_current_user_id(current_user)

        if query_object.message_source == 'notice':
            notice = await NoticeDao.get_notice_detail_by_id(db, query_object.message_id)
            if not notice or getattr(notice, 'status', '0') != '0':
                raise ServiceException(message='消息不存在')
            if not await cls._is_notice_visible_to_current_user(db, notice, user_id, current_user):
                raise ServiceException(message='消息不存在')
            read_record = await NoticeReadDao.get_notice_read_detail(db, user_id, query_object.message_id)
            item = cls._build_notice_item(notice, read_record)
            await cls._normalize_single_item(db, item)
            return item

        todo = await cls._get_visible_todo_task(db, query_object.message_id, user_id)
        return cls._build_todo_item(todo)

    @classmethod
    async def mark_message_read_services(
        cls,
        db: AsyncSession,
        payload: MessageCenterReadModel,
        current_user: CurrentUserModel,
    ) -> None:
        user_id = cls._get_current_user_id(current_user)
        if payload.message_source == 'notice':
            notice = await NoticeDao.get_notice_detail_by_id(db, payload.message_id)
            if not notice or getattr(notice, 'status', '0') != '0':
                raise ServiceException(message='消息不存在')
            if not await cls._is_notice_visible_to_current_user(db, notice, user_id, current_user):
                raise ServiceException(message='消息不存在')
            await NoticeReadDao.mark_notice_read(db, user_id, payload.message_id)
        elif payload.message_source in cls.TODO_SOURCE_SET:
            # 实时待办默认不提供已读能力，这里保持幂等，避免前端误调用时报错。
            todo = await cls._get_visible_todo_task(db, payload.message_id, user_id)
            if cls._map_todo_source(todo) != payload.message_source:
                await MessageReadDao.mark_message_read(db, user_id, payload.message_source, payload.message_id)
        else:
            await MessageReadDao.mark_message_read(db, user_id, payload.message_source, payload.message_id)
        await db.commit()

    @classmethod
    async def mark_all_messages_read_services(
        cls,
        db: AsyncSession,
        current_user: CurrentUserModel,
    ) -> None:
        user_id = cls._get_current_user_id(current_user)
        notices = []
        for item in await cls._get_active_notices(db):
            if await cls._is_notice_visible_to_current_user(db, item, user_id, current_user):
                notices.append(item)
        for notice in notices:
            if getattr(notice, 'notice_id', None) is not None:
                await NoticeReadDao.mark_notice_read(db, user_id, int(notice.notice_id))
        await db.commit()

    @classmethod
    async def hard_delete_notice_messages_services(
        cls,
        db: AsyncSession,
        payload: MessageCenterDeleteModel,
        current_user: CurrentUserModel,
    ) -> int:
        user_id = cls._get_current_user_id(current_user)
        notice_ids = cls._parse_id_list(payload.ids)
        if not notice_ids:
            raise ServiceException(message='请选择需要删除的消息')

        notices = (
            await db.execute(
                select(SysNotice).where(
                    SysNotice.notice_id.in_(notice_ids),
                    SysNotice.status == '0',
                )
            )
        ).scalars().all()
        visible_notice_ids = []
        for item in notices:
            if getattr(item, 'notice_id', None) is None:
                continue
            if await cls._is_notice_visible_to_current_user(db, item, user_id, current_user):
                visible_notice_ids.append(int(item.notice_id))
        if not visible_notice_ids:
            raise ServiceException(message='未找到可删除的消息')

        await NoticeReadDao.delete_notice_read_by_notice_ids(db, visible_notice_ids)
        await NoticeDao.delete_notice_by_ids_dao(db, visible_notice_ids)
        await db.commit()
        return len(visible_notice_ids)

    @classmethod
    async def _get_active_notices(cls, db: AsyncSession) -> list[SysNotice]:
        return (
            await db.execute(select(SysNotice).where(SysNotice.status == '0').order_by(desc(SysNotice.create_time)))
        ).scalars().all()

    @classmethod
    async def _get_user_pending_todo_tasks(cls, db: AsyncSession, user_id: int) -> list[TodoTask]:
        return (
            await db.execute(
                select(TodoTask)
                .where(
                    TodoTask.assignee_id == user_id,
                    TodoTask.status == 'pending',
                    TodoTask.is_deleted == 0,
                )
                .order_by(desc(TodoTask.created_at))
            )
        ).scalars().all()

    @classmethod
    async def _get_visible_todo_task(cls, db: AsyncSession, task_id: int, user_id: int) -> TodoTask:
        todo = (
            await db.execute(
                select(TodoTask).where(
                    TodoTask.id == task_id,
                    TodoTask.assignee_id == user_id,
                    TodoTask.is_deleted == 0,
                )
            )
        ).scalars().first()
        if not todo:
            raise ServiceException(message='消息不存在')
        return todo

    @classmethod
    def _get_current_user_id(cls, current_user: CurrentUserModel) -> int:
        user_id = getattr(getattr(current_user, 'user', None), 'user_id', None)
        if user_id is None:
            raise ServiceException(message='当前登录用户信息缺失')
        return int(user_id)

    @classmethod
    def _parse_id_list(cls, ids: str | None) -> list[int]:
        parsed_ids: list[int] = []
        for raw_id in str(ids or '').split(','):
            item_id = cls._safe_int(raw_id.strip())
            if item_id is not None and item_id > 0 and item_id not in parsed_ids:
                parsed_ids.append(item_id)
        return parsed_ids

    @classmethod
    def _filter_message_items(
        cls,
        items: list[MessageCenterItemModel],
        query_object: MessageCenterPageQueryModel,
    ) -> list[MessageCenterItemModel]:
        keyword = (query_object.keyword or '').strip().lower()
        message_type = (query_object.message_type or '').strip()
        read_status = query_object.read_status or 'all'

        filtered_items: list[MessageCenterItemModel] = []
        for item in items:
            if keyword:
                haystacks = [
                    item.title or '',
                    item.content or '',
                    item.content_preview or '',
                    item.business_no or '',
                    item.module_name or '',
                    item.operation_type_label or '',
                    item.operator_name or '',
                    item.create_by or '',
                    item.remark or '',
                ]
                if keyword not in ' '.join(haystacks).lower():
                    continue
            if message_type and item.message_type != message_type:
                continue
            if read_status == 'read' and not item.read_flag:
                continue
            if read_status == 'unread' and item.supports_read and item.read_flag:
                continue
            filtered_items.append(item)
        return filtered_items

    @classmethod
    def _build_notice_item(cls, notice: SysNotice, read_record) -> MessageCenterItemModel:
        content = cls._decode_notice_content(getattr(notice, 'notice_content', None))
        title = getattr(notice, 'notice_title', '') or '未命名消息'
        raw_remark = getattr(notice, 'remark', None)
        metadata = cls._parse_message_meta(raw_remark)
        message_type = cls._infer_notice_message_type(notice, title, content, raw_remark, metadata)
        route_path, route_query, action_label = cls._infer_notice_route(
            int(notice.notice_id),
            title,
            content,
            raw_remark,
            message_type,
            metadata,
        )
        business_type = metadata.get('bizType') or None
        business_id = cls._safe_int(metadata.get('bizId'))
        business_no = metadata.get('bizNo') or cls._extract_repair_no(title, content, raw_remark)
        if business_type == 'purchase_request':
            route_path = '/purchase/approval'
            route_query = {'from': 'approvalManage'}
            if business_id is not None:
                route_query['requestId'] = str(business_id)
            if business_no:
                route_query['requestNo'] = str(business_no)
            action_label = '查看审批'
        module_name = metadata.get('module') or cls._infer_module_name(message_type, business_type)
        operation_type = metadata.get('op') or 'notify'
        operation_type_label = metadata.get('opLabel') or cls._infer_notice_operation_type_label(message_type)
        operator_name = metadata.get('actor') or getattr(notice, 'create_by', None)
        operation_status = metadata.get('status') or cls._infer_notice_operation_status(message_type)
        operation_status_label = metadata.get('statusLabel') or cls._infer_notice_operation_status_label(message_type)
        action_code = metadata.get('action') or None

        return MessageCenterItemModel(
            message_source='notice',
            message_id=int(notice.notice_id),
            title=title,
            content=content,
            content_preview=cls._build_preview(content),
            message_type=message_type,
            message_type_label=cls._message_type_label(message_type),
            notice_type=getattr(notice, 'notice_type', None),
            business_type=business_type,
            business_id=business_id,
            business_no=business_no,
            module_name=module_name,
            operation_type=operation_type,
            operation_type_label=operation_type_label,
            operator_name=operator_name,
            operation_status=operation_status,
            operation_status_label=operation_status_label,
            action_code=action_code,
            route_path=route_path,
            route_query=route_query,
            action_label=action_label,
            supports_read=True,
            read_flag=read_record is not None,
            read_time=getattr(read_record, 'read_time', None),
            create_by=getattr(notice, 'create_by', None),
            create_time=getattr(notice, 'create_time', None),
            status=getattr(notice, 'status', None),
            remark=raw_remark if not metadata else None,
        )

    @classmethod
    def _build_todo_item(cls, todo: TodoTask) -> MessageCenterItemModel:
        message_source = cls._map_todo_source(todo)
        route_path, route_query, action_label = cls._map_todo_route(todo)
        content = cls._build_todo_content(todo)
        if getattr(todo, 'business_type', None) == 'purchase_request':
            route_path = '/purchase/approval'
            route_query = {'from': 'approvalManage'}
            if getattr(todo, 'business_id', None) is not None:
                route_query['requestId'] = str(getattr(todo, 'business_id'))
            if getattr(todo, 'business_no', None):
                route_query['requestNo'] = str(getattr(todo, 'business_no'))
            action_label = '进入采购审批'

        return MessageCenterItemModel(
            message_source=message_source,
            message_id=int(todo.id),
            title=getattr(todo, 'title', None) or '待处理审批',
            content=content,
            content_preview=cls._build_preview(content),
            message_type='approval',
            message_type_label=cls._message_type_label('approval'),
            notice_type=None,
            business_type=getattr(todo, 'business_type', None),
            business_id=getattr(todo, 'business_id', None),
            business_no=getattr(todo, 'business_no', None),
            module_name=cls._todo_module_name(getattr(todo, 'business_type', None)),
            operation_type='todo',
            operation_type_label='待审批',
            operator_name=getattr(todo, 'assignee_name', None),
            operation_status='pending',
            operation_status_label='待处理',
            action_code=cls._todo_action_code(todo),
            route_path=route_path,
            route_query=route_query,
            action_label=action_label,
            supports_read=False,
            read_flag=False,
            read_time=None,
            create_by=getattr(todo, 'assignee_name', None),
            create_time=getattr(todo, 'created_at', None),
            status=getattr(todo, 'status', None),
            remark=f'当前节点：{getattr(todo, "node_name", "") or "-"}',
        )

    @classmethod
    def _decode_notice_content(cls, raw_content) -> str:
        if raw_content is None:
            return ''
        if isinstance(raw_content, (bytes, bytearray)):
            for encoding in ('utf-8', 'gbk', 'gb18030'):
                try:
                    return raw_content.decode(encoding)
                except UnicodeDecodeError:
                    continue
            return raw_content.decode('utf-8', errors='ignore')
        return str(raw_content)

    @classmethod
    def _build_preview(cls, content: str | None, limit: int = 120) -> str | None:
        if not content:
            return None
        cleaned = re.sub(r'\s+', ' ', str(content)).strip()
        if len(cleaned) <= limit:
            return cleaned
        return f'{cleaned[:limit].rstrip()}...'

    @classmethod
    def _infer_notice_message_type(
        cls,
        notice: SysNotice,
        title: str,
        content: str,
        remark: str | None,
        metadata: dict | None = None,
    ) -> str:
        if metadata and metadata.get('msgType'):
            return str(metadata.get('msgType'))
        combined = f'{title} {content} {remark or ""}'
        if '整修单' in combined or '异常' in combined:
            return 'abnormal'
        if any(keyword in combined for keyword in ('采购', '入库', 'BOM', '项目', '排产', '工单')):
            return 'business'
        if getattr(notice, 'notice_type', None) == '2':
            return 'announcement'
        return 'system'

    @classmethod
    def _infer_notice_route(
        cls,
        notice_id: int,
        title: str,
        content: str,
        remark: str | None,
        message_type: str,
        metadata: dict | None = None,
    ) -> tuple[str | None, dict | None, str | None]:
        if metadata:
            route_path, route_query, action_label = cls._infer_business_route(metadata)
            if route_path:
                return route_path, route_query, action_label
        repair_no = cls._extract_repair_no(title, content, remark)
        if repair_no:
            return (
                '/abnormal/repair',
                {'repairNo': repair_no, 'from': 'approvalManage', 'autoOpen': '1'},
                '查看整修单',
            )
        if message_type == 'business':
            return (
                '/workflow/approvalMessage',
                {
                    'messageType': 'business',
                    'from': 'approvalManage',
                    'autoOpen': '1',
                    'messageId': str(notice_id),
                    'messageSource': 'notice',
                },
                '查看业务消息',
            )
        if message_type == 'announcement':
            return (
                '/workflow/approvalMessage',
                {
                    'messageType': 'announcement',
                    'from': 'approvalManage',
                    'autoOpen': '1',
                    'messageId': str(notice_id),
                    'messageSource': 'notice',
                },
                '查看公告',
            )
        return None, None, None

    @classmethod
    def _extract_repair_no(cls, *text_values: str | None) -> str | None:
        for text in text_values:
            matched = re.search(r'\b(?:RP|RJ)\d{8,}\b', str(text or ''))
            if matched:
                return matched.group(0)
        return None

    @classmethod
    def _map_todo_source(cls, todo: TodoTask) -> str:
        business_type = getattr(todo, 'business_type', None)
        if business_type == 'purchase_request':
            return 'purchase_request'
        if business_type == 'purchase_price_approval':
            return 'purchase_price_approval'
        return 'todo'

    @classmethod
    def _todo_action_code(cls, todo: TodoTask) -> str | None:
        business_type = getattr(todo, 'business_type', None)
        if business_type == 'purchase_request':
            return 'approve_purchase_request'
        if business_type == 'purchase_price_approval':
            return 'approve_purchase_price'
        return None

    @classmethod
    def _map_todo_route(cls, todo: TodoTask) -> tuple[str, dict | None, str]:
        business_type = getattr(todo, 'business_type', None)
        business_no = getattr(todo, 'business_no', None)
        business_id = getattr(todo, 'business_id', None)
        if business_type == 'purchase_request':
            return '/purchase/request', {'from': 'approvalManage'}, '进入采购申请'
        if business_type == 'purchase_price_approval':
            query = {'from': 'approvalManage', 'businessType': 'purchase_price_approval', 'autoOpen': '1'}
            if getattr(todo, 'id', None) is not None:
                query['todoId'] = str(todo.id)
            return '/workflow/myTodo', query, '处理价格审批'
        if business_type == 'delivery_change':
            return '/system/deliveryChange', {'from': 'approvalManage'}, '进入交期变更'
        if business_type == 'design_change':
            return '/designChange/apply', {'from': 'approvalManage'}, '进入设变申请'
        if business_type == 'repair_order':
            query = {'from': 'approvalManage'}
            if business_no:
                query['repairNo'] = business_no
            query['autoOpen'] = '1'
            return '/abnormal/repair', query, '进入整修单'
        return '/workflow/myTodo', {'from': 'approvalManage'}, '进入我的待办'

    @classmethod
    def _build_todo_content(cls, todo: TodoTask) -> str:
        business_no = getattr(todo, 'business_no', None) or '-'
        node_name = getattr(todo, 'node_name', None) or '-'
        title = getattr(todo, 'title', None) or '待处理审批'
        assignee_name = getattr(todo, 'assignee_name', None) or '-'
        due_time = getattr(todo, 'due_time', None)
        due_text = due_time.strftime('%Y-%m-%d %H:%M:%S') if due_time else '未设置'
        return (
            f'{title}。业务单号：{business_no}；当前节点：{node_name}；'
            f'处理人：{assignee_name}；截止时间：{due_text}。'
        )

    @classmethod
    def _normalize_actionable_items(cls, items: list[MessageCenterItemModel]) -> None:
        terminal_status_map: dict[int, str] = {}
        for item in items:
            if item.business_type == 'purchase_request' and item.business_id and item.operation_status in {
                'approved',
                'cancelled',
                'rejected',
            }:
                terminal_status_map[int(item.business_id)] = item.operation_status
            if item.business_type == 'material_inbound' and item.business_id and item.operation_status in {
                'approved',
                'cancelled',
                'rejected',
            }:
                terminal_status_map[int(item.business_id)] = item.operation_status

        if not terminal_status_map:
            return

        for item in items:
            if item.business_type in {'purchase_request', 'material_inbound'} and item.business_id and int(item.business_id) in terminal_status_map:
                if item.action_code in {'approve_purchase_request', 'approve_material_inbound'}:
                    item.action_code = None

    @classmethod
    async def _normalize_single_item(cls, db: AsyncSession, item: MessageCenterItemModel) -> None:
        if item.business_type == 'purchase_request' and item.business_id and item.action_code == 'approve_purchase_request':
            purchase_request = await PurchaseRequestDao.get_purchase_request_by_id(db, int(item.business_id))
            if purchase_request and int(getattr(purchase_request, 'status', 0) or 0) != 0:
                item.action_code = None
        if item.business_type == 'material_inbound' and item.business_id and item.action_code == 'approve_material_inbound':
            material_inbound = await MaterialInboundDao.get_material_inbound_by_id(db, int(item.business_id))
            if material_inbound and int(getattr(material_inbound, 'status', 0) or 0) != 0:
                item.action_code = None

    @classmethod
    def _encode_message_meta(cls, payload: dict) -> str:
        compact_payload = {}
        for key, value in payload.items():
            if value in (None, '', []):
                continue
            compact_key = cls.META_KEY_ALIAS.get(key, key)
            compact_payload[compact_key] = value
        return f'{cls.META_PREFIX}{json.dumps(compact_payload, ensure_ascii=False, separators=(",", ":"))}'

    @classmethod
    def _parse_message_meta(cls, remark: str | None) -> dict:
        if not remark or not str(remark).startswith(cls.META_PREFIX):
            return {}
        try:
            parsed = json.loads(str(remark)[len(cls.META_PREFIX):])
            if not isinstance(parsed, dict):
                return {}
            normalized = {}
            for key, value in parsed.items():
                normalized_key = cls.META_KEY_REVERSE_ALIAS.get(key, key)
                normalized[normalized_key] = value
            return normalized
        except json.JSONDecodeError:
            return {}

    @classmethod
    def _is_notice_visible_to_user(cls, notice: SysNotice, user_id: int) -> bool:
        metadata = cls._parse_message_meta(getattr(notice, 'remark', None))
        recipient_ids = metadata.get('recipientUserIds')
        if not recipient_ids:
            return True
        if not isinstance(recipient_ids, list):
            recipient_ids = [recipient_ids]
        normalized_ids = {cls._safe_int(item) for item in recipient_ids}
        return int(user_id) in {item for item in normalized_ids if item is not None}

    @classmethod
    async def _is_notice_visible_to_current_user(
        cls,
        db: AsyncSession,
        notice: SysNotice,
        user_id: int,
        current_user: CurrentUserModel,
    ) -> bool:
        metadata = cls._parse_message_meta(getattr(notice, 'remark', None))
        if metadata.get('recipientUserIds'):
            return cls._is_notice_visible_to_user(notice, user_id)

        if metadata.get('bizType') != 'purchase_request':
            return True
        if cls._is_current_user_admin(current_user) or cls._current_user_has_any_role(
            current_user,
            NotificationRecipientService.PURCHASE_ROLE_KEYS,
        ):
            return True

        business_id = cls._safe_int(metadata.get('bizId'))
        if business_id is None:
            return False
        purchase_request = await PurchaseRequestDao.get_purchase_request_base_by_id(db, business_id)
        applicant_id = cls._safe_int(cls._row_value(purchase_request, 'applicant_id'))
        return applicant_id is not None and applicant_id == int(user_id)

    @classmethod
    def _is_current_user_admin(cls, current_user: CurrentUserModel) -> bool:
        user = getattr(current_user, 'user', None)
        return bool(getattr(user, 'admin', False) or getattr(user, 'user_id', None) == 1)

    @classmethod
    def _current_user_has_any_role(cls, current_user: CurrentUserModel, role_keys: set[str]) -> bool:
        normalized_role_keys = {str(item or '').strip() for item in role_keys if str(item or '').strip()}
        for role_key in getattr(current_user, 'roles', None) or []:
            if str(role_key or '').strip() in normalized_role_keys:
                return True
        for role in getattr(getattr(current_user, 'user', None), 'role', None) or []:
            role_key = cls._row_value(role, 'role_key') or cls._row_value(role, 'roleKey')
            if str(role_key or '').strip() in normalized_role_keys:
                return True
        return False

    @classmethod
    def _row_value(cls, row, field_name: str):
        if isinstance(row, dict):
            return row.get(field_name)
        return getattr(row, field_name, None)

    @classmethod
    def _safe_int(cls, value) -> int | None:
        if value in (None, ''):
            return None
        try:
            return int(value)
        except (TypeError, ValueError):
            return None

    @classmethod
    def _infer_module_name(cls, message_type: str, business_type: str | None = None) -> str:
        if business_type == 'purchase_request':
            return '采购申请'
        if business_type == 'repair_order':
            return '整修单'
        if business_type == 'material_inbound':
            return '入库申请'
        if business_type == 'purchase_supplier_delivery':
            return '供应商发货'
        if business_type == 'assembly':
            return '组装管理'
        if business_type == 'trial_mold':
            return '试模记录'
        if business_type == 'delivery':
            return '交付记录'
        if message_type == 'announcement':
            return '系统公告'
        if message_type == 'abnormal':
            return '异常处理'
        if message_type == 'approval':
            return '审批消息'
        if message_type == 'business':
            return '业务消息'
        return '系统通知'

    @classmethod
    def _infer_notice_operation_type_label(cls, message_type: str) -> str:
        if message_type == 'announcement':
            return '发布公告'
        if message_type == 'approval':
            return '审批通知'
        if message_type == 'abnormal':
            return '异常提醒'
        if message_type == 'business':
            return '业务通知'
        return '系统通知'

    @classmethod
    def _infer_notice_operation_status(cls, message_type: str) -> str:
        if message_type == 'approval':
            return 'pending'
        return 'success'

    @classmethod
    def _infer_notice_operation_status_label(cls, message_type: str) -> str:
        if message_type == 'approval':
            return '待处理'
        return '已记录'

    @classmethod
    def _todo_module_name(cls, business_type: str | None) -> str:
        if business_type == 'purchase_request':
            return '采购申请'
        if business_type == 'delivery_change':
            return '交期变更'
        if business_type == 'design_change':
            return '设变申请'
        if business_type == 'repair_order':
            return '整修单'
        if business_type == 'material_inbound':
            return '入库申请'
        return '审批待办'

    @classmethod
    def _infer_business_route(cls, metadata: dict) -> tuple[str | None, dict | None, str | None]:
        explicit_route_path = metadata.get('routePath')
        if explicit_route_path:
            route_query = metadata.get('routeQuery') if isinstance(metadata.get('routeQuery'), dict) else None
            if route_query and str(route_query.get('autoRun') or '') == '1':
                return str(explicit_route_path), route_query, metadata.get('actionLabel') or '查看并排程'
            return str(explicit_route_path), route_query, metadata.get('actionLabel') or '查看详情'
        business_type = metadata.get('bizType')
        business_id = cls._safe_int(metadata.get('bizId'))
        business_no = metadata.get('bizNo')
        if business_type == 'purchase_request':
            query = {'from': 'approvalManage'}
            if business_id is not None:
                query['requestId'] = str(business_id)
                query['autoOpen'] = '1'
            elif business_no:
                query['requestNo'] = str(business_no)
            return '/purchase/request', query, '查看申请'
        if business_type == 'repair_order' and business_no:
            return '/abnormal/repair', {'repairNo': business_no, 'from': 'approvalManage', 'autoOpen': '1'}, '查看整修单'
        if business_type == 'design_change':
            query = {'from': 'approvalManage'}
            if business_id is not None:
                query['changeId'] = str(business_id)
                query['autoOpen'] = '1'
            elif business_no:
                query['changeNo'] = str(business_no)
            return '/designChange/apply', query, '查看设变'
        if business_type == 'material_inbound':
            query = {'from': 'approvalManage'}
            if business_id is not None:
                query['inboundId'] = str(business_id)
                query['autoOpen'] = '1'
            elif business_no:
                query['inboundNo'] = str(business_no)
            return '/warehouse/inbound', query, '查看入库单'
        if business_type == 'purchase_supplier_delivery':
            query = {'from': 'message'}
            if business_id is not None:
                query['deliveryId'] = str(business_id)
                query['autoOpen'] = '1'
            elif business_no:
                query['deliveryNo'] = str(business_no)
            return '/purchase/arrival-confirm/index', query, '确认到货'
        if business_type == 'assembly':
            query = {'from': 'approvalManage'}
            if business_id is not None:
                query['assemblyId'] = str(business_id)
                query['autoOpen'] = '1'
            elif business_no:
                query['assemblyNo'] = str(business_no)
            return '/system/assembly', query, '查看组装单'
        if business_type == 'trial_mold':
            query = {'from': 'approvalManage'}
            if business_id is not None:
                query['trialId'] = str(business_id)
                query['autoOpen'] = '1'
            elif business_no:
                query['trialNo'] = str(business_no)
            return '/production/trialMold', query, '查看试模单'
        if business_type == 'delivery':
            query = {'from': 'approvalManage'}
            if business_id is not None:
                query['deliveryId'] = str(business_id)
                query['autoOpen'] = '1'
            elif business_no:
                query['deliveryNo'] = str(business_no)
            return '/production/delivery', query, '查看交付单'
        return None, None, None

    @classmethod
    def _message_type_label(cls, message_type: str) -> str:
        return {
            'approval': '审批消息',
            'abnormal': '异常通知',
            'business': '业务提醒',
            'announcement': '系统公告',
            'system': '系统通知',
        }.get(message_type, '系统通知')
