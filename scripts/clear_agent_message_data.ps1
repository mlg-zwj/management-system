param(
    [string]$ComposeProject = "agent"
)

$ErrorActionPreference = "Stop"

$Root = Split-Path -Parent $PSScriptRoot
$ComposeFile = Join-Path $Root "ruoyi-fastapi-backend\agent\docker-compose.yml"

function Invoke-Checked {
    param(
        [string]$FilePath,
        [string[]]$ArgumentList,
        [string]$InputText = ""
    )

    if ($InputText) {
        $InputText | & $FilePath @ArgumentList
    }
    else {
        & $FilePath @ArgumentList
    }

    if ($LASTEXITCODE -ne 0) {
        throw "Command failed: $FilePath $($ArgumentList -join ' ')"
    }
}

if (-not (Get-Command docker -ErrorAction SilentlyContinue)) {
    throw "Docker command not found. Please start Docker Desktop first."
}

if (-not (Test-Path $ComposeFile)) {
    throw "Agent docker-compose.yml not found: $ComposeFile"
}

Write-Host "Clearing Agent message/session/supplier-flow records..."
Write-Host "Kept tables: users, auth_db, procurement_suppliers, alembic_version, audit_logs."
Write-Host ""

$sql = @'
\set ON_ERROR_STOP on
\echo [before]
select 'agent_sessions' as table_name, count(*) from agent_sessions
union all select 'session_events', count(*) from session_events
union all select 'ai_conversations', count(*) from ai_conversations
union all select 'procurement_supplier_inquiries', count(*) from procurement_supplier_inquiries
union all select 'procurement_purchase_orders', count(*) from procurement_purchase_orders
union all select 'procurement_order_suppliers', count(*) from procurement_order_suppliers
union all select 'procurement_order_exceptions', count(*) from procurement_order_exceptions
union all select 'procurement_followup_tasks', count(*) from procurement_followup_tasks
union all select 'external_callback_outbox', count(*) from external_callback_outbox
order by table_name;

\echo [delete]
begin;
delete from external_callback_outbox;
delete from procurement_followup_tasks;
delete from procurement_order_exceptions;
delete from procurement_order_suppliers;
delete from procurement_purchase_orders;
delete from procurement_supplier_inquiries;
alter table ai_conversations disable trigger user;
delete from ai_conversations;
alter table ai_conversations enable trigger user;
delete from session_events;
delete from agent_sessions;
commit;

\echo [after]
select 'agent_sessions' as table_name, count(*) from agent_sessions
union all select 'session_events', count(*) from session_events
union all select 'ai_conversations', count(*) from ai_conversations
union all select 'procurement_supplier_inquiries', count(*) from procurement_supplier_inquiries
union all select 'procurement_purchase_orders', count(*) from procurement_purchase_orders
union all select 'procurement_order_suppliers', count(*) from procurement_order_suppliers
union all select 'procurement_order_exceptions', count(*) from procurement_order_exceptions
union all select 'procurement_followup_tasks', count(*) from procurement_followup_tasks
union all select 'external_callback_outbox', count(*) from external_callback_outbox
union all select 'procurement_suppliers_kept', count(*) from procurement_suppliers
union all select 'users_kept', count(*) from users
order by table_name;
'@

$composeArgs = @(
    "compose",
    "--project-name",
    $ComposeProject,
    "-f",
    $ComposeFile
)

Invoke-Checked `
    -FilePath "docker" `
    -ArgumentList ($composeArgs + @("exec", "-T", "db", "sh", "-lc", 'psql -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$POSTGRES_DB"')) `
    -InputText $sql

Write-Host ""
Write-Host "Clearing Redis cached Agent session snapshots..."
$redisLua = "local c=0 local cursor='0' repeat local r=redis.call('SCAN',cursor,'MATCH',ARGV[1],'COUNT',1000) cursor=r[1] for _,k in ipairs(r[2]) do redis.call('DEL',k) c=c+1 end until cursor=='0' return c"
Invoke-Checked `
    -FilePath "docker" `
    -ArgumentList ($composeArgs + @("exec", "-T", "redis", "redis-cli", "--raw", "EVAL", $redisLua, "0", "agent:session:*"))

Write-Host ""
Write-Host "Done. Please refresh the Agent page after cleanup."
