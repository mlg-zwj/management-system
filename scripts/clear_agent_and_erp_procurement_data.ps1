param(
    [string]$MySqlHost = "127.0.0.1",
    [int]$MySqlPort = 3306,
    [string]$MySqlUser = "root",
    [string]$MySqlPassword = "mysqlroot",
    [string]$MySqlDatabase = "ruoyi-fastapi"
)

$ErrorActionPreference = "Stop"

$Root = Split-Path -Parent $PSScriptRoot
$AgentCleanup = Join-Path $Root "scripts\clear_agent_message_data.ps1"

function Resolve-MySqlCommand {
    $command = Get-Command mysql -ErrorAction SilentlyContinue
    if ($command) {
        return $command.Source
    }
    $defaultPath = "C:\Program Files\MySQL\MySQL Server 8.0\bin\mysql.exe"
    if (Test-Path $defaultPath) {
        return $defaultPath
    }
    throw "mysql.exe not found. Please install MySQL client or add mysql.exe to PATH."
}

function Invoke-MySql {
    param(
        [string]$Sql
    )

    $mysql = Resolve-MySqlCommand
    $args = @(
        "--default-character-set=utf8mb4",
        "--batch",
        "--raw",
        "--host=$MySqlHost",
        "--port=$MySqlPort",
        "--user=$MySqlUser",
        "--password=$MySqlPassword",
        $MySqlDatabase
    )
    $Sql | & $mysql @args
    if ($LASTEXITCODE -ne 0) {
        throw "MySQL cleanup failed."
    }
}

if (-not (Test-Path $AgentCleanup)) {
    throw "Agent cleanup script not found: $AgentCleanup"
}

Write-Host "Step 1/2: clear Agent Docker message/session/supplier-flow data..."
& powershell -NoProfile -ExecutionPolicy Bypass -File $AgentCleanup
if ($LASTEXITCODE -ne 0) {
    throw "Agent cleanup failed."
}

Write-Host ""
Write-Host "Step 2/2: clear ERP procurement todo/workbench demo data..."
Write-Host "Target request/order/mold numbers are defined inside this script."
Write-Host "Kept data: users, roles, suppliers, price rules, workflow definitions, audit logs."
Write-Host ""

$sql = @'
SET NAMES utf8mb4;
SET @now = NOW();

DROP TEMPORARY TABLE IF EXISTS tmp_clear_request_no;
DROP TEMPORARY TABLE IF EXISTS tmp_clear_order_no;
DROP TEMPORARY TABLE IF EXISTS tmp_clear_mold_no;
DROP TEMPORARY TABLE IF EXISTS tmp_clear_request_id;
DROP TEMPORARY TABLE IF EXISTS tmp_clear_request_detail_id;
DROP TEMPORARY TABLE IF EXISTS tmp_clear_group_id;
DROP TEMPORARY TABLE IF EXISTS tmp_clear_order_id;
DROP TEMPORARY TABLE IF EXISTS tmp_clear_order_detail_id;
DROP TEMPORARY TABLE IF EXISTS tmp_clear_delivery_plan_id;
DROP TEMPORARY TABLE IF EXISTS tmp_clear_delivery_id;
DROP TEMPORARY TABLE IF EXISTS tmp_clear_direct_delivery_id;
DROP TEMPORARY TABLE IF EXISTS tmp_clear_dispatch_id;
DROP TEMPORARY TABLE IF EXISTS tmp_clear_reject_transfer_task_id;

CREATE TEMPORARY TABLE tmp_clear_request_no (no VARCHAR(100) PRIMARY KEY) ENGINE=MEMORY;
CREATE TEMPORARY TABLE tmp_clear_order_no (no VARCHAR(100) PRIMARY KEY) ENGINE=MEMORY;
CREATE TEMPORARY TABLE tmp_clear_mold_no (no VARCHAR(100) PRIMARY KEY) ENGINE=MEMORY;

INSERT INTO tmp_clear_request_no VALUES
  ('PR20260615162822');

INSERT INTO tmp_clear_order_no VALUES
  ('PO20260616001'),
  ('PO20260616002'),
  ('PG20260615001'),
  ('370');

INSERT INTO tmp_clear_mold_no VALUES
  ('M250238-P10'),
  ('M250238-P4'),
  ('M250250-P4');

CREATE TEMPORARY TABLE tmp_clear_request_id AS
SELECT DISTINCT pr.id
FROM purchase_request pr
WHERE pr.request_no IN (SELECT no FROM tmp_clear_request_no)
   OR EXISTS (
      SELECT 1
      FROM purchase_request_detail prd
      WHERE prd.request_id = pr.id
        AND prd.mold_no IN (SELECT no FROM tmp_clear_mold_no)
   );

