import json
import re
from datetime import datetime

from sqlalchemy import and_, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from module_admin.dao.message_read_dao import MessageReadDao
from module_admin.dao.notice_dao import NoticeDao
from module_admin.dao.notice_read_dao import NoticeReadDao
from module_admin.dao.material_inbound_dao import MaterialInboundDao
from module_admin.dao.material_inbound_detail_dao import MaterialInboundDetailDao
from module_admin.dao.purchase_order_dao import PurchaseOrderDao
from module_admin.dao.purchase_order_detail_dao import PurchaseOrderDetailDao
from module_admin.dao.purchase_request_dao import PurchaseRequestDao
from module_admin.dao.purchase_request_detail_dao import PurchaseRequestDetailDao
from module_admin.entity.do.notice_do import SysNotice
from module_admin.entity.do.workflow_do import TodoTask
from module_admin.entity.vo.bom_vo import BomReportQueryModel
from module_admin.entity.vo.message_center_vo import (
    MessageCenterDetailQueryModel,
    MessageCenterItemModel,
    MessageCenterPageQueryModel,
)
from module_admin.entity.vo.notice_vo import NoticeModel, NoticePageQueryModel
from module_admin.entity.vo.material_inbound_vo import MaterialInboundPageQueryModel
from module_admin.entity.vo.purchase_order_vo import PurchaseOrderPageQueryModel
from module_admin.entity.vo.purchase_request_vo import PurchaseRequestPageQueryModel
from module_admin.entity.vo.user_vo import CurrentUserModel
from module_admin.service.bom_service import BomService
from utils.page_util import PageUtil


