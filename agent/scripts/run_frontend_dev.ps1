$ErrorActionPreference = "Continue"

$root = Split-Path -Parent $PSScriptRoot
Set-Location -LiteralPath (Join-Path $root "frontend")
New-Item -ItemType Directory -Force -Path (Join-Path $root "logs") | Out-Null

if ([string]::IsNullOrWhiteSpace($env:NEXT_PUBLIC_BASE_PATH)) {
  $env:NEXT_PUBLIC_BASE_PATH = "/ai/agent"
}
if ([string]::IsNullOrWhiteSpace($env:NEXT_PUBLIC_API_PORT)) {
  $env:NEXT_PUBLIC_API_PORT = "19080"
}

& "C:\Program Files\nodejs\npm.cmd" run dev -- -H 0.0.0.0 -p 19081 `
  1> (Join-Path $root "logs\frontend.dev.out.log") `
  2> (Join-Path $root "logs\frontend.dev.err.log")
