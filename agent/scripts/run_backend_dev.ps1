$ErrorActionPreference = "Continue"

$root = Split-Path -Parent $PSScriptRoot
Set-Location -LiteralPath $root

& ".\.venv\Scripts\python.exe" -m uvicorn backend.app.main:app --host 0.0.0.0 --port 19080 --reload --reload-dir backend `
  1> "logs\backend.dev.out.log" 2> "logs\backend.dev.err.log"
