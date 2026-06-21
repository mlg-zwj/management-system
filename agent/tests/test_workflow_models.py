from __future__ import annotations

from pathlib import Path

from backend.app.db.models.workflow import WorkflowEvent, WorkflowInstance, WorkflowStep


def test_workflow_models_define_instance_and_step_tables() -> None:
    instance_columns = WorkflowInstance.__table__.columns
    step_columns = WorkflowStep.__table__.columns

    assert WorkflowInstance.__tablename__ == "workflow_instances"
    assert WorkflowStep.__tablename__ == "workflow_steps"
    assert WorkflowEvent.__tablename__ == "workflow_events"
    assert "workflow_key" in instance_columns
    assert "current_step_key" in instance_columns
    assert "owner_role_key" in instance_columns
    assert "workflow_instance_id" in step_columns
    assert "step_key" in step_columns
    assert "assignee_partner_id" in step_columns
    assert "event_type" in WorkflowEvent.__table__.columns
    assert "workflow_step_id" in WorkflowEvent.__table__.columns


def test_agent_task_platform_migration_creates_workflow_tables() -> None:
    migration = (
        Path(__file__).resolve().parents[1]
        / "backend"
        / "app"
        / "db"
        / "migrations"
        / "versions"
        / "0007_workflow_platform.py"
    ).read_text(encoding="utf-8")

    assert 'op.create_table(\n        "workflow_instances"' in migration
    assert 'op.create_table(\n        "workflow_steps"' in migration
    assert '"workflow_instance_id"' in migration
    assert '"ix_workflow_instances_source"' in migration
    assert '"ix_workflow_steps_instance_step"' in migration


def test_workflow_event_migration_creates_event_table() -> None:
    migration = (
        Path(__file__).resolve().parents[1]
        / "backend"
        / "app"
        / "db"
        / "migrations"
        / "versions"
        / "0008_workflow_events.py"
    ).read_text(encoding="utf-8")

    assert 'op.create_table(\n        "workflow_events"' in migration
    assert '"workflow_instance_id"' in migration
    assert '"workflow_step_id"' in migration
    assert '"ix_workflow_events_instance_created"' in migration
