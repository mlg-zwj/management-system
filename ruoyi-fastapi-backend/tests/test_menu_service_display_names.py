import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))
from module_admin.utils.menu_display_name import get_display_menu_name, normalize_menu_display_names


class MenuServiceDisplayNamesTestCase(unittest.TestCase):
    def test_role_menu_tree_renames_workflow_message_nodes(self):
        nodes = [
            SimpleNamespace(
                menu_id=1,
                parent_id=0,
                menu_name='审批管理',
                route_name='Workflow',
                path='workflow',
                component=None,
                perms='',
            ),
            SimpleNamespace(
                menu_id=2,
                parent_id=1,
                menu_name='审批消息',
                route_name='ApprovalMessage',
                path='approvalMessage',
                component='message/index',
                perms='system:message:list',
            ),
        ]

        labels = [get_display_menu_name(item) for item in nodes]

        self.assertEqual(labels, ['消息管理', '消息中心'])

    def test_menu_list_display_name_normalization(self):
        rows = [
            {'menuName': '审批管理', 'routeName': 'Workflow', 'path': 'workflow'},
            {
                'menuName': '审批消息',
                'routeName': 'ApprovalMessage',
                'path': 'approvalMessage',
                'component': 'message/index',
                'perms': 'system:message:list',
            },
        ]

        normalize_menu_display_names(rows)

        self.assertEqual(rows[0]['menuName'], '消息管理')
        self.assertEqual(rows[1]['menuName'], '消息中心')


if __name__ == '__main__':
    unittest.main()
