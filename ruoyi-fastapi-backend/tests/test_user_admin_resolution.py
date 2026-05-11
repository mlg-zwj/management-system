import sys
import unittest
from pathlib import Path


BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))


from module_admin.entity.vo.user_vo import UserInfoModel


class UserAdminResolutionTestCase(unittest.TestCase):
    def test_super_admin_role_marks_non_root_user_as_admin(self):
        user = UserInfoModel(
            user_id=99,
            user_name='manager99',
            nick_name='审批管理员',
            roleIds='1,7',
        )

        self.assertTrue(user.admin)

    def test_admin_role_key_marks_non_root_user_as_admin(self):
        user = UserInfoModel(
            user_id=99,
            user_name='manager99',
            nick_name='审批管理员',
            roleIds='7',
            role=[{'roleId': 7, 'roleKey': 'admin', 'roleName': '超级管理员'}],
        )

        self.assertTrue(user.admin)


if __name__ == '__main__':
    unittest.main()
