"""设计导入中的修模图上报流程。"""

from __future__ import annotations

import asyncio
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from backend.app.modules.procurement.adapters import design_import_payloads
from backend.app.modules.procurement.adapters import design_import_presentation
from backend.app.modules.procurement.handlers import design_import_transitions
from backend.app.services.session_state import SessionSnapshot


async def upload_procurement_mold_repair(
    *,
    snapshot: SessionSnapshot,
    trace_id: str,
    base_url: str,
    token: str,
    file_path: Path,
    original_filename: str,
    timeout: float,
    deps: Any,
) -> Any:
    try:
        result = await asyncio.to_thread(
            deps.upload_mold_repair_drawing,
            base_url=base_url,
            token=token,
            timeout=timeout,
            file_path=file_path,
            original_filename=original_filename,
        )
    except Exception as exc:
        return await deps.assistant_only(
            snapshot=snapshot,
            trace_id=trace_id,
            decision="workflow.procurement.design_mold_repair.report_failed",
            assistant_message=deps.procurement_failure_message(exc),
            status=str(snapshot.state.get("status") or "created"),
        )

    state = design_import_payloads.mold_repair_state(
        file_path=file_path,
        original_filename=original_filename,
        result=result,
        created_at=datetime.now(timezone.utc).isoformat(),
    )
    fresh_snapshot = await design_import_transitions.record_mold_repair_reported(
        session_state=deps.session_state,
        publish=deps.publish,
        snapshot=snapshot,
        trace_id=trace_id,
        state=state,
    )
    return await deps.assistant_only(
        snapshot=fresh_snapshot,
        trace_id=trace_id,
        decision="workflow.procurement.design_mold_repair.reported",
        assistant_message=design_import_presentation.mold_repair_message(state),
        status="procurement_design_mold_repair_reported",
        widgets=[design_import_presentation.mold_repair_widget(state)],
    )
