# App 自动更新接口 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 为 Android 和 iOS 内部分发客户端提供一个公开的“检查更新”接口，后端根据独立发布表返回最新版本号、更新说明和下载安装地址。

**Architecture:** 采用独立的 `app_version_release` 发布表，按 `app_code + platform` 维度维护已发布版本。后端新增一条公开的 `GET /app/version/check` 接口，Controller 负责接参与响应，Service 负责参数校验、平台规则和版本比较，DAO 负责读取最新已发布记录，SQL 文件负责落库结构。

**Tech Stack:** FastAPI、SQLAlchemy AsyncSession、Pydantic v2、现有 `ResponseUtil`/`DataResponseModel` 响应体系、unittest + AsyncMock

---

## 文件结构

- `ruoyi-fastapi-backend/module_admin/entity/do/app_version_release_do.py`
  作用：定义 `app_version_release` 的 SQLAlchemy 实体。
- `ruoyi-fastapi-backend/module_admin/entity/vo/app_version_release_vo.py`
  作用：定义更新检查请求模型和响应模型，统一 camelCase 对外字段。
- `ruoyi-fastapi-backend/module_admin/dao/app_version_release_dao.py`
  作用：封装“按 app 和平台取最新已发布版本”的查询。
- `ruoyi-fastapi-backend/module_admin/service/app_version_release_service.py`
  作用：校验平台/版本码、校验已发布记录完整性、比较版本、组装返回结果。
- `ruoyi-fastapi-backend/module_admin/controller/app_version_release_controller.py`
  作用：新增公开接口 `GET /app/version/check`，不挂 `PreAuthDependency`。
- `ruoyi-fastapi-backend/sql/2026-04-29_app_version_release.sql`
  作用：创建版本发布表、约束和索引，并提供一条示例插入语句。
- `ruoyi-fastapi-backend/tests/test_app_version_release_service.py`
  作用：覆盖 Android/iOS 更新场景、空发布记录、最高版本选择、非法平台、非法版本码。

### Task 1: 先写失败测试并搭起 Service/VO 最小闭环

**Files:**
- Create: `ruoyi-fastapi-backend/tests/test_app_version_release_service.py`
- Create: `ruoyi-fastapi-backend/module_admin/entity/vo/app_version_release_vo.py`
- Create: `ruoyi-fastapi-backend/module_admin/service/app_version_release_service.py`
- Create: `ruoyi-fastapi-backend/module_admin/dao/app_version_release_dao.py`

- [ ] **Step 1: 先写失败测试，锁定接口行为**

```python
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
        self.assertEqual(result.latest_version_code, 10203)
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
        ):
            result = await AppVersionReleaseService.check_version_services(
                SimpleNamespace(),
                AppVersionCheckQueryModel(appCode='mes-app', platform='android', currentVersionCode=10000),
            )

        self.assertFalse(result.has_update)
        self.assertIsNone(result.latest_version_code)
        self.assertIsNone(result.download_url)
        self.assertIsNone(result.install_url)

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


if __name__ == '__main__':
    unittest.main()
```

- [ ] **Step 2: 运行测试，确认它因缺少实现而失败**

Run: `python -m unittest ruoyi-fastapi-backend/tests/test_app_version_release_service.py -q`
Expected: FAIL，报错点应为 `app_version_release_vo` 或 `app_version_release_service` 尚不存在，而不是测试自身语法错误。

- [ ] **Step 3: 创建请求/响应 VO，先把接口契约固定下来**

```python
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


class AppVersionCheckQueryModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    app_code: str = Field(description='应用标识')
    platform: str = Field(description='平台 android / ios')
    current_version_code: int = Field(description='当前安装版本号整数码')
    current_version_name: str | None = Field(default=None, description='当前安装版本名')


class AppVersionCheckResultModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True, from_attributes=True)

    has_update: bool = Field(description='是否有更新')
    app_code: str = Field(description='应用标识')
    platform: str = Field(description='平台')
    latest_version_name: str | None = Field(default=None, description='最新版本名称')
    latest_version_code: int | None = Field(default=None, description='最新版本整数码')
    release_notes: str | None = Field(default=None, description='更新说明')
    published_at: datetime | None = Field(default=None, description='发布时间')
    download_url: str | None = Field(default=None, description='Android 下载地址')
    install_url: str | None = Field(default=None, description='iOS 安装地址')
```

