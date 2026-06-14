import sys
import types
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from sqlalchemy.orm import DeclarativeBase

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))
sys.argv = [sys.argv[0]]


class _TestBase(DeclarativeBase):
    pass


def _stub_module(name: str, **attrs):
    module = types.ModuleType(name)
    for key, value in attrs.items():
        setattr(module, key, value)
    sys.modules[name] = module


_stub_module('config.database', Base=_TestBase)
_stub_module(
    'utils.common_util',
    CamelCaseUtil=types.SimpleNamespace(transform_result=lambda value: value),
    SnakeCaseUtil=types.SimpleNamespace(transform_result=lambda value: value),
    SqlalchemyUtil=types.SimpleNamespace(get_server_default_null=lambda *args, **kwargs: None),
    bytes2human=lambda value: value,
)
_stub_module('module_admin.dao.message_read_dao', MessageReadDao=type('MessageReadDao', (), {}))
_stub_module('module_admin.dao.material_inbound_dao', MaterialInboundDao=type('MaterialInboundDao', (), {}))
_stub_module('module_admin.dao.notice_dao', NoticeDao=type('NoticeDao', (), {}))
_stub_module('module_admin.dao.notice_read_dao', NoticeReadDao=type('NoticeReadDao', (), {}))
_stub_module('module_admin.dao.purchase_request_dao', PurchaseRequestDao=type('PurchaseRequestDao', (), {}))
_stub_module('module_admin.entity.do.notice_do', SysNotice=type('SysNotice', (), {}))
_stub_module('module_admin.entity.do.workflow_do', TodoTask=type('TodoTask', (), {}))
_stub_module('module_admin.entity.vo.notice_vo', NoticeModel=type('NoticeModel', (), {}))
_stub_module('module_admin.entity.vo.user_vo', CurrentUserModel=type('CurrentUserModel', (), {}))

from module_admin.service.message_center_service import MessageCenterService


class MessageCenterServiceTestCase(unittest.TestCase):
    def test_build_todo_item_sends_purchase_request_to_purchase_approval(self):
        todo = SimpleNamespace(
            id=101,
            business_type='purchase_request',
            business_id=18,
            business_no='PR18',
            title='采购申请审批',
            assignee_name='采购经理',
            created_at=None,
            status='pending',
            node_name='审批确认',
        )

        item = MessageCenterService._build_todo_item(todo)

        self.assertEqual(item.route_path, '/purchase/approval')
        self.assertEqual(item.route_query['requestId'], '18')
        self.assertEqual(item.route_query['requestNo'], 'PR18')
        self.assertEqual(item.route_query['from'], 'approvalManage')
        self.assertEqual(item.action_label, '进入采购审批')

    def test_build_notice_item_sends_purchase_request_notice_to_purchase_approval(self):
        notice = SimpleNamespace(
            notice_id=201,
            notice_title='采购申请发起-PR21',
            notice_content='采购申请 PR21'.encode('utf-8'),
            notice_type='1',
            create_by='系统',
            create_time=None,
            status='0',
            remark='[MSG_META]{"bt":"purchase_request","bi":21,"bn":"PR21","mt":"approval"}',
        )
        item = MessageCenterService._build_notice_item(notice, None)

        self.assertEqual(item.route_path, '/purchase/approval')
        self.assertEqual(item.route_query['requestId'], '21')
        self.assertEqual(item.route_query['requestNo'], 'PR21')
        self.assertEqual(item.route_query['from'], 'approvalManage')
        self.assertEqual(item.action_label, '查看审批')

    def test_build_notice_item_sends_supplier_delivery_to_arrival_confirm(self):
        notice = SimpleNamespace(
            notice_id=301,
            notice_title='供应商发货-PSD202606100001',
            notice_content='供应商已提交发货单'.encode('utf-8'),
            notice_type='1',
            create_by='供应商A',
            create_time=None,
            status='0',
            remark='[MSG_META]{"bt":"purchase_supplier_delivery","bi":33,"bn":"PSD202606100001","mt":"business"}',
        )

        item = MessageCenterService._build_notice_item(notice, None)

        self.assertEqual(item.module_name, '供应商发货')
        self.assertEqual(item.route_path, '/purchase/arrival-confirm/index')
        self.assertEqual(item.route_query['deliveryId'], '33')
        self.assertEqual(item.route_query['autoOpen'], '1')
        self.assertEqual(item.action_label, '确认到货')


    def test_targeted_notice_visibility_uses_recipient_user_ids(self):
        notice = SimpleNamespace(remark='[MSG_META]{"ru":[10009,10010]}')

        self.assertTrue(MessageCenterService._is_notice_visible_to_user(notice, 10009))
        self.assertFalse(MessageCenterService._is_notice_visible_to_user(notice, 10011))

    def test_build_notice_item_uses_explicit_route_metadata(self):
        notice = SimpleNamespace(
            notice_id=301,
            notice_title='工序委外已回厂',
            notice_content='是否需要排产？'.encode('utf-8'),
            notice_type='1',
            create_by='system',
            create_time=None,
            status='0',
            remark=(
                '[MSG_META]{"bt":"outsource_operation_return","bi":9,"bn":"WO1",'
                '"mt":"business","rp":"/scheduling/planning/order",'
                '"rq":{"order":"WO1","part":"P1","autoRun":"1"}}'
            ),
        )

        item = MessageCenterService._build_notice_item(notice, None)

        self.assertEqual(item.route_path, '/scheduling/planning/order')
        self.assertEqual(item.route_query['order'], 'WO1')
        self.assertEqual(item.route_query['part'], 'P1')
        self.assertEqual(item.route_query['autoRun'], '1')
        self.assertEqual(item.action_label, '查看并排程')