CREATE TEMPORARY TABLE tmp_clear_request_detail_id AS
SELECT DISTINCT prd.id
FROM purchase_request_detail prd
WHERE prd.request_id IN (SELECT id FROM tmp_clear_request_id)
   OR prd.request_no IN (SELECT no FROM tmp_clear_request_no)
   OR prd.mold_no IN (SELECT no FROM tmp_clear_mold_no);

CREATE TEMPORARY TABLE tmp_clear_group_id AS
SELECT DISTINCT g.id
FROM purchase_request_split_group g
WHERE g.request_id IN (SELECT id FROM tmp_clear_request_id)
   OR g.request_no IN (SELECT no FROM tmp_clear_request_no)
   OR g.order_no IN (SELECT no FROM tmp_clear_order_no)
   OR g.mold_no IN (SELECT no FROM tmp_clear_mold_no);

CREATE TEMPORARY TABLE tmp_clear_order_id AS
SELECT DISTINCT po.id
FROM purchase_order po
WHERE po.order_no IN (SELECT no FROM tmp_clear_order_no)
   OR po.request_id IN (SELECT id FROM tmp_clear_request_id)
   OR po.request_no IN (SELECT no FROM tmp_clear_request_no)
   OR po.mold_no IN (SELECT no FROM tmp_clear_mold_no);

CREATE TEMPORARY TABLE tmp_clear_order_detail_id AS
SELECT DISTINCT pod.id
FROM purchase_order_detail pod
WHERE pod.order_id IN (SELECT id FROM tmp_clear_order_id)
   OR pod.order_no IN (SELECT no FROM tmp_clear_order_no)
   OR pod.request_detail_id IN (SELECT id FROM tmp_clear_request_detail_id)
   OR pod.mold_no IN (SELECT no FROM tmp_clear_mold_no);

CREATE TEMPORARY TABLE tmp_clear_delivery_plan_id AS
SELECT DISTINCT p.id
FROM purchase_delivery_plan p
WHERE p.purchase_order_id IN (SELECT id FROM tmp_clear_order_id)
   OR p.purchase_order_no IN (SELECT no FROM tmp_clear_order_no)
   OR p.purchase_order_detail_id IN (SELECT id FROM tmp_clear_order_detail_id)
   OR p.mold_no IN (SELECT no FROM tmp_clear_mold_no);

CREATE TEMPORARY TABLE tmp_clear_delivery_id AS
SELECT DISTINCT d.id
FROM purchase_supplier_delivery d
WHERE d.purchase_order_id IN (SELECT id FROM tmp_clear_order_id)
   OR d.purchase_order_no IN (SELECT no FROM tmp_clear_order_no);

CREATE TEMPORARY TABLE tmp_clear_direct_delivery_id AS
SELECT DISTINCT d.id
FROM purchase_direct_delivery d
WHERE d.purchase_order_id IN (SELECT id FROM tmp_clear_order_id)
   OR d.purchase_order_no IN (SELECT no FROM tmp_clear_order_no)
   OR d.purchase_order_detail_id IN (SELECT id FROM tmp_clear_order_detail_id)
   OR d.mold_no IN (SELECT no FROM tmp_clear_mold_no);

CREATE TEMPORARY TABLE tmp_clear_dispatch_id AS
SELECT DISTINCT d.id
FROM purchase_supplier_ai_dispatch d
WHERE d.source_no IN (SELECT no FROM tmp_clear_request_no)
   OR d.source_no IN (SELECT no FROM tmp_clear_order_no)
   OR (d.source_type = 'purchase_request' AND d.source_id IN (SELECT id FROM tmp_clear_request_id))
   OR (d.source_type = 'split_group' AND d.source_id IN (SELECT id FROM tmp_clear_group_id))
   OR (d.source_type = 'purchase_order' AND d.source_id IN (SELECT id FROM tmp_clear_order_id));

CREATE TEMPORARY TABLE tmp_clear_reject_transfer_task_id AS
SELECT DISTINCT t.id
FROM purchase_reject_transfer_task t
WHERE t.request_id IN (SELECT id FROM tmp_clear_request_id)
   OR t.request_no IN (SELECT no FROM tmp_clear_request_no)
   OR t.source_group_id IN (SELECT id FROM tmp_clear_group_id)
   OR t.target_group_id IN (SELECT id FROM tmp_clear_group_id)
   OR t.source_order_id IN (SELECT id FROM tmp_clear_order_id)
   OR t.target_order_id IN (SELECT id FROM tmp_clear_order_id)
   OR t.source_order_no IN (SELECT no FROM tmp_clear_order_no)
   OR t.target_order_no IN (SELECT no FROM tmp_clear_order_no);