- [ ] **Step 4: 实现最小 Service，让测试先跑通核心比较逻辑**

```python
from exceptions.exception import ServiceException
from module_admin.dao.app_version_release_dao import AppVersionReleaseDao
from module_admin.entity.vo.app_version_release_vo import AppVersionCheckQueryModel, AppVersionCheckResultModel


class AppVersionReleaseService:
    @classmethod
    async def check_version_services(cls, query_db, query: AppVersionCheckQueryModel) -> AppVersionCheckResultModel:
        platform = (query.platform or '').lower().strip()
        if platform not in {'android', 'ios'}:
            raise ServiceException(message='platform 仅支持 android 或 ios')
        if query.current_version_code <= 0:
            raise ServiceException(message='currentVersionCode 必须大于 0')

        release = await AppVersionReleaseDao.get_latest_published_release(query_db, query.app_code, platform)
        if not release:
            return AppVersionCheckResultModel(
                hasUpdate=False,
                appCode=query.app_code,
                platform=platform,
                latestVersionName=None,
                latestVersionCode=None,
                releaseNotes=None,
                publishedAt=None,
                downloadUrl=None,
                installUrl=None,
            )

        return AppVersionCheckResultModel(
            hasUpdate=int(release.version_code) > int(query.current_version_code),
            appCode=query.app_code,
            platform=platform,
            latestVersionName=release.version_name,
            latestVersionCode=int(release.version_code),
            releaseNotes=release.release_notes,
            publishedAt=release.published_at,
            downloadUrl=release.download_url,
            installUrl=release.install_url,
        )
```

- [ ] **Step 5: 提供最小 DAO 占位，让 Service 测试能真正跑起来**

```python
class AppVersionReleaseDao:
    @classmethod
    async def get_latest_published_release(cls, db, app_code: str, platform: str):
        raise NotImplementedError
```

- [ ] **Step 6: 重新运行测试，确认核心行为变绿**

Run: `python -m unittest ruoyi-fastapi-backend/tests/test_app_version_release_service.py -q`
Expected: PASS

- [ ] **Step 7: 提交本任务**

```bash
git add ruoyi-fastapi-backend/tests/test_app_version_release_service.py ruoyi-fastapi-backend/module_admin/entity/vo/app_version_release_vo.py ruoyi-fastapi-backend/module_admin/service/app_version_release_service.py ruoyi-fastapi-backend/module_admin/dao/app_version_release_dao.py
git commit -m "feat: add app update service contract"
```

### Task 2: 落版本发布表、DO 和 DAO 查询实现

**Files:**
- Modify: `ruoyi-fastapi-backend/tests/test_app_version_release_service.py`
- Create: `ruoyi-fastapi-backend/module_admin/entity/do/app_version_release_do.py`
- Modify: `ruoyi-fastapi-backend/module_admin/dao/app_version_release_dao.py`
- Create: `ruoyi-fastapi-backend/sql/2026-04-29_app_version_release.sql`

- [ ] **Step 1: 先补一条失败测试，锁定 DAO 会返回最新已发布版本**

```python
from module_admin.dao.app_version_release_dao import AppVersionReleaseDao

    async def test_dao_returns_latest_published_release(self):
        latest = SimpleNamespace(id=3, version_code=10205, platform='android')
        execute_result = SimpleNamespace(
            scalars=lambda: SimpleNamespace(first=lambda: latest)
        )
        db = SimpleNamespace(execute=AsyncMock(return_value=execute_result))

        result = await AppVersionReleaseDao.get_latest_published_release(db, 'mes-app', 'android')

        self.assertEqual(result.version_code, 10205)
        db.execute.assert_awaited_once()
```

