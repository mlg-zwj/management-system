from __future__ import annotations

import argparse
import json
import queue
import re
import signal
import threading
import time
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import psycopg2
from psycopg2.extras import RealDictCursor


ROOT_DIR = Path(__file__).resolve().parent
BACKEND_DIR = ROOT_DIR / 'ruoyi-fastapi-backend'
ENV_CANDIDATES = (
    BACKEND_DIR / '.env.dev',
    BACKEND_DIR / '.env.prod',
    BACKEND_DIR / '.env.dockerpg',
    BACKEND_DIR / '.env.dockermy',
)

STATUS_LABELS = {
    0: '待入库',
    1: '已入库',
    2: '已取消',
}

INSPECT_LABELS = {
    0: '待检',
    1: '合格',
    2: '不合格',
}


def now_text() -> str:
    return datetime.now().strftime('%Y-%m-%d %H:%M:%S')


def log(message: str) -> None:
    print(f'[{now_text()}] {message}', flush=True)


def parse_env_file(path: Path) -> dict[str, str]:
    if not path.exists():
        return {}
    data: dict[str, str] = {}
    pattern = re.compile(r'^\s*([A-Z0-9_]+)\s*=\s*(.*?)\s*$')
    for raw_line in path.read_text(encoding='utf-8', errors='ignore').splitlines():
        line = raw_line.strip()
        if not line or line.startswith('#'):
            continue
        match = pattern.match(line)
        if not match:
            continue
        key, value = match.groups()
        value = value.split('#', 1)[0].strip()
        if (value.startswith("'") and value.endswith("'")) or (value.startswith('"') and value.endswith('"')):
            value = value[1:-1]
        data[key] = value
    return data


def resolve_db_defaults() -> dict[str, Any]:
    config: dict[str, str] = {}
    for candidate in ENV_CANDIDATES:
        config = parse_env_file(candidate)
        if config.get('DB_TYPE'):
            break
    return {
        'host': config.get('DB_HOST', '127.0.0.1'),
        'port': int(config.get('DB_PORT', '5432')),
        'dbname': config.get('DB_DATABASE', 'ruoyi_fastapi'),
        'user': config.get('DB_USERNAME', 'postgres'),
        'password': config.get('DB_PASSWORD', '123456'),
        'db_type': config.get('DB_TYPE', 'postgresql'),
    }


DEFAULT_DB = resolve_db_defaults()


@dataclass(frozen=True)
class Snapshot:
    row_count: int
    max_id: int
    latest_changed_at: str
    signature: str
    latest_row: dict[str, Any] | None


class EventHub:
    def __init__(self) -> None:
        self._subscribers: set[queue.Queue[str]] = set()
        self._lock = threading.Lock()

    def subscribe(self) -> queue.Queue[str]:
        channel: queue.Queue[str] = queue.Queue()
        with self._lock:
            self._subscribers.add(channel)
        return channel

    def unsubscribe(self, channel: queue.Queue[str]) -> None:
        with self._lock:
            self._subscribers.discard(channel)

    def publish(self, event: dict[str, Any]) -> None:
        payload = json.dumps(event, ensure_ascii=False)
        with self._lock:
            subscribers = list(self._subscribers)
        for channel in subscribers:
            channel.put(payload)

    @property
    def subscriber_count(self) -> int:
        with self._lock:
            return len(self._subscribers)


