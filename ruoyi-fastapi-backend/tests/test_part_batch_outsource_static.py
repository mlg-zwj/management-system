from pathlib import Path


BACKEND_ROOT = Path(__file__).resolve().parents[1]


def test_part_batch_outsource_contract_is_wired():
    vo_source = (BACKEND_ROOT / "module_admin" / "entity" / "vo" / "part_vo.py").read_text(encoding="utf-8")
    controller_source = (
        BACKEND_ROOT / "module_admin" / "controller" / "part_controller.py"
    ).read_text(encoding="utf-8")
    service_source = (BACKEND_ROOT / "module_admin" / "service" / "part_service.py").read_text(encoding="utf-8")

    assert "class PartOutsourceBatchLaunchModel" in vo_source
    assert "part_ids: list[int]" in vo_source
    assert "'/batch-launch-part-outsource'" in controller_source
    assert "PartService.batch_launch_part_outsource_project_services" in controller_source
    assert "async def batch_launch_part_outsource_project_services" in service_source
    assert "launch_part_outsource_project_services(db, part_id, current_user_id)" in service_source
    assert "PART_STATUS_OUTSOURCING = 'outsourcing'" in service_source
    assert "async def _mark_part_outsourcing" in service_source
    assert "status=cls.PART_STATUS_OUTSOURCING" in service_source
    assert "'createdCount'" in service_source
    assert "'existingCount'" in service_source
    assert "'failedCount'" in service_source
