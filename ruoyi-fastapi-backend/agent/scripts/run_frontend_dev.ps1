$ErrorActionPreference = "Continue"

$root = Split-Path -Parent $PSScriptRoot
Set-Location -LiteralPath (Join-Path $root "frontend")

& "C:\Program Files\nodejs\npm.cmd" run dev -- -H 0.0.0.0 -p 19081 `
  1> (Join-Path $root "logs\frontend.dev.out.log") `
  2> (Join-Path $root "logs\frontend.dev.err.log")