- [ ] **Step 2: 运行测试，确认占位 DAO 先红**

Run: `python -m unittest ruoyi-fastapi-backend/tests/test_app_version_release_service.py -q`
Expected: FAIL，报错点应为 `NotImplementedError` 或 DAO 尚未真正执行查询。

- [ ] **Step 3: 创建 SQLAlchemy DO，字段名直接对应表结构**

```python
from datetime import datetime

from sqlalchemy import CHAR, Column, DateTime, Integer, String, Text

from config.database import Base


class AppVersionRelease(Base):
    __tablename__ = 'app_version_release'
    __table_args__ = {'comment': 'app 版本发布表'}

    id = Column(Integer, primary_key=True, nullable=False, autoincrement=True, comment='主键')
    app_code = Column(String(64), nullable=False, comment='应用标识')
    platform = Column(String(16), nullable=False, comment='平台 android / ios')
    version_name = Column(String(64), nullable=False, comment='版本名称')
    version_code = Column(Integer, nullable=False, comment='版本整数码')
    release_notes = Column(Text, nullable=True, comment='更新说明')
    download_url = Column(String(500), nullable=True, comment='下载地址')
    install_url = Column(String(500), nullable=True, comment='安装地址')
    is_published = Column(CHAR(1), nullable=False, server_default='N', comment='是否已发布 Y/N')
    published_at = Column(DateTime, nullable=True, comment='发布时间')
    create_time = Column(DateTime, nullable=True, default=datetime.now, comment='创建时间')
    update_time = Column(DateTime, nullable=True, default=datetime.now, comment='更新时间')
    remark = Column(String(500), nullable=True, comment='备注')
```

- [ ] **Step 4: 实现 DAO 的“查询最新已发布版本”方法**

```python
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from module_admin.entity.do.app_version_release_do import AppVersionRelease


class AppVersionReleaseDao:
    @classmethod
    async def get_latest_published_release(
        cls, db: AsyncSession, app_code: str, platform: str
    ) -> AppVersionRelease | None:
        result = await db.execute(
            select(AppVersionRelease)
            .where(
                AppVersionRelease.app_code == app_code,
                AppVersionRelease.platform == platform,
                AppVersionRelease.is_published == 'Y',
            )
            .order_by(
                AppVersionRelease.version_code.desc(),
                AppVersionRelease.published_at.desc(),
                AppVersionRelease.id.desc(),
            )
        )
        return result.scalars().first()
```

- [ ] **Step 5: 新增建表 SQL，包含约束、索引和一条示例数据**

```sql
CREATE TABLE IF NOT EXISTS app_version_release (
    id BIGSERIAL PRIMARY KEY,
    app_code VARCHAR(64) NOT NULL,
    platform VARCHAR(16) NOT NULL,
    version_name VARCHAR(64) NOT NULL,
    version_code INTEGER NOT NULL,
    release_notes TEXT NULL,
    download_url VARCHAR(500) NULL,
    install_url VARCHAR(500) NULL,
    is_published CHAR(1) NOT NULL DEFAULT 'N',
    published_at TIMESTAMP NULL,
    create_time TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    update_time TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    remark VARCHAR(500) NULL,
    CONSTRAINT ck_app_version_release_platform CHECK (platform IN ('android', 'ios')),
    CONSTRAINT ck_app_version_release_published CHECK (is_published IN ('Y', 'N')),
    CONSTRAINT ck_app_version_release_version_code CHECK (version_code > 0)
);

CREATE INDEX IF NOT EXISTS idx_app_version_release_lookup
ON app_version_release (app_code, platform, is_published, version_code DESC, published_at DESC);

INSERT INTO app_version_release (
    app_code, platform, version_name, version_code, release_notes, download_url, install_url, is_published, published_at, remark
) VALUES (
    'mes-app', 'android', '1.2.3', 10203, '修复若干问题',
    'https://your-domain/app/android/__UNI__502F1B1__20260426095437.apk',
    NULL, 'Y', CURRENT_TIMESTAMP, '示例数据，执行时按真实域名修改'
);
```