SELECT 'before wf_todo_task active' AS item, COUNT(*) AS count
FROM wf_todo_task
WHERE is_deleted = 0
  AND status IN ('pending', 'processing')
  AND (
    business_no IN (SELECT no FROM tmp_clear_request_no)
    OR business_id IN (SELECT id FROM tmp_clear_request_id)
  )
UNION ALL SELECT 'before purchase_request active', COUNT(*) FROM purchase_request WHERE is_deleted = 0 AND id IN (SELECT id FROM tmp_clear_request_id)
UNION ALL SELECT 'before split_group active', COUNT(*) FROM purchase_request_split_group WHERE is_deleted = 0 AND id IN (SELECT id FROM tmp_clear_group_id)
UNION ALL SELECT 'before purchase_order active', COUNT(*) FROM purchase_order WHERE is_deleted = 0 AND id IN (SELECT id FROM tmp_clear_order_id)
UNION ALL SELECT 'before delivery_plan active', COUNT(*) FROM purchase_delivery_plan WHERE is_deleted = 0 AND id IN (SELECT id FROM tmp_clear_delivery_plan_id)
UNION ALL SELECT 'before supplier_ai_dispatch active', COUNT(*) FROM purchase_supplier_ai_dispatch WHERE is_deleted = 0 AND id IN (SELECT id FROM tmp_clear_dispatch_id);

START TRANSACTION;

UPDATE wf_todo_task
SET status = 'cancelled',
    is_deleted = 1,
    updated_at = @now
WHERE is_deleted = 0
  AND (
    business_no IN (SELECT no FROM tmp_clear_request_no)
    OR business_id IN (SELECT id FROM tmp_clear_request_id)
  );

DELETE FROM purchase_supplier_ai_message
WHERE dispatch_id IN (SELECT id FROM tmp_clear_dispatch_id);

UPDATE purchase_supplier_ai_conversation_index
SET is_deleted = 1,
    unread_count_buyer = 0,
    unread_count_supplier = 0,
    updated_at = @now
WHERE order_id IN (SELECT id FROM tmp_clear_order_id)
   OR order_no IN (SELECT no FROM tmp_clear_order_no)
   OR group_id IN (SELECT id FROM tmp_clear_group_id)
   OR group_no IN (SELECT group_no FROM purchase_request_split_group WHERE id IN (SELECT id FROM tmp_clear_group_id));

UPDATE purchase_supplier_ai_dispatch
SET status = 'closed',
    closed_at = COALESCE(closed_at, @now),
    closed_reason = 'manual clear procurement demo data',
    is_deleted = 1,
    updated_at = @now
WHERE id IN (SELECT id FROM tmp_clear_dispatch_id);

DELETE FROM purchase_supplier_delivery_exception
WHERE delivery_id IN (SELECT id FROM tmp_clear_delivery_id)
   OR purchase_order_id IN (SELECT id FROM tmp_clear_order_id)
   OR purchase_order_no IN (SELECT no FROM tmp_clear_order_no)
   OR purchase_order_detail_id IN (SELECT id FROM tmp_clear_order_detail_id);

DELETE FROM purchase_supplier_delivery_change_log
WHERE delivery_id IN (SELECT id FROM tmp_clear_delivery_id);

UPDATE purchase_supplier_delivery_modify_request
SET status = 'closed',
    is_deleted = 1,
    updated_at = @now
WHERE delivery_id IN (SELECT id FROM tmp_clear_delivery_id)
   OR exception_id IS NOT NULL;

DELETE FROM purchase_supplier_delivery_detail
WHERE delivery_id IN (SELECT id FROM tmp_clear_delivery_id)
   OR purchase_order_id IN (SELECT id FROM tmp_clear_order_id)
   OR purchase_order_no IN (SELECT no FROM tmp_clear_order_no)
   OR purchase_order_detail_id IN (SELECT id FROM tmp_clear_order_detail_id);

UPDATE purchase_supplier_delivery
SET status = 'cancelled',
    arrival_status = 'cancelled',
    is_deleted = 1,
    updated_at = @now
WHERE id IN (SELECT id FROM tmp_clear_delivery_id);

DELETE FROM purchase_direct_delivery_confirm
WHERE direct_delivery_id IN (SELECT id FROM tmp_clear_direct_delivery_id);

UPDATE purchase_direct_delivery
SET status = 'cancelled',
    is_deleted = 1,
    updated_at = @now
WHERE id IN (SELECT id FROM tmp_clear_direct_delivery_id);

UPDATE purchase_virtual_stock_flow
SET status = 'cancelled',
    is_deleted = 1,
    cancelled_at = COALESCE(cancelled_at, @now),
    cancel_remark = 'manual clear procurement demo data'
