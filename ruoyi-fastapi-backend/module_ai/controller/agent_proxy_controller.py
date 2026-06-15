from __future__ import annotations

import os
from collections.abc import Iterable

import httpx
from fastapi import Request
from starlette.background import BackgroundTask
from starlette.responses import Response, StreamingResponse

from common.router import APIRouterPro


agent_proxy_controller = APIRouterPro(
    prefix='',
    order_num=24,
    tags=['AI Management - Agent Proxy'],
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


@agent_proxy_controller.api_route(
    '/api/procurement-agent',
    methods=['GET', 'POST', 'PUT', 'PATCH', 'DELETE', 'OPTIONS', 'HEAD'],
    include_in_schema=False,
)
@agent_proxy_controller.api_route(
    '/api/procurement-agent/{path:path}',
    methods=['GET', 'POST', 'PUT', 'PATCH', 'DELETE', 'OPTIONS', 'HEAD'],
    include_in_schema=False,
)
async def proxy_agent_api(request: Request, path: str = '') -> Response:
    upstream_path = '/api' if not path else f'/api/{path}'
    return await _proxy_request(request, _api_base_url(), upstream_path)


@agent_proxy_controller.api_route(
    '/ai/agent',
    methods=['GET', 'POST', 'PUT', 'PATCH', 'DELETE', 'OPTIONS', 'HEAD'],
    include_in_schema=False,
)
@agent_proxy_controller.api_route(
    '/ai/agent/{path:path}',
    methods=['GET', 'POST', 'PUT', 'PATCH', 'DELETE', 'OPTIONS', 'HEAD'],
    include_in_schema=False,
)
async def proxy_agent_web(request: Request, path: str = '') -> Response:
    base_path = os.getenv('PROCUREMENT_AI_WEB_BASE_PATH', '').strip().rstrip('/')
    if base_path:
        upstream_path = base_path if not path else f'{base_path}/{path}'
    else:
        upstream_path = '/' if not path else f'/{path}'
    return await _proxy_request(request, _web_base_url(), upstream_path)


async def _proxy_request(request: Request, base_url: str, upstream_path: str) -> Response:
    target_url = httpx.URL(base_url.rstrip('/') + upstream_path).copy_with(query=request.url.query.encode())
    body = await request.body()
    headers = _forward_headers(request.headers.items())
    client = httpx.AsyncClient(timeout=None, trust_env=False)
    upstream_response = await client.send(
        client.build_request(
            request.method,
            target_url,
            content=body,
            headers=headers,
        ),
        stream=True,
    )
    response_headers = dict(_response_headers(upstream_response.headers.items()))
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


async def _close_proxy_response(response: httpx.Response, client: httpx.AsyncClient) -> None:
    await response.aclose()
    await client.aclose()


def _api_base_url() -> str:
    return os.getenv('PROCUREMENT_AI_BASE_URL', 'http://127.0.0.1:19080').strip().rstrip('/')


def _web_base_url() -> str:
    return (
        os.getenv('PROCUREMENT_AI_WEB_URL', '').strip()
        or os.getenv('VITE_AGENT_WEB_URL', '').strip()
        or 'http://127.0.0.1:19081'
    ).rstrip('/')


def _forward_headers(headers: Iterable[tuple[str, str]]) -> dict[str, str]:
    skipped = _HOP_BY_HOP_HEADERS | {'host', 'content-length'}
    return {key: value for key, value in headers if key.lower() not in skipped}


def _response_headers(headers: Iterable[tuple[str, str]]) -> dict[str, str]:
    return {key: value for key, value in headers if key.lower() not in _RESPONSE_DROP_HEADERS}
