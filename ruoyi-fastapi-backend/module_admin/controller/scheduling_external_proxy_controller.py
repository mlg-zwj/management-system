from __future__ import annotations

from collections.abc import Iterable
from uuid import uuid4

import httpx
from fastapi import Request
from starlette.background import BackgroundTask
from starlette.responses import JSONResponse, Response, StreamingResponse

from common.router import APIRouterPro
from config.env import SchedulingExternalConfig
from utils.response_util import ResponseUtil


scheduling_external_proxy_controller = APIRouterPro(
    prefix='',
    order_num=98,
    tags=['scheduling-external-proxy'],
)

_HOP_BY_HOP_HEADERS = {
    'connection',
    'keep-alive',
    'proxy-authenticate',
    'proxy-authorization',
    'te',
    'trailer',
    'transfer-encoding',
    'upgrade',
}
_RESPONSE_DROP_HEADERS = _HOP_BY_HOP_HEADERS | {'content-encoding', 'content-length'}
_CORRELATION_ID_HEADER = 'x-correlation-id'
_TRACE_ID_HEADER = 'x-trace-id'


@scheduling_external_proxy_controller.api_route(
    '/scheduling/api/{path:path}',
    methods=['GET', 'POST', 'PUT', 'PATCH', 'DELETE', 'OPTIONS', 'HEAD'],
    include_in_schema=False,
)
async def proxy_scheduling_api(request: Request, path: str) -> Response:
    return await _proxy_external_scheduling(request, f'/scheduling/api/{path}')


@scheduling_external_proxy_controller.api_route(
    '/api/input',
    methods=['GET', 'POST', 'PUT', 'PATCH', 'DELETE', 'OPTIONS', 'HEAD'],
    include_in_schema=False,
)
@scheduling_external_proxy_controller.api_route(
    '/api/input/{path:path}',
    methods=['GET', 'POST', 'PUT', 'PATCH', 'DELETE', 'OPTIONS', 'HEAD'],
    include_in_schema=False,
)
async def proxy_scheduling_input(request: Request, path: str = '') -> Response:
    upstream_path = '/api/input' if not path else f'/api/input/{path}'
    return await _proxy_external_scheduling(request, upstream_path)


@scheduling_external_proxy_controller.api_route(
    '/data/login',
    methods=['GET', 'POST', 'PUT', 'PATCH', 'DELETE', 'OPTIONS', 'HEAD'],
    include_in_schema=False,
)
async def proxy_scheduling_login(request: Request) -> Response:
    return await _proxy_external_scheduling(request, '/data/login')


@scheduling_external_proxy_controller.api_route(
    '/data/logout',
    methods=['GET', 'POST', 'PUT', 'PATCH', 'DELETE', 'OPTIONS', 'HEAD'],
    include_in_schema=False,
)
async def proxy_scheduling_logout(request: Request) -> Response:
    return await _proxy_external_scheduling(request, '/data/logout')


async def _proxy_external_scheduling(request: Request, upstream_path: str) -> Response:
    correlation_id = _request_correlation_id(request)
    base_url = _external_base_url()
    if not base_url:
        return ResponseUtil.failure(
            msg='外部排产接口未启用。ERP 已接管排产业务入口；如需调用外部排产服务，请配置 SCHEDULING_EXTERNAL_PROXY_ENABLED=true 和 SCHEDULING_EXTERNAL_BASE_URL。',
            dict_content={
                'errorCode': 'SCHEDULING_EXTERNAL_PROXY_DISABLED',
                'upstreamPath': upstream_path,
                'correlationId': correlation_id,
            },
            headers=_correlation_response_headers(correlation_id),
        )

    target_url = httpx.URL(base_url.rstrip('/') + upstream_path).copy_with(query=request.url.query.encode())
    body = await request.body()
    headers = _forward_headers(request.headers.items(), correlation_id)
    timeout = float(SchedulingExternalConfig.scheduling_external_timeout_seconds or 60.0)
    client = httpx.AsyncClient(timeout=timeout, trust_env=False)
    try:
        upstream_response = await client.send(
            client.build_request(
                request.method,
                target_url,
                content=body,
                headers=headers,
            ),
            stream=True,
        )
    except httpx.RequestError as exc:
        await client.aclose()
        return JSONResponse(
            status_code=502,
            content={
                'code': 500,
                'success': False,
                'msg': f'外部排产接口连接失败：{exc}',
                'errorCode': 'SCHEDULING_EXTERNAL_PROXY_ERROR',
                'upstreamPath': upstream_path,
                'correlationId': correlation_id,
            },
            headers=_correlation_response_headers(correlation_id),
        )

    response_headers = dict(_response_headers(upstream_response.headers.items()))
    response_headers.update(_correlation_response_headers(correlation_id))
    background = BackgroundTask(_close_proxy_response, upstream_response, client)
    if request.method == 'HEAD':
        await upstream_response.aclose()
        await client.aclose()
        return Response(status_code=upstream_response.status_code, headers=response_headers)
    return StreamingResponse(
        upstream_response.aiter_bytes(),
        status_code=upstream_response.status_code,
        headers=response_headers,
        media_type=upstream_response.headers.get('content-type'),
        background=background,
    )


def _external_base_url() -> str:
    if not SchedulingExternalConfig.scheduling_external_proxy_enabled:
        return ''
    return SchedulingExternalConfig.scheduling_external_base_url.strip().rstrip('/')


async def _close_proxy_response(response: httpx.Response, client: httpx.AsyncClient) -> None:
    await response.aclose()
    await client.aclose()


def _request_correlation_id(request: Request) -> str:
    correlation_id = (
        request.headers.get(_CORRELATION_ID_HEADER)
        or request.headers.get(_TRACE_ID_HEADER)
        or ''
    ).strip()
    return correlation_id or str(uuid4())


def _correlation_response_headers(correlation_id: str) -> dict[str, str]:
    return {
        _CORRELATION_ID_HEADER: correlation_id,
        _TRACE_ID_HEADER: correlation_id,
    }


def _forward_headers(headers: Iterable[tuple[str, str]], correlation_id: str) -> dict[str, str]:
    skipped = _HOP_BY_HOP_HEADERS | {'host', 'content-length', _CORRELATION_ID_HEADER, _TRACE_ID_HEADER}
    forwarded = {key: value for key, value in headers if key.lower() not in skipped}
    forwarded.setdefault(_CORRELATION_ID_HEADER, correlation_id)
    forwarded.setdefault(_TRACE_ID_HEADER, correlation_id)
    return forwarded


def _response_headers(headers: Iterable[tuple[str, str]]) -> dict[str, str]:
    return {key: value for key, value in headers if key.lower() not in _RESPONSE_DROP_HEADERS}