class InjectRequestHandler(BaseHTTPRequestHandler):
    hub: EventHub

    def log_message(self, format: str, *args: Any) -> None:
        return

    def do_OPTIONS(self) -> None:
        self.send_response(HTTPStatus.NO_CONTENT)
        self._send_common_headers('text/plain; charset=utf-8')
        self.end_headers()

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        if parsed.path == '/events':
            self._handle_events()
            return
        if parsed.path == '/inject.js':
            self._handle_inject_script()
            return
        if parsed.path in {'/', '/healthz'}:
            self._handle_index()
            return
        if parsed.path == '/test':
            self.hub.publish(
                {
                    'title': '有一条物料入库提醒',
                    'message': '这是手动触发的测试弹窗，用来确认前端页面已经接收提醒。',
                    'action': 'test',
                    'changedAt': now_text(),
                    'row': None,
                }
            )
            self.send_response(HTTPStatus.OK)
            self._send_common_headers('application/json; charset=utf-8')
            self.end_headers()
            self.wfile.write(json.dumps({'ok': True}, ensure_ascii=False).encode('utf-8'))
            return
        self.send_error(HTTPStatus.NOT_FOUND)

    def _send_common_headers(self, content_type: str) -> None:
        self.send_header('Content-Type', content_type)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', '*')
        self.send_header('Cache-Control', 'no-cache')

    def _handle_index(self) -> None:
        base_url = f'http://{self.server.server_address[0]}:{self.server.server_address[1]}'
        snippet = build_console_snippet(base_url)
        body = f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <title>material_inbound 临时监听器</title>
  <style>
    body {{
      font-family: "Microsoft YaHei", sans-serif;
      padding: 24px;
      background: #f5f7fb;
      color: #1f2937;
    }}
    code, pre {{
      font-family: Consolas, monospace;
      background: #111827;
      color: #f9fafb;
      border-radius: 10px;
    }}
    pre {{
      padding: 16px;
      white-space: pre-wrap;
      word-break: break-all;
    }}
  </style>
</head>
<body>
  <h2>material_inbound 临时监听器已启动</h2>
  <p>把下面这段代码粘贴到前端页面浏览器控制台里执行一次，就能开始接收居中弹窗提醒。</p>
  <pre>{snippet}</pre>
  <p>测试弹窗：<a href="{base_url}/test" target="_blank" rel="noreferrer">{base_url}/test</a></p>
</body>
</html>"""
        self.send_response(HTTPStatus.OK)
        self._send_common_headers('text/html; charset=utf-8')
        self.end_headers()
        self.wfile.write(body.encode('utf-8'))

    def _handle_inject_script(self) -> None:
        log(f'浏览器请求 inject.js: client={self.client_address[0]}')
        script = build_inject_script()
        self.send_response(HTTPStatus.OK)
        self._send_common_headers('application/javascript; charset=utf-8')
        self.end_headers()
        self.wfile.write(script.encode('utf-8'))

    def _handle_events(self) -> None:
        self.send_response(HTTPStatus.OK)
        self._send_common_headers('text/event-stream; charset=utf-8')
        self.send_header('Connection', 'keep-alive')
        self.end_headers()

        channel = self.hub.subscribe()
        log(f'SSE 已连接: client={self.client_address[0]}, 当前订阅数={self.hub.subscriber_count}')
        try:
            self.wfile.write(b'retry: 3000\n\n')
            self.wfile.flush()
            while True:
                try:
                    payload = channel.get(timeout=15)
                    message = f'event: material_inbound\ndata: {payload}\n\n'.encode('utf-8')
                except queue.Empty:
                    message = b': ping\n\n'
                self.wfile.write(message)
                self.wfile.flush()
        except (BrokenPipeError, ConnectionResetError):
            return
        finally:
            self.hub.unsubscribe(channel)
            log(f'SSE 已断开: client={self.client_address[0]}, 当前订阅数={self.hub.subscriber_count}')


def build_console_snippet(base_url: str) -> str:
    safe_url = base_url.rstrip('/')
    return (
        "(() => {\n"
        f"  const url = '{safe_url}/inject.js?t=' + Date.now();\n"
        "  const id = '__material_inbound_popup_loader__';\n"
        "  const old = document.getElementById(id);\n"
        "  if (old) old.remove();\n"
        "  const s = document.createElement('script');\n"
        "  s.src = url;\n"
        "  s.id = id;\n"
        "  s.onload = () => console.log('[material_inbound] inject.js loaded');\n"
        "  s.onerror = async (error) => {\n"
        "    console.error('[material_inbound] inject.js load failed', error);\n"
        "    try {\n"
        "      const response = await fetch(url, { cache: 'no-store' });\n"
        "      const code = await response.text();\n"
        "      const inline = document.createElement('script');\n"
        "      inline.text = code;\n"
        "      document.head.appendChild(inline);\n"
        "      inline.remove();\n"
        "      console.log('[material_inbound] inject.js fallback executed');\n"
        "    } catch (fetchError) {\n"
        "      console.error('[material_inbound] inject.js fallback failed', fetchError);\n"
        "    }\n"
        "  };\n"
        "  document.head.appendChild(s);\n"
        "  console.log('[material_inbound] loading', url);\n"
        "})();"
    )


def build_inject_script() -> str:
    return r"""
