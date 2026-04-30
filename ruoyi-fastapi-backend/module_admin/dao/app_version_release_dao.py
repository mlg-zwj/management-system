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

    @classmethod
    async def get_latest_published_release_by_platform(
        cls, db: AsyncSession, platform: str
    ) -> AppVersionRelease | None:
        result = await db.execute(
            select(AppVersionRelease)
            .where(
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
