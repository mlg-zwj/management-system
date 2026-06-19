"""设计导入会话状态流转。"""

from __future__ import annotations

from typing import Any

from backend.app.services.session_state import SessionSnapshot


async def record_design_import_parsed(
    *,
    session_state: Any,
    publish: Any,
    snapshot: SessionSnapshot,
    trace_id: str,
    state: dict[str, Any],
) -> SessionSnapshot:
    return await _patch_state_and_publish(
        session_state=session_state,
        publish=publish,
        snapshot=snapshot,
        trace_id=trace_id,
        patch={
            "status": "procurement_design_import_parsed",
            "procurement_design_import": state,
        },
        event="workflow.procurement.design_import_parsed",
        payload=state,
    )


async def record_mold_repair_reported(
    *,
    session_state: Any,
    publish: Any,
    snapshot: SessionSnapshot,
    trace_id: str,
    state: dict[str, Any],
) -> SessionSnapshot:
    return await _patch_state_and_publish(
        session_state=session_state,
        publish=publish,
        snapshot=snapshot,
        trace_id=trace_id,
        patch={
            "status": "procurement_design_mold_repair_reported",
            "procurement_design_mold_repair": state,
        },
        event="workflow.procurement.design_mold_repair_reported",
        payload=state,
    )


async def record_design_import_cancelled(
    *,
    session_state: Any,
    snapshot: SessionSnapshot,
    state: dict[str, Any],
) -> SessionSnapshot:
    await session_state.patch_state(str(snapshot.id), {"procurement_design_import": state})
    return await session_state.get_session(str(snapshot.id))


async def record_design_imported(
    *,
    session_state: Any,
    publish: Any,
    snapshot: SessionSnapshot,
    trace_id: str,
    state: dict[str, Any],
) -> SessionSnapshot:
    return await _patch_state_and_publish(
        session_state=session_state,
        publish=publish,
        snapshot=snapshot,
        trace_id=trace_id,
        patch={
            "status": "procurement_design_imported",
            "procurement_design_import": state,
        },
        event="workflow.procurement.design_imported",
        payload=state,
    )


async def _patch_state_and_publish(
    *,
    session_state: Any,
    publish: Any,
    snapshot: SessionSnapshot,
    trace_id: str,
    patch: dict[str, Any],
    event: str,
    payload: dict[str, Any],
) -> SessionSnapshot:
    await session_state.patch_state(str(snapshot.id), patch)
    fresh_snapshot = await session_state.get_session(str(snapshot.id))
    await publish(
        event,
        snapshot=fresh_snapshot,
        trace_id=trace_id,
        payload=payload,
    )
    return fresh_snapshot