(function () {
  if (window.__materialInboundPopupInstalled) {
    console.log('[material_inbound] popup listener already installed');
    return;
  }
  window.__materialInboundPopupInstalled = true;

  const currentScript = document.currentScript;
  const baseUrl = currentScript ? new URL(currentScript.src).origin : 'http://127.0.0.1:8765';
  const styleId = '__material_inbound_popup_style__';
  const rootId = '__material_inbound_popup_root__';
  const closeId = '__material_inbound_popup_close__';
  let hideTimer = null;

  if (!document.getElementById(styleId)) {
    const style = document.createElement('style');
    style.id = styleId;
    style.textContent = `
      #${rootId} {
        position: fixed;
        inset: 0;
        display: none;
        align-items: center;
        justify-content: center;
        z-index: 999999;
        pointer-events: none;
      }
      #${rootId}.is-visible {
        display: flex;
      }
      #${rootId} .material-inbound-mask {
        position: absolute;
        inset: 0;
        background: rgba(15, 23, 42, 0.28);
        backdrop-filter: blur(2px);
      }
      #${rootId} .material-inbound-card {
        position: relative;
        width: min(560px, calc(100vw - 32px));
        border-radius: 18px;
        background: linear-gradient(180deg, #ffffff 0%, #f7fbff 100%);
        border: 1px solid rgba(59, 130, 246, 0.18);
        box-shadow: 0 24px 80px rgba(15, 23, 42, 0.25);
        padding: 24px 24px 18px;
        pointer-events: auto;
        animation: materialInboundPopupIn 220ms ease-out;
      }
      #${rootId} .material-inbound-badge {
        display: inline-flex;
        align-items: center;
        gap: 8px;
        padding: 6px 10px;
        border-radius: 999px;
        background: #e0f2fe;
        color: #075985;
        font-size: 12px;
        font-weight: 700;
        letter-spacing: 0.08em;
      }
      #${rootId} .material-inbound-title {
        margin: 14px 0 6px;
        font-size: 26px;
        font-weight: 700;
        color: #0f172a;
      }
      #${rootId} .material-inbound-message {
        margin: 0;
        font-size: 15px;
        line-height: 1.7;
        color: #334155;
        white-space: pre-wrap;
      }
      #${rootId} .material-inbound-meta {
        margin-top: 18px;
        display: grid;
        grid-template-columns: repeat(2, minmax(0, 1fr));
        gap: 10px;
      }
      #${rootId} .material-inbound-meta-item {
        padding: 10px 12px;
        border-radius: 12px;
        background: #f8fafc;
        border: 1px solid rgba(148, 163, 184, 0.18);
      }
      #${rootId} .material-inbound-meta-label {
        display: block;
        font-size: 12px;
        color: #64748b;
        margin-bottom: 4px;
      }
      #${rootId} .material-inbound-meta-value {
        display: block;
        font-size: 14px;
        font-weight: 600;
        color: #0f172a;
        word-break: break-all;
      }
      #${rootId} .material-inbound-actions {
        margin-top: 18px;
        display: flex;
        justify-content: flex-end;
        gap: 10px;
      }
      #${rootId} button {
        border: 0;
        border-radius: 10px;
        padding: 10px 14px;
        font-size: 14px;
        cursor: pointer;
      }
      #${rootId} .material-inbound-refresh {
        background: #2563eb;
        color: #ffffff;
      }
      #${rootId} .material-inbound-close {
        background: #e2e8f0;
        color: #0f172a;
      }
      @keyframes materialInboundPopupIn {
        from {
          transform: translateY(12px) scale(0.98);
          opacity: 0;
        }
        to {
          transform: translateY(0) scale(1);
          opacity: 1;
        }
      }
      @media (max-width: 640px) {
        #${rootId} .material-inbound-meta {
          grid-template-columns: 1fr;
        }
        #${rootId} .material-inbound-title {
          font-size: 22px;
        }
      }
    `;
    document.head.appendChild(style);
  }

  function ensureRoot() {
    let root = document.getElementById(rootId);
    if (root) return root;
    root = document.createElement('div');
    root.id = rootId;
    root.innerHTML = `
      <div class="material-inbound-mask"></div>
      <div class="material-inbound-card">
        <div class="material-inbound-badge">MATERIAL INBOUND</div>
        <div class="material-inbound-title">有一条物料入库提醒</div>
        <p class="material-inbound-message"></p>
        <div class="material-inbound-meta"></div>
        <div class="material-inbound-actions">
          <button type="button" class="material-inbound-close" id="${closeId}">关闭</button>
          <button type="button" class="material-inbound-refresh">刷新页面</button>
        </div>
      </div>
    `;
    document.body.appendChild(root);
    root.querySelector('.material-inbound-mask').addEventListener('click', hidePopup);
    root.querySelector('#' + closeId).addEventListener('click', hidePopup);
    root.querySelector('.material-inbound-refresh').addEventListener('click', function () {
      location.reload();
    });
    return root;
  }

  function hidePopup() {
    const root = document.getElementById(rootId);
    if (!root) return;
    root.classList.remove('is-visible');
    if (hideTimer) {
      clearTimeout(hideTimer);
      hideTimer = null;
    }
  }

  function renderMeta(metaRoot, payload) {
    const row = payload && payload.row ? payload.row : {};
    const entries = [
      ['入库单号', row.inboundNo || '-'],
      ['采购单号', row.orderNo || '-'],
      ['供应商', row.partnerName || '-'],
      ['状态', row.statusLabel || '-'],
      ['仓库', row.warehouse || '-'],
      ['变更时间', payload.changedAt || row.changedAt || '-']
    ];
    metaRoot.innerHTML = entries.map(function (entry) {
      return `
        <div class="material-inbound-meta-item">
          <span class="material-inbound-meta-label">${entry[0]}</span>
          <span class="material-inbound-meta-value">${entry[1]}</span>
        </div>
      `;
    }).join('');
  }

  function showPopup(payload) {
    const root = ensureRoot();
    const titleEl = root.querySelector('.material-inbound-title');
    const messageEl = root.querySelector('.material-inbound-message');
    const metaEl = root.querySelector('.material-inbound-meta');
    titleEl.textContent = payload.title || '有一条物料入库提醒';
    messageEl.textContent = payload.message || 'material_inbound 表有新的变更。';
    renderMeta(metaEl, payload || {});
    root.classList.add('is-visible');
    if (hideTimer) clearTimeout(hideTimer);
    hideTimer = setTimeout(hidePopup, 5000);
  }

  function runPopupTest() {
    showPopup({
      title: '有一条物料入库提醒',
      message: '这是浏览器本地自检弹窗。如果你能看到它，说明注入脚本已经生效，剩下只需要等数据库事件推过来。',
      changedAt: new Date().toLocaleString(),
      row: {
        inboundNo: 'TEST-' + Date.now(),
        orderNo: 'PO-TEST',
        partnerName: '测试供应商',
        warehouse: '测试仓库',
        statusLabel: '待入库'
      }
    });
  }

  window.__materialInboundPopupTest = runPopupTest;
  window.materialInboundPopupTest = runPopupTest;

  const eventSource = new EventSource(baseUrl + '/events');
  eventSource.addEventListener('material_inbound', function (event) {
    try {
      const payload = JSON.parse(event.data);
      console.log('[material_inbound] received event:', payload);
      showPopup(payload);
    } catch (error) {
      console.error('[material_inbound] failed to parse event:', error);
    }
  });
  eventSource.onerror = function (error) {
    console.warn('[material_inbound] event source error:', error);
  };
  console.log('[material_inbound] popup listener installed, source:', baseUrl + '/events');
  console.log('[material_inbound] run window.__materialInboundPopupTest() to verify popup rendering on this page');
})();
""".strip()


def normalize_decimal(value: Any) -> str:
    if value is None:
        return '0'
    if isinstance(value, Decimal):
        return format(value.normalize(), 'f')
    return str(value)


def status_label(value: Any) -> str:
    try:
        return STATUS_LABELS.get(int(value), str(value))
    except (TypeError, ValueError):
        return '-'


def inspect_label(value: Any) -> str:
    if value is None:
        return '-'
    try:
        return INSPECT_LABELS.get(int(value), str(value))
    except (TypeError, ValueError):
        return str(value)


def format_time(value: Any) -> str:
    if value is None:
        return '-'
    if isinstance(value, datetime):
        return value.strftime('%Y-%m-%d %H:%M:%S')
    return str(value)


def db_connect(args: argparse.Namespace):
    return psycopg2.connect(
        host=args.db_host,
        port=args.db_port,
        dbname=args.db_name,
        user=args.db_user,
        password=args.db_password,
        connect_timeout=5,
    )


def fetch_snapshot(conn, tail_limit: int) -> Snapshot:
    with conn.cursor(cursor_factory=RealDictCursor) as cur:
        cur.execute(
            """
            SELECT
                COUNT(*)::bigint AS row_count,
                COALESCE(MAX(id), 0)::bigint AS max_id,
                COALESCE(
                    MAX(COALESCE(updated_at, created_at, inbound_date)),
                    TIMESTAMP '1970-01-01 00:00:00'
                ) AS latest_changed_at
            FROM material_inbound
            WHERE COALESCE(is_deleted, 0) = 0
            """
        )
        stats = cur.fetchone() or {}
        cur.execute(
            """
            SELECT
                id,
                inbound_no,
                order_no,
                partner_name,
                warehouse,
                status,
                inspect_result,
                total_quantity,
                total_amount,
                inbound_date,
                created_at,
                updated_at,
                COALESCE(updated_at, created_at, inbound_date) AS changed_at
            FROM material_inbound
            WHERE COALESCE(is_deleted, 0) = 0
            ORDER BY COALESCE(updated_at, created_at, inbound_date) DESC NULLS LAST, id DESC
            LIMIT %s
            """,
            (tail_limit,),
        )
        rows = list(cur.fetchall())

    signature_source: list[dict[str, Any]] = []
    for row in rows:
        signature_source.append(
            {
                'id': int(row['id']),
                'inbound_no': row.get('inbound_no'),
                'status': row.get('status'),
                'total_quantity': normalize_decimal(row.get('total_quantity')),
                'total_amount': normalize_decimal(row.get('total_amount')),
                'changed_at': format_time(row.get('changed_at')),
            }
        )

    latest_row = None
    if rows:
        top = rows[0]
        latest_row = {
            'id': int(top['id']),
            'inboundNo': top.get('inbound_no'),
            'orderNo': top.get('order_no'),
            'partnerName': top.get('partner_name'),
            'warehouse': top.get('warehouse'),
            'status': top.get('status'),
            'statusLabel': status_label(top.get('status')),
            'inspectResult': top.get('inspect_result'),
            'inspectLabel': inspect_label(top.get('inspect_result')),
            'totalQuantity': normalize_decimal(top.get('total_quantity')),
            'totalAmount': normalize_decimal(top.get('total_amount')),
            'inboundDate': format_time(top.get('inbound_date')),
            'changedAt': format_time(top.get('changed_at')),
        }

    return Snapshot(
        row_count=int(stats.get('row_count') or 0),
        max_id=int(stats.get('max_id') or 0),
        latest_changed_at=format_time(stats.get('latest_changed_at')),
        signature=json.dumps(signature_source, ensure_ascii=False, sort_keys=True),
        latest_row=latest_row,
    )


def build_change_event(previous: Snapshot, current: Snapshot) -> dict[str, Any]:
    latest = current.latest_row or {}
    action = '更新'
    if current.row_count > previous.row_count:
        action = '新增'
    elif current.row_count < previous.row_count:
        action = '删除'
    elif latest and previous.latest_row and latest.get('id') != previous.latest_row.get('id'):
        action = '变更'

    inbound_no = latest.get('inboundNo') or '-'
    status_text = latest.get('statusLabel') or '-'
    qty_text = latest.get('totalQuantity') or '0'
    warehouse_text = latest.get('warehouse') or '-'
    partner_text = latest.get('partnerName') or '-'
    changed_at = latest.get('changedAt') or current.latest_changed_at

    message = (
        f'入库单 {inbound_no} 有{action}。\n'
        f'状态：{status_text}，数量：{qty_text}，仓库：{warehouse_text}，供应商：{partner_text}'
    )
    return {
        'title': '有一条物料入库提醒',
        'message': message,
        'action': action,
        'changedAt': changed_at,
        'row': latest,
    }


def monitor_table(args: argparse.Namespace, hub: EventHub, stop_event: threading.Event) -> None:
    baseline: Snapshot | None = None
    while not stop_event.is_set():
        try:
            with db_connect(args) as conn:
                conn.autocommit = True
                current = fetch_snapshot(conn, args.tail_limit)
                baseline = current
                log(
                    '已连接 PostgreSQL，开始监听 material_inbound。'
                    f' 当前记录数={current.row_count}，最新变更时间={current.latest_changed_at}'
                )
                while not stop_event.is_set():
                    time.sleep(args.poll_interval)
                    current = fetch_snapshot(conn, args.tail_limit)
                    if baseline is None:
                        baseline = current
                        continue
                    if current.signature != baseline.signature or current.row_count != baseline.row_count:
                        event = build_change_event(baseline, current)
                        log(
                            f"检测到 material_inbound 变化: action={event['action']}, "
                            f"inbound_no={(event.get('row') or {}).get('inboundNo', '-')}, "
                            f'浏览器订阅数={hub.subscriber_count}'
                        )
                        hub.publish(event)
                        baseline = current
        except psycopg2.Error as exc:
            log(f'数据库连接失败，{args.retry_seconds} 秒后重试: {exc}')
            stop_event.wait(args.retry_seconds)
        except Exception as exc:
            log(f'监听脚本异常，{args.retry_seconds} 秒后重试: {exc}')
            stop_event.wait(args.retry_seconds)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description='临时 material_inbound 监听脚本：轮询 PostgreSQL，并向前端页面注入居中弹窗提醒。'
    )
    parser.add_argument('--db-host', default=DEFAULT_DB['host'], help='PostgreSQL 主机')
    parser.add_argument('--db-port', type=int, default=DEFAULT_DB['port'], help='PostgreSQL 端口')
    parser.add_argument('--db-name', default=DEFAULT_DB['dbname'], help='PostgreSQL 数据库名')
    parser.add_argument('--db-user', default=DEFAULT_DB['user'], help='PostgreSQL 用户名')
    parser.add_argument('--db-password', default=DEFAULT_DB['password'], help='PostgreSQL 密码')
    parser.add_argument('--server-host', default='127.0.0.1', help='本地注入服务监听地址')
    parser.add_argument('--server-port', type=int, default=8765, help='本地注入服务端口')
    parser.add_argument('--poll-interval', type=float, default=2.0, help='轮询间隔，单位秒')
    parser.add_argument('--retry-seconds', type=float, default=5.0, help='数据库重连等待秒数')
    parser.add_argument('--tail-limit', type=int, default=5, help='用于检测变更的最近记录条数')
    return parser.parse_args()


def create_server(host: str, port: int, hub: EventHub) -> ThreadingHTTPServer:
    handler = type('MaterialInboundHandler', (InjectRequestHandler,), {'hub': hub})
    return ThreadingHTTPServer((host, port), handler)


def main() -> None:
    args = parse_args()
    if DEFAULT_DB.get('db_type') != 'postgresql':
        log('检测到后端默认数据库不是 PostgreSQL，但这个临时脚本按 PostgreSQL 方式连接。')

    stop_event = threading.Event()
    server = create_server(args.server_host, args.server_port, EventHub())
    hub = server.RequestHandlerClass.hub

    def shutdown(*_: Any) -> None:
        if stop_event.is_set():
            return
        stop_event.set()
        log('收到退出信号，正在关闭监听器...')
        server.shutdown()

    signal.signal(signal.SIGINT, shutdown)
    signal.signal(signal.SIGTERM, shutdown)

    server_thread = threading.Thread(target=server.serve_forever, name='material-inbound-http', daemon=True)
    server_thread.start()

    base_url = f'http://{args.server_host}:{args.server_port}'
    log(f'本地注入服务已启动: {base_url}')
    log('在前端页面浏览器控制台执行下面这段代码，即可开始接收居中弹窗提醒：')
    print(build_console_snippet(base_url), flush=True)
    log(f'也可以先打开 {base_url} 查看说明，或访问 {base_url}/test 手动测试弹窗。')

    try:
        monitor_table(args, hub, stop_event)
    finally:
        stop_event.set()
        server.shutdown()
        server.server_close()
        server_thread.join(timeout=2)
        log('material_inbound 临时监听器已退出。')


if __name__ == '__main__':
    main()
