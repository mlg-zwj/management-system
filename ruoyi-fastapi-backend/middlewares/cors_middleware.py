from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from config.env import AppConfig


def add_cors_middleware(app: FastAPI) -> None:
    """
    添加跨域中间件

    :param app: FastAPI对象
    :return:
    """
    # 前端页面url
    origins = [origin.strip() for origin in AppConfig.app_cors_allow_origins.split(',') if origin.strip()]

    # 后台api允许跨域
    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        allow_origin_regex=AppConfig.app_cors_allow_origin_regex,
        allow_credentials=True,
        allow_methods=['*'],
        allow_headers=['*'],
    )