- [ ] **Step 6: 编译检查新建数据层文件**

Run: `python -m compileall ruoyi-fastapi-backend/module_admin/entity/do/app_version_release_do.py ruoyi-fastapi-backend/module_admin/dao/app_version_release_dao.py`
Expected: exit 0

- [ ] **Step 7: 重新运行测试，确认 DAO 已替换占位实现**

Run: `python -m unittest ruoyi-fastapi-backend/tests/test_app_version_release_service.py -q`
Expected: PASS

- [ ] **Step 8: 提交本任务**

```bash
git add ruoyi-fastapi-backend/module_admin/entity/do/app_version_release_do.py ruoyi-fastapi-backend/module_admin/dao/app_version_release_dao.py ruoyi-fastapi-backend/sql/2026-04-29_app_version_release.sql
git commit -m "feat: add app version release persistence"
```

### Task 3: 暴露公开检查更新接口并接上真实 DAO

**Files:**
- Create: `ruoyi-fastapi-backend/module_admin/controller/app_version_release_controller.py`
- Modify: `ruoyi-fastapi-backend/module_admin/service/app_version_release_service.py`

- [ ] **Step 1: 先补一条失败测试，锁定已发布记录 URL 不完整时要抛业务异常**

```python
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
```

- [ ] **Step 2: 运行测试，确认先红**

Run: `python -m unittest ruoyi-fastapi-backend/tests/test_app_version_release_service.py -q`
Expected: FAIL，因为当前 Service 还没有把 iOS `installUrl` / Android `downloadUrl` 完整性校验接回去。

- [ ] **Step 3: 新增公开 Controller，不挂登录鉴权**

```python
from typing import Annotated

from fastapi import Query, Request, Response
from sqlalchemy.ext.asyncio import AsyncSession

from common.aspect.db_seesion import DBSessionDependency
from common.router import APIRouterPro
from common.vo import DataResponseModel
from module_admin.entity.vo.app_version_release_vo import AppVersionCheckQueryModel, AppVersionCheckResultModel
from module_admin.service.app_version_release_service import AppVersionReleaseService
from utils.log_util import logger
from utils.response_util import ResponseUtil

app_version_release_controller = APIRouterPro(prefix='/app/version', order_num=2, tags=['app-version'])


@app_version_release_controller.get(
    '/check',
    summary='移动端检查更新接口',
    description='用于 Android / iOS 客户端检查是否存在已发布的新版本',
    response_model=DataResponseModel[AppVersionCheckResultModel],
)
async def check_app_version(
    request: Request,
    query: Annotated[AppVersionCheckQueryModel, Query()],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    result = await AppVersionReleaseService.check_version_services(query_db, query)
    logger.info(f'移动端检查更新成功: {query.app_code}/{query.platform}/{query.current_version_code}')
    return ResponseUtil.success(data=result)
```

- [ ] **Step 4: 把 Service 保持为只读逻辑，不引入上传、本地路径拼接或静态代理**

```python
release = await AppVersionReleaseDao.get_latest_published_release(query_db, query.app_code, platform)
if not release:
    return AppVersionCheckResultModel(
        hasUpdate=False,
        appCode=query.app_code,
        platform=platform,
        latestVersionName=None,
        latestVersionCode=None,
        releaseNotes=None,
        publishedAt=None,
        downloadUrl=None,
        installUrl=None,
    )

cls._validate_release_urls(platform, release.download_url, release.install_url)
```

```python
@staticmethod
def _validate_release_urls(platform: str, download_url: str | None, install_url: str | None) -> None:
    if platform == 'android' and not download_url:
        raise ServiceException(message='Android 已发布版本缺少 downloadUrl')
    if platform == 'ios' and not install_url:
        raise ServiceException(message='iOS 已发布版本缺少 installUrl')
```