class MessageCenterService:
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
        cls, db: AsyncSession, query_object: MessageCenterPageQueryModel, current_user: CurrentUserModel
    ):
        notices = await cls._get_notice_messages(db, query_object, current_user)
        todo_messages = await cls._get_todo_messages(db, query_object, current_user)
        business_messages = await cls._get_business_messages(db, query_object, current_user)
        notices.extend(todo_messages)
        notices.extend(business_messages)
        notices.sort(key=lambda item: item.create_time or datetime.min, reverse=True)
        page_num = max(int(query_object.page_num or 1), 1)
        page_size = max(int(query_object.page_size or 10), 1)
        return PageUtil.get_page_obj([item.model_dump(by_alias=True) for item in notices], page_num, page_size)

    @classmethod
    async def get_message_center_detail_services(
        cls, db: AsyncSession, query_object: MessageCenterDetailQueryModel, current_user: CurrentUserModel
    ) -> MessageCenterItemModel:
        user_id = int(current_user.user.user_id)
        if query_object.message_source == 'todo':
            todo = (
                await db.execute(
                    select(TodoTask).where(
                        TodoTask.id == query_object.message_id,
                        TodoTask.assignee_id == user_id,
                        TodoTask.is_deleted == 0,
                    )
                )
            ).scalars().first()
            if not todo:
                return cls._empty_message(query_object.message_source, query_object.message_id, 'approval', supports_read=False)
            return cls._build_todo_message_item(todo)
        if query_object.message_source == 'notice':
            notice = await NoticeDao.get_notice_detail_by_id(db, query_object.message_id)
            if not notice:
                return cls._empty_message(query_object.message_source, query_object.message_id)
            read_map = await NoticeReadDao.get_notice_read_map(db, user_id, [int(query_object.message_id)])
            return cls._build_notice_message_item(notice, read_map.get(int(query_object.message_id)))
        if query_object.message_source == 'purchase_request':
            request = await PurchaseRequestDao.get_purchase_request_by_id(db, int(query_object.message_id))
            request_row = (
                {
                    'id': request.id,
                    'requestNo': request.request_no,
                    'requestType': request.request_type,
                    'title': request.title,
                    'status': request.status,
                    'applicantName': request.applicant_name,
                    'expectedDate': request.expected_date,
                    'remark': request.remark,
                    'createdAt': request.created_at,
                    'createBy': request.created_by,
                }
                if request
                else None
            )
            if not request_row:
                return cls._empty_message(query_object.message_source, query_object.message_id, 'approval')
            detail_rows = await PurchaseRequestDetailDao.get_purchase_request_detail_list_by_request_id(db, int(query_object.message_id))
            read_map = await MessageReadDao.get_message_read_map(db, user_id, 'purchase_request', [int(query_object.message_id)])
            return cls._build_purchase_request_message_item(
                request_row,
                read_map.get(int(query_object.message_id)),
                detail_rows[0] if detail_rows else None,
            )
        if query_object.message_source == 'purchase_order':
            order_row = await PurchaseOrderDao.get_purchase_order_by_id(db, int(query_object.message_id))
            if not order_row:
                return cls._empty_message(query_object.message_source, query_object.message_id, 'business')
            detail_rows = await PurchaseOrderDetailDao.get_purchase_order_detail_list_by_order_id(
                db, int(query_object.message_id)
            )
            read_map = await MessageReadDao.get_message_read_map(db, user_id, 'purchase_order', [int(query_object.message_id)])
            return cls._build_purchase_order_message_item(
                order_row,
                read_map.get(int(query_object.message_id)),
                detail_rows[0] if detail_rows else None,
            )
        if query_object.message_source == 'material_inbound':
            inbound = await MaterialInboundDao.get_material_inbound_by_id(db, int(query_object.message_id))
            if not inbound:
                return cls._empty_message(query_object.message_source, query_object.message_id, 'business')
            inbound_row = {
                'id': inbound.id,
                'inboundNo': inbound.inbound_no,
                'orderId': inbound.order_id,
                'orderNo': inbound.order_no,
                'partnerName': inbound.partner_name,
                'warehouse': inbound.warehouse,
                'inspectResult': inbound.inspect_result,
                'status': inbound.status,
                'remark': inbound.remark,
                'createdAt': inbound.created_at,
                'updatedAt': inbound.updated_at,
                'createBy': inbound.created_by,
            }
            detail_rows = await MaterialInboundDetailDao.get_material_inbound_detail_list_by_inbound_id(
                db, int(query_object.message_id)
            )
            read_map = await MessageReadDao.get_message_read_map(db, user_id, 'material_inbound', [int(query_object.message_id)])
            return cls._build_material_inbound_message_item(
                inbound_row,
                read_map.get(int(query_object.message_id)),
                detail_rows[0] if detail_rows else None,
            )
        if query_object.message_source == 'bom_pending_purchase':
            bom_row = await BomService.get_bom_detail_services(db, int(query_object.message_id))
            if not bom_row:
                return cls._empty_message(query_object.message_source, query_object.message_id, 'business')
            read_map = await MessageReadDao.get_message_read_map(db, user_id, 'bom_pending_purchase', [int(query_object.message_id)])
            return cls._build_bom_pending_purchase_message_item(bom_row, read_map.get(int(query_object.message_id)))
        return cls._empty_message(query_object.message_source, query_object.message_id)

    @classmethod
    async def mark_message_read_services(
        cls, db: AsyncSession, payload: MessageCenterDetailQueryModel, current_user: CurrentUserModel
    ) -> None:
        user_id = int(current_user.user.user_id)
        if payload.message_source == 'notice':
            await NoticeReadDao.mark_notice_read(db, user_id, int(payload.message_id))
            await db.commit()
            return
        if payload.message_source in {'purchase_request', 'purchase_order', 'material_inbound', 'bom_pending_purchase'}:
            await MessageReadDao.mark_message_read(db, user_id, payload.message_source, int(payload.message_id))
            await db.commit()
            return
        await db.commit()

    @classmethod
    async def mark_all_messages_read_services(cls, db: AsyncSession, current_user: CurrentUserModel) -> None:
        user_id = int(current_user.user.user_id)
        notices = await NoticeDao.get_notice_list(
            db,
            NoticePageQueryModel.model_validate(
                {
                    'pageNum': 1,
                    'pageSize': 9999,
                    'status': '0',
                }
            ),
            is_page=False,
        )
        notice_ids = [int(item.get('noticeId')) for item in notices if item.get('noticeId') not in (None, '')]
        for notice_id in notice_ids:
            await NoticeReadDao.mark_notice_read(db, user_id, int(notice_id))

        mark_all_query = MessageCenterPageQueryModel.model_validate(
            {
                'pageNum': 1,
                'pageSize': 9999,
                'readStatus': 'all',
            }
        )
        business_messages = await cls._get_business_messages(db, mark_all_query, current_user)
        for item in business_messages:
            if item.supports_read is False:
                continue
            await MessageReadDao.mark_message_read(db, user_id, item.message_source, int(item.message_id))
        await db.commit()

    @classmethod
    async def _get_notice_messages(
        cls, db: AsyncSession, query_object: MessageCenterPageQueryModel, current_user: CurrentUserModel
    ) -> list[MessageCenterItemModel]:
        notice_query = NoticePageQueryModel.model_validate(
            {
                'pageNum': 1,
                'pageSize': 9999,
                'noticeTitle': query_object.keyword,
                'status': '0',
                'noticeType': '2' if query_object.message_type == 'announcement' else None,
            }
        )
        notice_rows = await NoticeDao.get_notice_list(db, notice_query, is_page=False)
        notice_ids = [int(item.get('noticeId')) for item in notice_rows if item.get('noticeId') not in (None, '')]
        read_map = await NoticeReadDao.get_notice_read_map(db, int(current_user.user.user_id), notice_ids)

        result = []
        for item in notice_rows:
            notice = SysNotice(**{
                'notice_id': item.get('noticeId'),
                'notice_title': item.get('noticeTitle'),
                'notice_type': item.get('noticeType'),
                'notice_content': item.get('noticeContent'),
                'status': item.get('status'),
                'create_by': item.get('createBy'),
                'create_time': item.get('createTime'),
                'update_by': item.get('updateBy'),
                'update_time': item.get('updateTime'),
                'remark': item.get('remark'),
            })
            message_item = cls._build_notice_message_item(notice, read_map.get(int(item.get('noticeId'))))
            if query_object.message_type and query_object.message_type != 'all' and message_item.message_type != query_object.message_type:
                continue
            if query_object.read_status == 'read' and not message_item.read_flag:
                continue
            if query_object.read_status == 'unread' and message_item.read_flag:
                continue
            result.append(message_item)
        return result

    @classmethod
    async def _get_todo_messages(
        cls, db: AsyncSession, query_object: MessageCenterPageQueryModel, current_user: CurrentUserModel
    ) -> list[MessageCenterItemModel]:
        if query_object.message_type and query_object.message_type not in {'approval', 'all'}:
            return []
        if query_object.read_status == 'read':
            return []

        stmt = (
            select(TodoTask)
            .where(
                TodoTask.assignee_id == int(current_user.user.user_id),
                TodoTask.is_deleted == 0,
                TodoTask.status == 'pending',
            )
            .order_by(TodoTask.created_at.desc())
        )
        if query_object.keyword:
            keyword = f'%{query_object.keyword}%'
            stmt = stmt.where(
                or_(
                    TodoTask.title.like(keyword),
                    TodoTask.business_no.like(keyword),
                    TodoTask.node_name.like(keyword),
                )
            )

        todo_rows = (await db.execute(stmt)).scalars().all()
        return [cls._build_todo_message_item(item) for item in todo_rows]

    @classmethod
    async def _get_business_messages(
        cls, db: AsyncSession, query_object: MessageCenterPageQueryModel, current_user: CurrentUserModel
    ) -> list[MessageCenterItemModel]:
        result: list[MessageCenterItemModel] = []
        if cls._has_permission(current_user, 'purchase:request:list') and (
            not query_object.message_type or query_object.message_type in {'all', 'approval'}
        ):
            result.extend(await cls._get_purchase_request_messages(db, query_object, current_user))
        if cls._has_permission(current_user, 'purchase:order:list') and (
            not query_object.message_type or query_object.message_type in {'all', 'business'}
        ):
            result.extend(await cls._get_purchase_order_messages(db, query_object, current_user))
        if cls._has_permission(current_user, 'warehouse:inbound:list') and (
            not query_object.message_type or query_object.message_type in {'all', 'business'}
        ):
            result.extend(await cls._get_material_inbound_messages(db, query_object, current_user))
        if cls._has_permission(current_user, 'system:bom:list') and (
            not query_object.message_type or query_object.message_type in {'all', 'business'}
        ):
            result.extend(await cls._get_bom_pending_purchase_messages(db, query_object, current_user))
        return result

    @classmethod
    async def _get_purchase_request_messages(
        cls, db: AsyncSession, query_object: MessageCenterPageQueryModel, current_user: CurrentUserModel
    ) -> list[MessageCenterItemModel]:
        request_rows = await PurchaseRequestDao.get_purchase_request_list(
            db,
            PurchaseRequestPageQueryModel.model_validate(
                {
                    'pageNum': 1,
                    'pageSize': 9999,
                    'status': 0,
                }
            ),
            is_page=False,
        )
        filtered_rows = [item for item in request_rows if cls._match_purchase_request_keyword(item, query_object.keyword)]
        request_ids = [int(item.get('id')) for item in filtered_rows if item.get('id') not in (None, '')]
        read_map = await MessageReadDao.get_message_read_map(
            db, int(current_user.user.user_id), 'purchase_request', request_ids
        )

        result = []
        for item in filtered_rows:
            message_item = cls._build_purchase_request_message_item(item, read_map.get(int(item.get('id'))))
            if query_object.read_status == 'read' and not message_item.read_flag:
                continue
            if query_object.read_status == 'unread' and message_item.read_flag:
                continue
            result.append(message_item)
        return result

    @classmethod
    async def _get_bom_pending_purchase_messages(
        cls, db: AsyncSession, query_object: MessageCenterPageQueryModel, current_user: CurrentUserModel
    ) -> list[MessageCenterItemModel]:
        bom_rows = await BomService.get_bom_pending_purchase_report_services(db, BomReportQueryModel())
        filtered_rows = [item for item in bom_rows if cls._match_bom_keyword(item, query_object.keyword)]
        bom_ids = [int(item.get('id')) for item in filtered_rows if item.get('id') not in (None, '')]
        read_map = await MessageReadDao.get_message_read_map(
            db, int(current_user.user.user_id), 'bom_pending_purchase', bom_ids
        )

        result = []
        for item in filtered_rows:
            message_item = cls._build_bom_pending_purchase_message_item(item, read_map.get(int(item.get('id'))))
            if query_object.read_status == 'read' and not message_item.read_flag:
                continue
            if query_object.read_status == 'unread' and message_item.read_flag:
                continue
            result.append(message_item)
        return result

    @classmethod
    async def _get_purchase_order_messages(
        cls, db: AsyncSession, query_object: MessageCenterPageQueryModel, current_user: CurrentUserModel
    ) -> list[MessageCenterItemModel]:
        order_rows = await PurchaseOrderDao.get_purchase_order_list(
            db,
            PurchaseOrderPageQueryModel.model_validate(
                {
                    'pageNum': 1,
                    'pageSize': 9999,
                    'status': 0,
                }
            ),
            is_page=False,
        )
        filtered_rows = [item for item in order_rows if cls._match_purchase_order_keyword(item, query_object.keyword)]
        order_ids = [int(item.get('id')) for item in filtered_rows if item.get('id') not in (None, '')]
        read_map = await MessageReadDao.get_message_read_map(
            db, int(current_user.user.user_id), 'purchase_order', order_ids
        )

        result = []
        for item in filtered_rows:
            message_item = cls._build_purchase_order_message_item(item, read_map.get(int(item.get('id'))))
            if query_object.read_status == 'read' and not message_item.read_flag:
                continue
            if query_object.read_status == 'unread' and message_item.read_flag:
                continue
            result.append(message_item)
        return result

    @classmethod
    async def _get_material_inbound_messages(
        cls, db: AsyncSession, query_object: MessageCenterPageQueryModel, current_user: CurrentUserModel
    ) -> list[MessageCenterItemModel]:
        inbound_rows = await MaterialInboundDao.get_material_inbound_list(
            db,
            MaterialInboundPageQueryModel.model_validate(
                {
                    'pageNum': 1,
                    'pageSize': 9999,
                    'status': 0,
                }
            ),
            is_page=False,
        )
        filtered_rows = [item for item in inbound_rows if cls._match_material_inbound_keyword(item, query_object.keyword)]
        inbound_ids = []
        normalized_rows = []
        for item in filtered_rows:
            normalized = cls._normalize_inbound_row(item)
            normalized_rows.append(normalized)
            if normalized.get('id') not in (None, ''):
                inbound_ids.append(int(normalized.get('id')))
        read_map = await MessageReadDao.get_message_read_map(
            db, int(current_user.user.user_id), 'material_inbound', inbound_ids
        )

        result = []
        for item in normalized_rows:
            message_item = cls._build_material_inbound_message_item(item, read_map.get(int(item.get('id'))))
            if query_object.read_status == 'read' and not message_item.read_flag:
                continue
            if query_object.read_status == 'unread' and message_item.read_flag:
                continue
            result.append(message_item)
        return result

    @classmethod
    def _build_notice_message_item(cls, notice: SysNotice, read_record) -> MessageCenterItemModel:
        remark_text = notice.remark or ''
        remark_meta = cls._parse_notice_meta(remark_text)
        content_text = cls._decode_notice_content(notice.notice_content)
        message_type = cls._resolve_message_type(notice.notice_type, notice.notice_title, content_text, remark_meta)
        return MessageCenterItemModel(
            messageSource='notice',
            messageId=int(notice.notice_id),
            title=notice.notice_title or '未命名消息',
            content=content_text,
            contentPreview=cls._build_content_preview(content_text),
            messageType=message_type,
            messageTypeLabel=cls._message_type_label(message_type),
            noticeType=str(notice.notice_type or ''),
            businessType=remark_meta.get('businessType'),
            businessNo=remark_meta.get('businessNo') or cls._guess_business_no(notice.notice_title, content_text),
            routePath=remark_meta.get('routePath'),
            routeQuery=remark_meta.get('routeQuery'),
            actionLabel=remark_meta.get('actionLabel') or ('去处理' if remark_meta.get('routePath') else '查看详情'),
            supportsRead=True,
            readFlag=bool(read_record),
            readTime=getattr(read_record, 'read_time', None),
            createBy=notice.create_by,
            createTime=notice.create_time,
            status=str(notice.status or ''),
            remark=remark_text,
        )

    @classmethod
    def _build_todo_message_item(cls, todo: TodoTask) -> MessageCenterItemModel:
        route_path, route_query = cls._todo_route(todo)
        title = todo.title or f'{cls._message_type_label("approval")}待处理'
        content = f'审批节点：{todo.node_name or "-"}；业务单号：{todo.business_no or "-"}；请尽快处理当前待办。'
        return MessageCenterItemModel(
            messageSource='todo',
            messageId=int(todo.id),
            title=title,
            content=content,
            contentPreview=content,
            messageType='approval',
            messageTypeLabel=cls._message_type_label('approval'),
            businessType=todo.business_type,
            businessNo=todo.business_no,
            routePath=route_path,
            routeQuery=route_query,
            actionLabel='去审批',
            supportsRead=False,
            readFlag=False,
            createBy=todo.assignee_name,
            createTime=todo.created_at,
            status=str(todo.status or ''),
            remark=f'待办节点：{todo.node_name or "-"}',
        )

    @classmethod
    def _build_purchase_request_message_item(
        cls, row: dict, read_record, detail_row=None
    ) -> MessageCenterItemModel:
        request_id = int(row.get('id') or 0)
        request_no = row.get('requestNo') or row.get('request_no')
        request_type = int(row.get('requestType') or row.get('request_type') or 0)
        applicant_name = row.get('applicantName') or row.get('applicant_name') or row.get('createBy') or '系统'
        expected_date = cls._format_datetime(row.get('expectedDate') or row.get('expected_date'))
        mold_no = getattr(detail_row, 'mold_no', None) or row.get('moldNo') or row.get('mold_no')
        material_no = getattr(detail_row, 'material_no', None) or row.get('materialNo') or row.get('material_no')
        material_name = getattr(detail_row, 'material_name', None)
        content = (
            f'采购申请待审批：申请人 {applicant_name}；来源 {"BOM驱动" if request_type == 1 else "手动申请"}；'
            f'模具 {mold_no or "-"}；物料 {material_name or material_no or "-"}；期望到货 {expected_date or "-"}。'
        )
        return MessageCenterItemModel(
            messageSource='purchase_request',
            messageId=request_id,
            title=f'{request_no or "采购申请"} / {row.get("title") or "待审批采购申请"}',
            content=content,
            contentPreview=cls._build_content_preview(content),
            messageType='approval',
            messageTypeLabel=cls._message_type_label('approval'),
            businessType='purchase_request',
            businessNo=request_no,
            routePath='/purchase/request',
            routeQuery=cls._clean_route_query({
                'status': '0',
                'requestNo': request_no or None,
                't': str(int(datetime.now().timestamp() * 1000)),
            }),
            actionLabel='查看申请',
            supportsRead=True,
            readFlag=bool(read_record),
            readTime=getattr(read_record, 'read_time', None),
            createBy=applicant_name,
            createTime=row.get('createdAt') or row.get('created_at'),
            status=str(row.get('status') or ''),
            remark=row.get('remark'),
        )

    @classmethod
    def _build_bom_pending_purchase_message_item(cls, row: dict, read_record) -> MessageCenterItemModel:
        bom_id = int(row.get('id') or 0)
        bom_no = row.get('bomNo') or row.get('bom_no')
        mold_id = row.get('moldId') or row.get('mold_id')
        mold_name = row.get('moldName') or row.get('mold_name')
        material_no = row.get('materialNo') or row.get('material_no')
        material_name = row.get('materialName') or row.get('material_name')
        purchase_status = row.get('purchaseStatus') or row.get('purchase_status') or '待采购'
        shortage_quantity = row.get('pendingPurchaseQuantity') or row.get('shortageQuantity') or row.get('shortage_quantity') or 0
        content = (
            f'BOM待采购提醒：模具 {mold_name or "-"}；物料 {material_name or material_no or "-"}；'
            f'当前缺料 {shortage_quantity}；采购状态 {purchase_status}。'
        )
        return MessageCenterItemModel(
            messageSource='bom_pending_purchase',
            messageId=bom_id,
            title=f'{bom_no or "BOM"} / {material_name or material_no or "待采购物料"}',
            content=content,
            contentPreview=cls._build_content_preview(content),
            messageType='business',
            messageTypeLabel=cls._message_type_label('business'),
            businessType='bom',
            businessNo=bom_no,
            routePath='/system/bom',
            routeQuery=cls._clean_route_query({
                'activeTab': 'pendingPurchase',
                'moldId': str(mold_id) if mold_id not in (None, '') else None,
                'materialNo': material_no or None,
                'shortageScope': 'shortage',
                't': str(int(datetime.now().timestamp() * 1000)),
            }),
            actionLabel='查看待采购',
            supportsRead=True,
            readFlag=bool(read_record),
            readTime=getattr(read_record, 'read_time', None),
            createBy='系统',
            createTime=row.get('updatedAt') or row.get('updated_at') or row.get('createdAt') or row.get('created_at'),
            status=purchase_status,
            remark=row.get('remark'),
        )

    @classmethod
    def _build_purchase_order_message_item(
        cls, row: dict, read_record, detail_row=None
    ) -> MessageCenterItemModel:
        order_id = int(row.get('id') or 0)
        order_no = row.get('orderNo') or row.get('order_no')
        partner_name = row.get('partnerName') or row.get('partner_name')
        mold_no = getattr(detail_row, 'mold_no', None) or row.get('moldNo') or row.get('mold_no')
        material_no = getattr(detail_row, 'material_no', None)
        material_name = getattr(detail_row, 'material_name', None)
        expected_date = cls._format_datetime(row.get('expectedDate') or row.get('expected_date'))
        content = (
            f'采购订单待确认：供应商 {partner_name or "-"}；来源模具 {mold_no or "-"}；'
            f'物料 {material_name or material_no or "-"}；预计到货 {expected_date or "-"}。'
        )
        return MessageCenterItemModel(
            messageSource='purchase_order',
            messageId=order_id,
            title=f'{order_no or "采购订单"} / {partner_name or "待确认订单"}',
            content=content,
            contentPreview=cls._build_content_preview(content),
            messageType='business',
            messageTypeLabel=cls._message_type_label('business'),
            businessType='purchase_order',
            businessNo=order_no,
            routePath='/purchase/order',
            routeQuery=cls._clean_route_query({
                'orderId': str(order_id) if order_id else None,
                'autoOpen': '1',
                't': str(int(datetime.now().timestamp() * 1000)),
            }),
            actionLabel='确认订单',
            supportsRead=True,
            readFlag=bool(read_record),
            readTime=getattr(read_record, 'read_time', None),
            createBy=row.get('buyerName') or row.get('buyer_name') or row.get('createBy') or '系统',
            createTime=row.get('createdAt') or row.get('created_at'),
            status=str(row.get('status') or ''),
            remark=row.get('remark'),
        )

    @classmethod
    def _build_material_inbound_message_item(
        cls, row: dict, read_record, detail_row=None
    ) -> MessageCenterItemModel:
        inbound_id = int(row.get('id') or 0)
        inbound_no = row.get('inboundNo') or row.get('inbound_no')
        order_id = row.get('orderId') or row.get('order_id')
        order_no = row.get('orderNo') or row.get('order_no')
        partner_name = row.get('partnerName') or row.get('partner_name')
        warehouse = row.get('warehouse')
        inspect_result = int(row.get('inspectResult') or row.get('inspect_result') or 0)
        mold_no = getattr(detail_row, 'mold_no', None)
        material_no = getattr(detail_row, 'material_no', None)
        material_name = getattr(detail_row, 'material_name', None)
        content = (
            f'物料入库待处理：采购订单 {order_no or "-"}；供应商 {partner_name or "-"}；'
            f'模具 {mold_no or "-"}；物料 {material_name or material_no or "-"}；'
            f'当前状态 {cls._material_inbound_inspect_label(inspect_result)}，仓库 {warehouse or "-"}。'
        )
        return MessageCenterItemModel(
            messageSource='material_inbound',
            messageId=inbound_id,
            title=f'{inbound_no or "入库单"} / {order_no or partner_name or "待确认入库"}',
            content=content,
            contentPreview=cls._build_content_preview(content),
            messageType='business',
            messageTypeLabel=cls._message_type_label('business'),
            businessType='material_inbound',
            businessNo=inbound_no,
            routePath='/warehouse/inbound',
            routeQuery=cls._clean_route_query({
                'inboundId': str(inbound_id) if inbound_id else None,
                'orderId': str(order_id) if order_id not in (None, '') else None,
                'autoOpen': '1',
                't': str(int(datetime.now().timestamp() * 1000)),
            }),
            actionLabel='处理入库',
            supportsRead=True,
            readFlag=bool(read_record),
            readTime=getattr(read_record, 'read_time', None),
            createBy=row.get('inspectorName') or row.get('inspector_name') or row.get('createBy') or '系统',
            createTime=row.get('createdAt') or row.get('created_at'),
            status=str(row.get('status') or ''),
            remark=row.get('remark'),
        )

    @classmethod
    def _todo_route(cls, todo: TodoTask) -> tuple[str, dict]:
        return (
            '/workbench/todo',
            {
                'taskScope': 'workflow',
                'businessType': todo.business_type,
                't': str(int(datetime.now().timestamp() * 1000)),
            },
        )

    @classmethod
    def _decode_notice_content(cls, value) -> str:
        if value is None:
            return ''
        if isinstance(value, bytes):
            return value.decode('utf-8', errors='ignore')
        return str(value)

    @classmethod
    def _build_content_preview(cls, content: str) -> str:
        return re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', content or '')).strip()[:120]

    @classmethod
    def _parse_notice_meta(cls, remark: str) -> dict:
        text = str(remark or '').strip()
        if not text or not text.startswith('{'):
            return {}
        try:
            meta = json.loads(text)
            return meta if isinstance(meta, dict) else {}
        except json.JSONDecodeError:
            return {}

    @classmethod
    def _resolve_message_type(cls, notice_type, title: str | None, content: str | None, meta: dict) -> str:
        if meta.get('messageType'):
            return str(meta['messageType'])
        merged = f'{title or ""} {content or ""}'
        if str(notice_type) == '2':
            return 'announcement'
        if '审批' in merged:
            return 'approval'
        if any(token in merged for token in ['整修', '异常', '退回', '验收']):
            return 'abnormal'
        if any(token in merged for token in ['采购', '入库', '项目', '工单', 'BOM', '模具']):
            return 'business'
        return 'system'

    @classmethod
    def _message_type_label(cls, value: str) -> str:
        return {
            'approval': '审批消息',
            'abnormal': '异常通知',
            'business': '业务提醒',
            'announcement': '系统公告',
            'system': '系统通知',
        }.get(value, '系统通知')

    @classmethod
    def _guess_business_no(cls, title: str | None, content: str | None) -> str | None:
        merged = f'{title or ""} {content or ""}'
        for pattern in [r'(RP\d{17})', r'([A-Z]{2,5}\d{6,})']:
            match = re.search(pattern, merged)
            if match:
                return match.group(1)
        return None

    @classmethod
    def _empty_message(
        cls, message_source: str, message_id: int, message_type: str = 'system', supports_read: bool = True
    ) -> MessageCenterItemModel:
        return MessageCenterItemModel(
            messageSource=message_source,
            messageId=message_id,
            title='消息不存在',
            messageType=message_type,
            messageTypeLabel=cls._message_type_label(message_type),
            supportsRead=supports_read,
        )

    @classmethod
    def _has_permission(cls, current_user: CurrentUserModel, permission: str) -> bool:
        permissions = {str(item) for item in (current_user.permissions or [])}
        return '*:*:*' in permissions or permission in permissions

    @classmethod
    def _match_purchase_request_keyword(cls, row: dict, keyword: str | None) -> bool:
        if not keyword:
            return True
        merged = ' '.join(
            [
                str(row.get('requestNo') or row.get('request_no') or ''),
                str(row.get('title') or ''),
                str(row.get('applicantName') or row.get('applicant_name') or ''),
                str(row.get('moldNo') or row.get('mold_no') or ''),
                str(row.get('materialNo') or row.get('material_no') or ''),
                str(row.get('remark') or ''),
            ]
        )
        return keyword.lower() in merged.lower()

    @classmethod
    def _match_bom_keyword(cls, row: dict, keyword: str | None) -> bool:
        if not keyword:
            return True
        merged = ' '.join(
            [
                str(row.get('bomNo') or row.get('bom_no') or ''),
                str(row.get('moldName') or row.get('mold_name') or ''),
                str(row.get('materialNo') or row.get('material_no') or ''),
                str(row.get('materialName') or row.get('material_name') or ''),
                str(row.get('purchaseStatus') or row.get('purchase_status') or ''),
            ]
        )
        return keyword.lower() in merged.lower()

    @classmethod
    def _match_purchase_order_keyword(cls, row: dict, keyword: str | None) -> bool:
        if not keyword:
            return True
        merged = ' '.join(
            [
                str(row.get('orderNo') or row.get('order_no') or ''),
                str(row.get('requestNo') or row.get('request_no') or ''),
                str(row.get('partnerName') or row.get('partner_name') or ''),
                str(row.get('moldNo') or row.get('mold_no') or ''),
                str(row.get('remark') or ''),
            ]
        )
        return keyword.lower() in merged.lower()

    @classmethod
    def _match_material_inbound_keyword(cls, row: dict, keyword: str | None) -> bool:
        if not keyword:
            return True
        normalized = cls._normalize_inbound_row(row)
        merged = ' '.join(
            [
                str(normalized.get('inboundNo') or ''),
                str(normalized.get('orderNo') or ''),
                str(normalized.get('partnerName') or ''),
                str(normalized.get('warehouse') or ''),
                str(normalized.get('remark') or ''),
            ]
        )
        return keyword.lower() in merged.lower()

    @classmethod
    def _format_datetime(cls, value) -> str | None:
        if value in (None, ''):
            return None
        if isinstance(value, datetime):
            return value.strftime('%Y-%m-%d %H:%M')
        return str(value)

    @classmethod
    def _clean_route_query(cls, query: dict) -> dict:
        return {key: value for key, value in query.items() if value not in (None, '')}

    @classmethod
    def _normalize_inbound_row(cls, row) -> dict:
        return {
            'id': getattr(row, 'id', None) if not isinstance(row, dict) else row.get('id'),
            'inboundNo': getattr(row, 'inbound_no', None) if not isinstance(row, dict) else (row.get('inboundNo') or row.get('inbound_no')),
            'orderId': getattr(row, 'order_id', None) if not isinstance(row, dict) else (row.get('orderId') or row.get('order_id')),
            'orderNo': getattr(row, 'order_no', None) if not isinstance(row, dict) else (row.get('orderNo') or row.get('order_no')),
            'partnerName': getattr(row, 'partner_name', None) if not isinstance(row, dict) else (row.get('partnerName') or row.get('partner_name')),
            'warehouse': getattr(row, 'warehouse', None) if not isinstance(row, dict) else row.get('warehouse'),
            'inspectResult': getattr(row, 'inspect_result', None) if not isinstance(row, dict) else (row.get('inspectResult') or row.get('inspect_result')),
            'status': getattr(row, 'status', None) if not isinstance(row, dict) else row.get('status'),
            'remark': getattr(row, 'remark', None) if not isinstance(row, dict) else row.get('remark'),
            'createdAt': getattr(row, 'created_at', None) if not isinstance(row, dict) else (row.get('createdAt') or row.get('created_at')),
            'updatedAt': getattr(row, 'updated_at', None) if not isinstance(row, dict) else (row.get('updatedAt') or row.get('updated_at')),
            'createBy': getattr(row, 'created_by', None) if not isinstance(row, dict) else (row.get('createBy') or row.get('created_by')),
            'inspectorName': getattr(row, 'inspector_name', None) if not isinstance(row, dict) else (row.get('inspectorName') or row.get('inspector_name')),
        }

    @classmethod
    def _material_inbound_inspect_label(cls, value: int) -> str:
        return {
            0: '待检验',
            1: '待确认入库',
            2: '检验不合格',
        }.get(int(value or 0), '待处理')
