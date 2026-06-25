from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from config.env import UploadConfig

BACKEND_ROOT = Path(__file__).resolve().parents[1]
PUBLIC_APP_DIRECTORY = (BACKEND_ROOT / UploadConfig.DOWNLOAD_PATH / 'app').resolve()
PUBLIC_APP_SUBDIRECTORIES = {
    '/app/android': PUBLIC_APP_DIRECTORY / 'android',
    '/app/ios': PUBLIC_APP_DIRECTORY / 'ios',
}


def mount_staticfiles(app: FastAPI) -> None:
    """
    挂载静态文件
    """
    for prefix in {
        UploadConfig.UPLOAD_PREFIX,
        f'/dev-api{UploadConfig.UPLOAD_PREFIX}',
        f'/prod-api{UploadConfig.UPLOAD_PREFIX}',
    }:
        mount_name = prefix.strip('/').replace('/', '-')
        app.mount(prefix, StaticFiles(directory=f'{UploadConfig.UPLOAD_PATH}'), name=mount_name)
    for public_prefix, directory in PUBLIC_APP_SUBDIRECTORIES.items():
        if directory.exists():
            mount_name = public_prefix.strip('/').replace('/', '-')
            app.mount(public_prefix, StaticFiles(directory=str(directory)), name=mount_name)