- [ ] **Step 5: 运行 Service 测试，确认公开接口接入没有破坏核心逻辑**

Run: `python -m unittest ruoyi-fastapi-backend/tests/test_app_version_release_service.py -q`
Expected: PASS

- [ ] **Step 6: 编译检查 Controller 和 Service**

Run: `python -m compileall ruoyi-fastapi-backend/module_admin/controller/app_version_release_controller.py ruoyi-fastapi-backend/module_admin/service/app_version_release_service.py ruoyi-fastapi-backend/module_admin/entity/vo/app_version_release_vo.py`
Expected: exit 0

- [ ] **Step 7: 提交本任务**

```bash
git add ruoyi-fastapi-backend/module_admin/controller/app_version_release_controller.py ruoyi-fastapi-backend/module_admin/service/app_version_release_service.py
git commit -m "feat: expose app version check endpoint"
```

### Task 4: 做端到端核对并补发布示例

**Files:**
- Modify: `ruoyi-fastapi-backend/sql/2026-04-29_app_version_release.sql`
- Modify: `docs/superpowers/specs/2026-04-29-app-update-design.md`

- [ ] **Step 1: 在 SQL 文件中补齐 Android 和 iOS 示例记录**

```sql
INSERT INTO app_version_release (
    app_code, platform, version_name, version_code, release_notes, download_url, install_url, is_published, published_at, remark
) VALUES
(
    'mes-app', 'android', '1.2.3', 10203, 'Android 修复若干问题',
    'https://your-domain/app/android/__UNI__502F1B1__20260426095437.apk',
    NULL, 'Y', CURRENT_TIMESTAMP, 'Android 示例'
),
(
    'mes-app', 'ios', '1.2.3', 10203, 'iOS 修复若干问题',
    'https://your-domain/app/ios/mes-app-1.2.3.ipa',
    'itms-services://?action=download-manifest&url=https://your-domain/app/ios/mes-app-1.2.3.plist',
    'Y', CURRENT_TIMESTAMP, 'iOS 示例'
);
```

- [ ] **Step 2: 运行完整验证命令**

Run: `python -m unittest ruoyi-fastapi-backend/tests/test_app_version_release_service.py -q`
Expected: PASS

Run: `python -m compileall ruoyi-fastapi-backend/module_admin/controller/app_version_release_controller.py ruoyi-fastapi-backend/module_admin/service/app_version_release_service.py ruoyi-fastapi-backend/module_admin/dao/app_version_release_dao.py ruoyi-fastapi-backend/module_admin/entity/do/app_version_release_do.py ruoyi-fastapi-backend/module_admin/entity/vo/app_version_release_vo.py`
Expected: exit 0

Run: `git diff -- ruoyi-fastapi-backend/module_admin/controller/app_version_release_controller.py ruoyi-fastapi-backend/module_admin/service/app_version_release_service.py ruoyi-fastapi-backend/module_admin/dao/app_version_release_dao.py ruoyi-fastapi-backend/module_admin/entity/do/app_version_release_do.py ruoyi-fastapi-backend/module_admin/entity/vo/app_version_release_vo.py ruoyi-fastapi-backend/sql/2026-04-29_app_version_release.sql ruoyi-fastapi-backend/tests/test_app_version_release_service.py`
Expected: 只出现本功能涉及文件，没有误改其他模块。

- [ ] **Step 3: 回写设计文档中的实现结论，避免 spec 与代码漂移**

```markdown
实现落地备注：
- 检查更新接口为 `GET /app/version/check`
- 接口公开，不要求登录态
- 后端只返回更新元信息，不负责实际包下载代理
- Android 使用 `downloadUrl`
- iOS 内部分发使用 `installUrl`
```

- [ ] **Step 4: 提交本任务**

```bash
git add ruoyi-fastapi-backend/sql/2026-04-29_app_version_release.sql docs/superpowers/specs/2026-04-29-app-update-design.md
git commit -m "docs: finalize app update release examples"
```
