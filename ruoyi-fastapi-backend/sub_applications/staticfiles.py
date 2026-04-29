from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from config.env import UploadConfig

BACKEND_ROOT = Path(__file__).resolve().parents[1]
PUBLIC_APP_PREFIX = '/app'
PUBLIC_APP_DIRECTORY = (BACKEND_ROOT / UploadConfig.DOWNLOAD_PATH / 'app').resolve()


def mount_staticfiles(app: FastAPI) -> None:
    """
    挂载静态文件
    """
    app.mount(f'{UploadConfig.UPLOAD_PREFIX}', StaticFiles(directory=f'{UploadConfig.UPLOAD_PATH}'), name='profile')
    app.mount(PUBLIC_APP_PREFIX, StaticFiles(directory=str(PUBLIC_APP_DIRECTORY)), name='public-app')
