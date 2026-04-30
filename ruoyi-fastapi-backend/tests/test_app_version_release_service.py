import sys
import types
import unittest
from datetime import datetime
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


config_database_stub = types.ModuleType('config.database')
config_database_stub.Base = _TestBase
sys.modules['config.database'] = config_database_stub

common_util_stub = types.ModuleType('utils.common_util')
common_util_stub.CamelCaseUtil = types.SimpleNamespace(transform_result=lambda value: value)
common_util_stub.SnakeCaseUtil = types.SimpleNamespace(transform_result=lambda value: value)
common_util_stub.SqlalchemyUtil = types.SimpleNamespace(get_server_default_null=lambda *args, **kwargs: None)
sys.modules['utils.common_util'] = common_util_stub

loguru_stub = types.ModuleType('loguru')
loguru_stub.logger = types.SimpleNamespace(
    info=lambda *args, **kwargs: None,
    error=lambda *args, **kwargs: None,
    warning=lambda *args, **kwargs: None,
    debug=lambda *args, **kwargs: None,
    exception=lambda *args, **kwargs: None,
    add=lambda *args, **kwargs: None,
    remove=lambda *args, **kwargs: None,
)
sys.modules['loguru'] = loguru_stub

log_util_stub = types.ModuleType('utils.log_util')
log_util_stub.logger = loguru_stub.logger
sys.modules['utils.log_util'] = log_util_stub

pydantic_validation_stub = types.ModuleType('pydantic_validation_decorator')


def _passthrough_validator(*args, **kwargs):
    def decorator(func):
        return func

    return decorator


pydantic_validation_stub.NotBlank = _passthrough_validator
pydantic_validation_stub.Size = _passthrough_validator
sys.modules['pydantic_validation_decorator'] = pydantic_validation_stub

from exceptions.exception import ServiceException
from module_admin.dao.app_version_release_dao import AppVersionReleaseDao
from module_admin.entity.vo.app_version_release_vo import AppVersionCheckQueryModel
from module_admin.service.app_version_release_service import AppVersionReleaseService


