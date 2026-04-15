---
name: restore-codex-session
description: Restore, unarchive, or resume a local Codex thread by session_id by updating %USERPROFILE%\.codex\state_5.sqlite. Use when the user asks to recover a Codex conversation, reopen a hidden or archived thread, or resume a prior Codex session and provides a session_id or wants help finding and restoring one.
---

# Restore Codex Session

Use the bundled PowerShell script to restore one existing Codex thread into the current visible context.

## Workflow

1. Obtain the `session_id`.
If the user already provides it, use that value directly.
If the user does not provide it, ask for it unless they also point to a local file or export that clearly contains session ids.

2. Choose the target workspace path.
Default to the current workspace directory.
Only override `-Cwd` when the user explicitly wants the restored thread to appear under a different project directory.

3. Run the bundled script.

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "<skill-dir>\scripts\restore-codex-session.ps1" -SessionId "<session_id>" -Cwd "<workspace>"
```

4. Report the outcome.
If the script succeeds, tell the user the session was restored and that refreshing or reopening the Codex task panel should make it visible.
If it fails, surface the concrete error.

## Useful Flags

- Use `-DryRun` when the user wants a preview without modifying the database.
- Use `-NoTimestampBump` when the user wants to preserve the original `updated_at` ordering.
- Use `-ModelProvider` only when the user explicitly needs to force a provider value instead of using `config.toml`.

## Safety Notes

- Prefer the bundled script over manual SQLite updates.
- The script creates a timestamped backup of `state_5.sqlite` before writing.
- The script validates `session_id`, checks for `sqlite3`, and verifies that the target session exists before updating anything.
