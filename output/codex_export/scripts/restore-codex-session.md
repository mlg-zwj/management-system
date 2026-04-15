# Restore Codex Session by session_id

Script path:

`scripts/restore-codex-session.ps1`

CMD launcher:

`scripts/restore-codex-session.bat`

## What it does

Given a `session_id`, it restores that thread into your current visible context by updating local Codex thread metadata in:

`%USERPROFILE%\.codex\state_5.sqlite`

It updates these fields in `threads`:

- `cwd` -> current directory (or `-Cwd` value)
- `model_provider` -> from config (or `-ModelProvider` value)
- `archived` -> `0`
- `updated_at` -> now (unless `-NoTimestampBump`)

It always creates a backup before writing.

## Usage

Run from PowerShell:

```powershell
pwsh -File .\scripts\restore-codex-session.ps1 -SessionId 019d68b0-78c6-7c41-b2d9-15206f853ebc
```

If you do not have `pwsh`, use:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\restore-codex-session.ps1 -SessionId 019d806f-d427-7e11-871e-4f4233b659a7
```

Run from CMD or by double-clicking the batch file:

```bat
.\scripts\restore-codex-session.bat
```

The batch launcher will prompt for `session_id`, then call the PowerShell restore script automatically.

You can also pass `session_id` directly:

```bat
.\scripts\restore-codex-session.bat 019d806f-d427-7e11-871e-4f4233b659a7
```

By default, the batch launcher restores the session into the project root inferred from the script location.

## Useful options

```powershell
# Preview only, do not modify database
powershell -ExecutionPolicy Bypass -File .\scripts\restore-codex-session.ps1 `
  -SessionId <session_id> -DryRun

# Force provider value
powershell -ExecutionPolicy Bypass -File .\scripts\restore-codex-session.ps1 `
  -SessionId <session_id> -ModelProvider OpenAI

# Keep original updated_at (do not bump to now)
powershell -ExecutionPolicy Bypass -File .\scripts\restore-codex-session.ps1 `
  -SessionId <session_id> -NoTimestampBump
```

## After restore

Refresh or reopen the Codex task panel. The restored thread should be visible and resumable.
