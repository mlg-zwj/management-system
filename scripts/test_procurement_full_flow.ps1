param(
    [switch]$SkipFrontendTypecheck,
    [switch]$SkipArchitecture
)

$ErrorActionPreference = 'Stop'

$Root = Split-Path -Parent $PSScriptRoot
$AgentRoot = Join-Path $Root 'agent'
$ErpBackendRoot = Join-Path $Root 'ruoyi-fastapi-backend'
$AgentPython = Join-Path $AgentRoot '.venv\Scripts\python.exe'
$ErpPython = Join-Path $ErpBackendRoot '.venv\Scripts\python.exe'

function Invoke-Checked {
    param(
        [string]$Name,
        [string]$FilePath,
        [string[]]$ArgumentList,
        [string]$WorkingDirectory
    )

    Write-Host ""
    Write-Host "==> $Name"
    Push-Location -LiteralPath $WorkingDirectory
    try {
        & $FilePath @ArgumentList
        if ($LASTEXITCODE -ne 0) {
            throw "$Name failed with exit code $LASTEXITCODE"
        }
    }
    finally {
        Pop-Location
    }
}

foreach ($required in @($AgentPython, $ErpPython)) {
    if (-not (Test-Path -LiteralPath $required)) {
        throw "Python venv not found: $required"
    }
}

Invoke-Checked `
    -Name 'Agent procurement buyer/supplier/role-queue flow tests' `
    -FilePath $AgentPython `
    -ArgumentList @(
        '-m', 'pytest',
        'tests\test_buyer_procurement_tasks.py',
        'tests\test_procurement_orders_service.py',
        'tests\test_procurement_supplier_acceptance_payloads.py',
        'tests\test_procurement_supplier_quote_payloads.py',
        'tests\test_procurement_order_supplier_reply_erp.py',
        'tests\test_procurement_supplier_shipment_payloads.py',
        'tests\test_agent_task_role_queue.py',
        '-q'
    ) `
    -WorkingDirectory $AgentRoot

Invoke-Checked `
    -Name 'ERP procurement callback/order/delivery/workbench tests' `
    -FilePath $ErpPython `
    -ArgumentList @(
        '-m', 'pytest',
        'tests\test_procurement_agent_callback_static.py',
        'tests\test_procurement_agent_action_static.py',
        'tests\test_procurement_agent_action_service.py',
        'tests\test_purchase_order_service.py',
        'tests\test_purchase_delivery_plan_service.py',
        'tests\test_purchase_supplier_delivery_service.py',
        'tests\test_purchase_workbench_service.py',
        '-q'
    ) `
    -WorkingDirectory $ErpBackendRoot

if (-not $SkipArchitecture) {
    Invoke-Checked `
        -Name 'Agent procurement architecture and task center guards' `
        -FilePath $AgentPython `
        -ArgumentList @(
            '-m', 'pytest',
            'tests\test_architecture_size_budgets.py',
            'tests\test_architecture_project_boundaries.py',
            'tests\test_task_center_frontend_static.py',
            'tests\test_frontend_supplier_architecture_boundaries.py',
            '-q'
        ) `
        -WorkingDirectory $AgentRoot
}

if (-not $SkipFrontendTypecheck) {
    Invoke-Checked `
        -Name 'Agent frontend typecheck' `
        -FilePath 'npm.cmd' `
        -ArgumentList @('--prefix', 'frontend', 'run', 'typecheck') `
        -WorkingDirectory $AgentRoot
}

Write-Host ""
Write-Host 'Procurement full-flow phase verification passed.'