class AppVersionReleaseServiceTestCase(unittest.IsolatedAsyncioTestCase):
    async def test_android_update_available(self):
        release = SimpleNamespace(
            app_code='mes-app',
            platform='android',
            version_name='1.2.3',
            version_code=10203,
            release_notes='修复若干问题',
            download_url='https://example.com/app/mes-app-1.2.3.apk',
            install_url=None,
            published_at=datetime(2026, 4, 29, 9, 30, 0),
        )

        with patch(
            'module_admin.service.app_version_release_service.AppVersionReleaseDao.get_latest_published_release',
            AsyncMock(return_value=release),
        ):
            result = await AppVersionReleaseService.check_version_services(
                SimpleNamespace(),
                AppVersionCheckQueryModel(appCode='mes-app', platform='android', currentVersionCode=10202),
            )

        self.assertTrue(result.has_update)
        self.assertEqual(result.version_code, 10203)
        self.assertEqual(result.version_name, '1.2.3')
        self.assertEqual(result.download_url, 'https://example.com/app/mes-app-1.2.3.apk')
        self.assertIsNone(result.install_url)

    async def test_android_already_latest(self):
        release = SimpleNamespace(
            app_code='mes-app',
            platform='android',
            version_name='1.2.3',
            version_code=10203,
            release_notes='修复若干问题',
            download_url='https://example.com/app/mes-app-1.2.3.apk',
            install_url=None,
            published_at=datetime(2026, 4, 29, 9, 30, 0),
        )

        with patch(
            'module_admin.service.app_version_release_service.AppVersionReleaseDao.get_latest_published_release',
            AsyncMock(return_value=release),
        ):
            result = await AppVersionReleaseService.check_version_services(
                SimpleNamespace(),
                AppVersionCheckQueryModel(appCode='mes-app', platform='android', currentVersionCode=10203),
            )

        self.assertFalse(result.has_update)

    async def test_ios_update_available_uses_install_url(self):
        release = SimpleNamespace(
            app_code='mes-app',
            platform='ios',
            version_name='1.2.3',
            version_code=10203,
            release_notes='修复若干问题',
            download_url='https://example.com/app/mes-app-1.2.3.ipa',
            install_url='itms-services://?action=download-manifest&url=https://example.com/app/mes-app-1.2.3.plist',
            published_at=datetime(2026, 4, 29, 9, 30, 0),
        )

        with patch(
            'module_admin.service.app_version_release_service.AppVersionReleaseDao.get_latest_published_release',
            AsyncMock(return_value=release),
        ):
            result = await AppVersionReleaseService.check_version_services(
                SimpleNamespace(),
                AppVersionCheckQueryModel(appCode='mes-app', platform='ios', currentVersionCode=10200),
            )

        self.assertTrue(result.has_update)
        self.assertIn('itms-services://', result.install_url)

    async def test_no_published_release_returns_empty_payload(self):
        with patch(
            'module_admin.service.app_version_release_service.AppVersionReleaseDao.get_latest_published_release',
            AsyncMock(return_value=None),
        ), patch(
            'module_admin.service.app_version_release_service.AppVersionReleaseDao.get_latest_published_release_by_platform',
            AsyncMock(return_value=None),
        ):
            result = await AppVersionReleaseService.check_version_services(
                SimpleNamespace(),
                AppVersionCheckQueryModel(appCode='mes-app', platform='android', currentVersionCode=10000),
            )

        self.assertFalse(result.has_update)
        self.assertIsNone(result.version_code)
        self.assertIsNone(result.version_name)
        self.assertIsNone(result.download_url)
        self.assertIsNone(result.install_url)

    async def test_falls_back_to_platform_release_when_app_code_has_no_match(self):
        release = SimpleNamespace(
            app_code='mes-app',
            platform='android',
            version_name='1.0.2',
            version_code=10101,
            release_notes='修复若干问题',
            download_url='/app/android/__UNI__502F1B1__20260426095437.apk',
            install_url=None,
            published_at=datetime(2026, 4, 29, 13, 4, 48),
        )

        with patch(
            'module_admin.service.app_version_release_service.AppVersionReleaseDao.get_latest_published_release',
            AsyncMock(return_value=None),
        ), patch(
            'module_admin.service.app_version_release_service.AppVersionReleaseDao.get_latest_published_release_by_platform',
            AsyncMock(return_value=release),
        ):
            result = await AppVersionReleaseService.check_version_services(
                SimpleNamespace(),
                AppVersionCheckQueryModel(appCode='__UNI__502F1B1', platform='android', currentVersionCode=10000),
            )

        self.assertTrue(result.has_update)
        self.assertEqual(result.version_code, 10101)
        self.assertEqual(result.version_name, '1.0.2')
        self.assertEqual(result.download_url, '/app/android/__UNI__502F1B1__20260426095437.apk')

    async def test_invalid_platform_raises_service_exception(self):
        with self.assertRaises(ServiceException):
            await AppVersionReleaseService.check_version_services(
                SimpleNamespace(),
                AppVersionCheckQueryModel(appCode='mes-app', platform='windows', currentVersionCode=10000),
            )

    async def test_invalid_current_version_code_raises_service_exception(self):
        with self.assertRaises(ServiceException):
            await AppVersionReleaseService.check_version_services(
                SimpleNamespace(),
                AppVersionCheckQueryModel(appCode='mes-app', platform='android', currentVersionCode=0),
            )

    async def test_dao_returns_latest_published_release(self):
        latest = SimpleNamespace(id=3, version_code=10205, platform='android')
        execute_result = SimpleNamespace(scalars=lambda: SimpleNamespace(first=lambda: latest))
        db = SimpleNamespace(execute=AsyncMock(return_value=execute_result))

        result = await AppVersionReleaseDao.get_latest_published_release(db, 'mes-app', 'android')

        self.assertEqual(result.version_code, 10205)
        db.execute.assert_awaited_once()

    async def test_ios_missing_install_url_raises_service_exception(self):
        broken_release = SimpleNamespace(
            app_code='mes-app',
            platform='ios',
            version_name='1.2.3',
            version_code=10203,
            release_notes='坏数据',
            download_url='https://example.com/app/mes-app-1.2.3.ipa',
            install_url=None,
            published_at=datetime(2026, 4, 29, 9, 30, 0),
        )

        with patch(
            'module_admin.service.app_version_release_service.AppVersionReleaseDao.get_latest_published_release',
            AsyncMock(return_value=broken_release),
        ):
            with self.assertRaises(ServiceException):
                await AppVersionReleaseService.check_version_services(
                    SimpleNamespace(),
                    AppVersionCheckQueryModel(appCode='mes-app', platform='ios', currentVersionCode=10200),
                )


if __name__ == '__main__':
    unittest.main()