WHERE delivery_plan_id IN (SELECT id FROM tmp_clear_delivery_plan_id)
   OR purchase_order_id IN (SELECT id FROM tmp_clear_order_id)
   OR purchase_order_detail_id IN (SELECT id FROM tmp_clear_order_detail_id);

UPDATE outsource_delivery_company_confirm
SET is_deleted = 1,
    updated_at = @now
WHERE delivery_plan_id IN (SELECT id FROM tmp_clear_delivery_plan_id)
   OR receipt_id IN (
      SELECT r.id FROM outsource_delivery_receipt r
      WHERE r.delivery_plan_id IN (SELECT id FROM tmp_clear_delivery_plan_id)
   );

UPDATE outsource_delivery_receipt
SET is_deleted = 1,
    updated_at = @now
WHERE delivery_plan_id IN (SELECT id FROM tmp_clear_delivery_plan_id)
   OR purchase_order_id IN (SELECT id FROM tmp_clear_order_id)
   OR purchase_order_detail_id IN (SELECT id FROM tmp_clear_order_detail_id);

UPDATE purchase_delivery_plan
SET status = 'cancelled',
    is_deleted = 1,
    updated_at = @now
WHERE id IN (SELECT id FROM tmp_clear_delivery_plan_id);

DELETE FROM purchase_reject_transfer_task_detail
WHERE task_id IN (SELECT id FROM tmp_clear_reject_transfer_task_id);

UPDATE purchase_reject_transfer_task
SET status = 'cancelled',
    is_deleted = 1,
    updated_at = @now
WHERE id IN (SELECT id FROM tmp_clear_reject_transfer_task_id);

DELETE FROM purchase_request_supplier_decision
WHERE request_id IN (SELECT id FROM tmp_clear_request_id)
   OR request_detail_id IN (SELECT id FROM tmp_clear_request_detail_id);

DELETE FROM purchase_request_group_supplier_candidate
WHERE request_id IN (SELECT id FROM tmp_clear_request_id)
   OR split_group_id IN (SELECT id FROM tmp_clear_group_id);

DELETE FROM purchase_request_split_group_detail
WHERE group_id IN (SELECT id FROM tmp_clear_group_id)
   OR request_detail_id IN (SELECT id FROM tmp_clear_request_detail_id);

UPDATE purchase_request_split_group
SET group_status = 'cancelled',
    is_deleted = 1,
    updated_at = @now
WHERE id IN (SELECT id FROM tmp_clear_group_id);

UPDATE purchase_order_detail
SET status = 2,
    updated_at = @now
WHERE id IN (SELECT id FROM tmp_clear_order_detail_id);

UPDATE purchase_order
SET status = 4,
    supplier_confirm_status = 2,
    is_deleted = 1,
    updated_at = @now
WHERE id IN (SELECT id FROM tmp_clear_order_id);

UPDATE purchase_request_detail
SET status = 9,
    updated_at = @now
WHERE id IN (SELECT id FROM tmp_clear_request_detail_id);

UPDATE purchase_request
SET is_deleted = 1,
    current_stage_code = 'cleared',
    updated_at = @now
WHERE id IN (SELECT id FROM tmp_clear_request_id);

COMMIT;

SELECT 'after wf_todo_task active' AS item, COUNT(*) AS count
FROM wf_todo_task
WHERE is_deleted = 0
  AND status IN ('pending', 'processing')
  AND (
    business_no IN (SELECT no FROM tmp_clear_request_no)
    OR business_id IN (SELECT id FROM tmp_clear_request_id)
  )
UNION ALL SELECT 'after purchase_request active', COUNT(*) FROM purchase_request WHERE is_deleted = 0 AND id IN (SELECT id FROM tmp_clear_request_id)
UNION ALL SELECT 'after split_group active', COUNT(*) FROM purchase_request_split_group WHERE is_deleted = 0 AND id IN (SELECT id FROM tmp_clear_group_id)
UNION ALL SELECT 'after purchase_order active', COUNT(*) FROM purchase_order WHERE is_deleted = 0 AND id IN (SELECT id FROM tmp_clear_order_id)
UNION ALL SELECT 'after delivery_plan active', COUNT(*) FROM purchase_delivery_plan WHERE is_deleted = 0 AND id IN (SELECT id FROM tmp_clear_delivery_plan_id)
UNION ALL SELECT 'after supplier_ai_dispatch active', COUNT(*) FROM purchase_supplier_ai_dispatch WHERE is_deleted = 0 AND id IN (SELECT id FROM tmp_clear_dispatch_id);
'@

Invoke-MySql -Sql $sql

Write-Host ""
Write-Host "Done. Refresh ERP/Agent pages after cleanup."