class MessageCenterVisibilityTestCase(unittest.IsolatedAsyncioTestCase):
    async def test_legacy_purchase_request_notice_hidden_from_scheduling_user(self):
        notice = SimpleNamespace(remark='[MSG_META]{"bt":"purchase_request","bi":21,"bn":"PR21","mt":"approval"}')
        current_user = SimpleNamespace(
            roles=['scheduling_planner'],
            user=SimpleNamespace(user_id=9, role=[], admin=False),
        )

        purchase_request_dao = MessageCenterService._is_notice_visible_to_current_user.__globals__['PurchaseRequestDao']
        with patch.object(
            purchase_request_dao,
            'get_purchase_request_base_by_id',
            AsyncMock(return_value={'applicant_id': 3}),
            create=True,
        ):
            visible = await MessageCenterService._is_notice_visible_to_current_user(
                object(),
                notice,
                9,
                current_user,
            )

        self.assertFalse(visible)

    async def test_legacy_purchase_request_notice_visible_to_applicant_or_purchase_role(self):
        notice = SimpleNamespace(remark='[MSG_META]{"bt":"purchase_request","bi":21,"bn":"PR21","mt":"approval"}')
        applicant_user = SimpleNamespace(
            roles=['scheduling_planner'],
            user=SimpleNamespace(user_id=3, role=[], admin=False),
        )
        purchase_user = SimpleNamespace(
            roles=['purchase_user'],
            user=SimpleNamespace(user_id=9, role=[], admin=False),
        )

        purchase_request_dao = MessageCenterService._is_notice_visible_to_current_user.__globals__['PurchaseRequestDao']
        with patch.object(
            purchase_request_dao,
            'get_purchase_request_base_by_id',
            AsyncMock(return_value={'applicant_id': 3}),
            create=True,
        ):
            applicant_visible = await MessageCenterService._is_notice_visible_to_current_user(
                object(),
                notice,
                3,
                applicant_user,
            )
            purchase_visible = await MessageCenterService._is_notice_visible_to_current_user(
                object(),
                notice,
                9,
                purchase_user,
            )

        self.assertTrue(applicant_visible)
        self.assertTrue(purchase_visible)


if __name__ == '__main__':
    unittest.main()
