param(
    [string]$DbHost = $(if ($env:ERP_DB_HOST) { $env:ERP_DB_HOST } else { "192.168.3.56" }),
    [int]$DbPort = $(if ($env:ERP_DB_PORT) { [int]$env:ERP_DB_PORT } else { 5432 }),
    [string]$DbUser = $(if ($env:ERP_DB_USERNAME) { $env:ERP_DB_USERNAME } else { "postgres" }),
    [string]$DbPassword = $(if ($env:ERP_DB_PASSWORD) { $env:ERP_DB_PASSWORD } else { "123" }),
    [string]$ErpDatabase = $(if ($env:ERP_DB_DATABASE) { $env:ERP_DB_DATABASE } else { "postgres" }),
    [string]$AgentDatabase = $(if ($env:AGENT_DB_DATABASE) { $env:AGENT_DB_DATABASE } else { "agent" })
)

$ErrorActionPreference = "Stop"
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

$Root = Split-Path -Parent $PSScriptRoot
$Python = Join-Path $Root "agent\.venv\Scripts\python.exe"
$SqlDir = Join-Path $Root "ruoyi-fastapi-backend\sql\清数据库脚本"
$ErpPurchaseSql = Join-Path $SqlDir "采购清数据.sql"
$ErpWorkflowSql = Join-Path $SqlDir "agent工作流清理.sql"
$AgentSql = Join-Path $SqlDir "agent订单消息清理.sql"

if (-not (Test-Path $Python)) {
    throw "未找到 Python 虚拟环境: $Python"
}

foreach ($path in @($ErpPurchaseSql, $ErpWorkflowSql, $AgentSql)) {
    if (-not (Test-Path $path)) {
        throw "未找到 SQL 文件: $path"
    }
}

$Runner = New-TemporaryFile
try {
    $PythonCode = @'
import asyncio
import pathlib
import re
import sys
import time

import asyncpg

try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass


HOST = sys.argv[1]
PORT = int(sys.argv[2])
USER = sys.argv[3]
PASSWORD = sys.argv[4]
ERP_DATABASE = sys.argv[5]
AGENT_DATABASE = sys.argv[6]
ERP_PURCHASE_SQL = pathlib.Path(sys.argv[7])
ERP_WORKFLOW_SQL = pathlib.Path(sys.argv[8])
AGENT_SQL = pathlib.Path(sys.argv[9])


ERP_VERIFY = {
    "purchase_request": "select count(*) from public.purchase_request",
    "purchase_request_detail": "select count(*) from public.purchase_request_detail",
    "purchase_order": "select count(*) from public.purchase_order",
    "purchase_order_detail": "select count(*) from public.purchase_order_detail",
    "purchase_supplier_delivery": "select count(*) from public.purchase_supplier_delivery",
    "purchase_supplier_delivery_detail": "select count(*) from public.purchase_supplier_delivery_detail",
    "purchase_supplier_ai_message": "select count(*) from public.purchase_supplier_ai_message",
    "purchase_supplier_ai_conversation_index": "select count(*) from public.purchase_supplier_ai_conversation_index",
    "wf_process_instance[purchase_request]": "select count(*) from public.wf_process_instance where business_type = 'purchase_request'",
    "wf_todo_task[purchase_request]": "select count(*) from public.wf_todo_task where business_type = 'purchase_request'",
    "wf_process_instance[PR2026]": "select count(*) from public.wf_process_instance where business_no like 'PR2026%'",
    "wf_todo_task[PR2026]": "select count(*) from public.wf_todo_task where business_no like 'PR2026%'",
    "sys_notice[PR2026]": "select count(*) from public.sys_notice where notice_title like '%PR2026%' or remark like '%PR2026%'",
}

AGENT_VERIFY = {
    "agent_sessions_with_nonempty_state": "select count(*) from public.agent_sessions where state <> '{}'::jsonb",
    "session_events": "select count(*) from public.session_events",
    "agent_tasks": "select count(*) from public.agent_tasks",
    "agent_task_events": "select count(*) from public.agent_task_events",
    "procurement_purchase_orders": "select count(*) from public.procurement_purchase_orders",
    "procurement_order_suppliers": "select count(*) from public.procurement_order_suppliers",
    "procurement_followup_tasks": "select count(*) from public.procurement_followup_tasks",
    "procurement_order_exceptions": "select count(*) from public.procurement_order_exceptions",
    "procurement_trace_events": "select count(*) from public.procurement_trace_events",
    "external_callback_outbox[procurement]": "select count(*) from public.external_callback_outbox where aggregate_type in ('procurement_purchase_order', 'procurement_order_supplier')",
    "procurement_supplier_inquiries": "select count(*) from public.procurement_supplier_inquiries",
}


def dry_run_sql(sql: str) -> str:
    converted, count = re.subn(r"(?ims)^\s*COMMIT\s*;\s*$", "ROLLBACK;", sql, count=1)
    if count != 1:
        raise RuntimeError("无法安全试跑：SQL 中没有找到唯一的 COMMIT。")
    return converted


async def fetch_counts(conn, mapping):
    result = {}
    for name, query in mapping.items():
        result[name] = await conn.fetchval(query)
    return result


def print_counts(title, values):
    print(title)
    for name, value in values.items():
        print(f"  {name}: {value}")


async def run_sql_group(database, files, verify_sql):
    conn = await asyncpg.connect(
        user=USER,
        password=PASSWORD,
        database=database,
        host=HOST,
        port=PORT,
        timeout=15,
    )
    try:
        await conn.execute("set statement_timeout = '10min'")
        await conn.execute("set lock_timeout = '30s'")
        current_database = await conn.fetchval("select current_database()")
        print(f"\n== 连接数据库: {USER}@{HOST}:{PORT}/{current_database}")

        before = await fetch_counts(conn, verify_sql)
        print_counts("== 清理前计数", before)

        for label, path in files:
            sql = path.read_text(encoding="utf-8-sig")
            started = time.time()
            print(f"== 试跑回滚: {label}")
            await conn.execute(dry_run_sql(sql))
            print(f"OK 试跑通过，用时 {time.time() - started:.1f}s")

        for label, path in files:
            sql = path.read_text(encoding="utf-8-sig")
            started = time.time()
            print(f"== 正式执行: {label}")
            await conn.execute(sql)
            print(f"OK 已提交，用时 {time.time() - started:.1f}s")

        after = await fetch_counts(conn, verify_sql)
        print_counts("== 清理后计数", after)
    finally:
        await conn.close()


async def main():
    await run_sql_group(
        ERP_DATABASE,
        [
            ("ERP 采购运行数据", ERP_PURCHASE_SQL),
            ("ERP Agent 审批/通知残留", ERP_WORKFLOW_SQL),
        ],
        ERP_VERIFY,
    )
    await run_sql_group(
        AGENT_DATABASE,
        [("Agent 订单消息、任务卡和事件", AGENT_SQL)],
        AGENT_VERIFY,
    )


asyncio.run(main())
'@

    Set-Content -LiteralPath $Runner -Value $PythonCode -Encoding UTF8

    & $Python `
        $Runner `
        $DbHost `
        $DbPort `
        $DbUser `
        $DbPassword `
        $ErpDatabase `
        $AgentDatabase `
        $ErpPurchaseSql `
        $ErpWorkflowSql `
        $AgentSql

    if ($LASTEXITCODE -ne 0) {
        throw "清理脚本执行失败。"
    }
}
finally {
    Remove-Item -LiteralPath $Runner -Force -ErrorAction SilentlyContinue
}
