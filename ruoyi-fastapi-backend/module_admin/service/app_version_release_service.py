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
            release = await AppVersionReleaseDao.get_latest_published_release_by_platform(query_db, platform)

        if not release:
            return AppVersionCheckResultModel(
                hasUpdate=False,
                appCode=query.app_code,
                platform=platform,
                versionName=None,
                versionCode=None,
                releaseNotes=None,
                publishedAt=None,
                downloadUrl=None,
                installUrl=None,
            )

        cls._validate_release_urls(platform, release.download_url, release.install_url)
        return AppVersionCheckResultModel(
            hasUpdate=int(release.version_code) > int(query.current_version_code),
            appCode=release.app_code,
            platform=platform,
            versionName=release.version_name,
            versionCode=int(release.version_code),
            releaseNotes=release.release_notes,
            publishedAt=release.published_at,
            downloadUrl=release.download_url,
            installUrl=release.install_url,
        )

    @staticmethod
    def _validate_release_urls(platform: str, download_url: str | None, install_url: str | None) -> None:
        if platform == 'android' and not download_url:
            raise ServiceException(message='Android 已发布版本缺少 downloadUrl')
        if platform == 'ios' and not install_url:
            raise ServiceException(message='iOS 已发布版本缺少 installUrl')
