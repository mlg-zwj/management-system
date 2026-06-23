import asyncio
import io
import json
import shutil
import sys
import types
import unittest
import zipfile
from datetime import datetime
from pathlib import Path
from unittest.mock import AsyncMock, patch

from sqlalchemy.orm import DeclarativeBase

BACKEND_ROOT = Path(__file__).resolve().parents[1]
WORKSPACE_ROOT = BACKEND_ROOT.parent
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))
sys.argv = [sys.argv[0]]


class _TestBase(DeclarativeBase):
    pass


config_database_stub = types.ModuleType("config.database")
config_database_stub.Base = _TestBase
config_database_stub.AsyncSessionLocal = None
sys.modules["config.database"] = config_database_stub

loguru_stub = types.ModuleType("loguru")
loguru_stub.logger = types.SimpleNamespace(
    info=lambda *args, **kwargs: None,
    error=lambda *args, **kwargs: None,
    warning=lambda *args, **kwargs: None,
    debug=lambda *args, **kwargs: None,
    exception=lambda *args, **kwargs: None,
    add=lambda *args, **kwargs: None,
    remove=lambda *args, **kwargs: None,
)
sys.modules["loguru"] = loguru_stub

log_util_stub = types.ModuleType("utils.log_util")
log_util_stub.logger = loguru_stub.logger
sys.modules["utils.log_util"] = log_util_stub

from module_admin.dao.part_dao import PartDao
from module_admin.service.external_hours_lookup_service import ExternalHoursLookupService
from module_admin.service.mold_service import MoldService
from module_admin.service.part_service import PartService
from module_admin.service.mold_import_task_service import MoldImportTaskService


class _FakeUploadFile:
    def __init__(self, filename: str, contents: bytes):
        self.filename = filename
        self._contents = contents

    async def read(self):
        return self._contents

    async def close(self):
        return None


class _FakeDb:
    def __init__(self):
        self.rollback_count = 0
        self.commit_count = 0

    async def rollback(self):
        self.rollback_count += 1

    async def commit(self):
        self.commit_count += 1


class _ExpiringTask:
    def __init__(self, **kwargs):
        object.__setattr__(self, "_data", dict(kwargs))
        object.__setattr__(self, "_expired", False)

    def expire(self):
        object.__setattr__(self, "_expired", True)

    def __getattr__(self, item):
        data = object.__getattribute__(self, "_data")
        if item not in data:
            raise AttributeError(item)
        if object.__getattribute__(self, "_expired"):
            raise AssertionError(f"expired attr accessed: {item}")
        return data[item]


def _build_zip_bytes(top_level_name: str) -> bytes:
    payload = {
        "meta_data": {"processing": "CNC粗->钻孔", "workpiece_name": "TEST-PART"},
        "batch_meta": {"volume_data": {"length_mm": 10, "width_mm": 20, "height_mm": 30}},
    }
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as zip_file:
        zip_file.writestr(
            f"{top_level_name}/06_CAM/Engineering_Order_Data/JSON数据_Enriched/TEST-PART-MTESTIMPORT-P1.json",
            json.dumps(payload),
        )
        zip_file.writestr(
            f"{top_level_name}/07_Output/Engineering_Sheets/.keep",
            "sheet",
        )
        zip_file.writestr(
            f"{top_level_name}/07_Output/NC_Code/.keep",
            "nc",
        )
    return buffer.getvalue()


class MoldImportTaskServiceTestCase(unittest.IsolatedAsyncioTestCase):
    async def test_create_import_task_initializes_pending_stage_before_first_part(self):
        fake_db = _FakeDb()

        async def _fake_add_task(_db, task_model):
            return types.SimpleNamespace(**task_model.model_dump())

        with patch(
            "module_admin.service.mold_import_task_service.MoldImportTaskDao.add_task_dao",
            AsyncMock(side_effect=_fake_add_task),
        ):
            task = await MoldImportTaskService.create_import_task_services(
                fake_db,
                mold_id=101,
                mold_no="MTESTIMPORT-P1",
                zip_file_name="MTESTIMPORT-P1.zip",
                workspace_root=str(WORKSPACE_ROOT / "output" / "MTESTIMPORT-P1"),
                total_json_files=66,
                skeleton_created_count=66,
                current_user_id=1,
            )

        self.assertEqual(task.status, "part_enriching")
        self.assertEqual(task.current_stage, "pending")
        self.assertEqual(task.processed_part_count, 0)
        self.assertEqual(task.generated_work_order_count, 0)

    async def test_import_mold_zip_returns_task_payload_and_does_not_run_full_part_import_inline(self):
        top_level_name = "MTESTIMPORT-P1-20260428"
        fake_db = _FakeDb()
        fake_upload = _FakeUploadFile(f"{top_level_name}.zip", _build_zip_bytes(top_level_name))
        persisted_root = WORKSPACE_ROOT / "output" / top_level_name

        try:
            with (
                patch.object(
                    MoldService,
                    "_upsert_import_mold",
                    AsyncMock(return_value=({"id": 101, "mold_no": "MTESTIMPORT-P1", "mold_name": "MTESTIMPORT-P1"}, "created")),
                ),
                patch("module_admin.service.mold_service.MoldDao.edit_mold_dao", AsyncMock()),
                patch.object(
                    PartService,
                    "import_part_json_skeleton_bytes_services",
                    AsyncMock(return_value={"action": "created", "partId": 1, "partNo": "TEST-PART", "importStatus": "skeleton_only"}),
                ),
                patch.object(
                    PartService,
                    "import_part_json_bytes_services",
                    AsyncMock(return_value={"action": "created", "partId": 1, "partNo": "TEST-PART"}),
                ) as full_import_mock,
                patch.object(
                    MoldImportTaskService,
                    "create_import_task_services",
                    AsyncMock(
                        return_value=types.SimpleNamespace(
                            task_id="task-001",
                            mold_id=101,
                            mold_no="MTESTIMPORT-P1",
                            status="part_enriching",
                            total_json_files=1,
                            skeleton_created_count=1,
                        )
                    ),
                ),
                patch.object(MoldImportTaskService, "start_import_task", return_value=None),
            ):
                result = await MoldService.import_mold_zip_services(fake_db, fake_upload, current_user_id=1, project_id=None)

            self.assertIn("taskId", result)
            self.assertEqual(result["moldId"], 101)
            self.assertEqual(result["moldNo"], "MTESTIMPORT-P1")
            self.assertEqual(result["totalJsonFiles"], 1)
            self.assertEqual(result["status"], "part_enriching")
            full_import_mock.assert_not_awaited()
        finally:
            if persisted_root.exists():
                shutil.rmtree(persisted_root, ignore_errors=True)

    async def test_import_part_json_skeleton_creates_part_without_external_lookup(self):
        fake_db = _FakeDb()
        payload = {
            "meta_data": {"processing": "CNC粗->钻孔", "workpiece_name": "TEST-PART"},
            "batch_meta": {"volume_data": {"length_mm": 10, "width_mm": 20, "height_mm": 30}},
        }
        mold = types.SimpleNamespace(id=9, mold_no="MTESTIMPORT-P1")
        created_part = types.SimpleNamespace(id=11)

        with (
            patch.object(PartService, "_parse_json_filename", return_value=("TEST-PART", "MTESTIMPORT-P1")),
            patch.object(PartService, "_resolve_mold_by_import_no", AsyncMock(return_value=mold)),
            patch.object(PartDao, "get_part_by_mold_and_part_no", AsyncMock(return_value=None)),
            patch.object(PartDao, "add_part_dao", AsyncMock(return_value=created_part)),
            patch.object(PartService, "validate_part_uniqueness", AsyncMock()),
            patch.object(ExternalHoursLookupService, "get_part_operation_hours", AsyncMock()) as external_lookup_mock,
        ):
            result = await PartService.import_part_json_skeleton_bytes_services(
                fake_db,
                filename="TEST-PART-MTESTIMPORT-P1.json",
                contents=json.dumps(payload).encode("utf-8"),
                current_user_id=1,
            )

        self.assertEqual(result["action"], "created")
        self.assertEqual(result["partId"], 11)
        self.assertEqual(result["partNo"], "TEST-PART")
        self.assertEqual(result["importStatus"], "skeleton_only")
        external_lookup_mock.assert_not_awaited()

    async def test_launch_mold_recheck_creates_new_background_task(self):
        workspace_root = WORKSPACE_ROOT / "output" / "MRECHECK-P1"
        json_root = workspace_root / "06_CAM" / "Engineering_Order_Data" / "JSON数据_Enriched"
        json_root.mkdir(parents=True, exist_ok=True)
        (json_root / "TEST-PART-MRECHECK-P1.json").write_text("{}", encoding="utf-8")

        mold = types.SimpleNamespace(id=301, mold_no="MRECHECK-P1", last_import_task_id="task-old")
        previous_task = types.SimpleNamespace(
            task_id="task-old",
            mold_id=301,
            mold_no="MRECHECK-P1",
            zip_file_name="MRECHECK-P1.zip",
            workspace_root=str(workspace_root),
        )

        try:
            with (
                patch("module_admin.service.mold_import_task_service.MoldDao.get_mold_by_id", AsyncMock(return_value=mold)),
                patch("module_admin.service.mold_import_task_service.MoldImportTaskDao.get_task_by_task_id", AsyncMock(return_value=previous_task)),
                patch("module_admin.service.mold_import_task_service.MoldDao.edit_mold_dao", AsyncMock()),
                patch.object(
                    MoldImportTaskService,
                    "create_import_task_services",
                    AsyncMock(
                        return_value=types.SimpleNamespace(
                            task_id="task-new",
                            mold_id=301,
                            mold_no="MRECHECK-P1",
                            status="part_enriching",
                            total_json_files=1,
                            skeleton_created_count=1,
                        )
                    ),
                ),
                patch.object(MoldImportTaskService, "start_import_task", return_value=None) as start_task_mock,
            ):
                result = await MoldImportTaskService.launch_mold_recheck_services(_FakeDb(), mold_id=301, current_user_id=1)

            self.assertEqual(result["taskId"], "task-new")
            self.assertEqual(result["moldId"], 301)
            start_task_mock.assert_called_once_with("task-new")
        finally:
            if workspace_root.exists():
                shutil.rmtree(workspace_root, ignore_errors=True)

    async def test_retry_import_task_creates_new_background_task(self):
        workspace_root = WORKSPACE_ROOT / "output" / "MRETRY-P1"
        json_root = workspace_root / "06_CAM" / "Engineering_Order_Data" / "JSON数据_Enriched"
        json_root.mkdir(parents=True, exist_ok=True)
        (json_root / "TEST-PART-MRETRY-P1.json").write_text("{}", encoding="utf-8")

        previous_task = types.SimpleNamespace(
            task_id="task-old",
            mold_id=401,
            mold_no="MRETRY-P1",
            zip_file_name="MRETRY-P1.zip",
            workspace_root=str(workspace_root),
        )

        try:
            with (
                patch("module_admin.service.mold_import_task_service.MoldImportTaskDao.get_task_by_task_id", AsyncMock(return_value=previous_task)),
                patch("module_admin.service.mold_import_task_service.MoldDao.edit_mold_dao", AsyncMock()),
                patch.object(
                    MoldImportTaskService,
                    "create_import_task_services",
                    AsyncMock(
                        return_value=types.SimpleNamespace(
                            task_id="task-retry",
                            mold_id=401,
                            mold_no="MRETRY-P1",
                            status="part_enriching",
                            total_json_files=1,
                            skeleton_created_count=1,
                        )
                    ),
                ),
                patch.object(MoldImportTaskService, "start_import_task", return_value=None) as start_task_mock,
            ):
                result = await MoldImportTaskService.retry_import_task_services(_FakeDb(), task_id="task-old", current_user_id=1)

            self.assertEqual(result["taskId"], "task-retry")
            self.assertEqual(result["moldNo"], "MRETRY-P1")
            start_task_mock.assert_called_once_with("task-retry")
        finally:
            if workspace_root.exists():
                shutil.rmtree(workspace_root, ignore_errors=True)

    async def test_resume_incomplete_tasks_restarts_unfinished_background_jobs(self):
        incomplete_tasks = [
            types.SimpleNamespace(task_id="task-a"),
            types.SimpleNamespace(task_id="task-b"),
        ]
        with (
            patch("module_admin.service.mold_import_task_service.AsyncSessionLocal") as session_factory_mock,
            patch("module_admin.service.mold_import_task_service.MoldImportTaskDao.get_incomplete_tasks", AsyncMock(return_value=incomplete_tasks)),
            patch.object(MoldImportTaskService, "start_import_task", return_value=None) as start_task_mock,
        ):
            session_factory_mock.return_value.__aenter__ = AsyncMock(return_value=object())
            session_factory_mock.return_value.__aexit__ = AsyncMock(return_value=None)
            resumed_count = await MoldImportTaskService.resume_incomplete_tasks()

        self.assertEqual(resumed_count, 2)
        start_task_mock.assert_any_call("task-a")
        start_task_mock.assert_any_call("task-b")

    async def test_resume_incomplete_tasks_skips_alive_threads(self):
        incomplete_tasks = [
            types.SimpleNamespace(task_id="task-a"),
            types.SimpleNamespace(task_id="task-b"),
        ]

        class _AliveThread:
            def is_alive(self):
                return True

        MoldImportTaskService.RUNNING_TASKS["task-a"] = _AliveThread()
        try:
            with (
                patch("module_admin.service.mold_import_task_service.AsyncSessionLocal") as session_factory_mock,
                patch("module_admin.service.mold_import_task_service.MoldImportTaskDao.get_incomplete_tasks", AsyncMock(return_value=incomplete_tasks)),
                patch.object(MoldImportTaskService, "start_import_task", return_value=None) as start_task_mock,
            ):
                session_factory_mock.return_value.__aenter__ = AsyncMock(return_value=object())
                session_factory_mock.return_value.__aexit__ = AsyncMock(return_value=None)
                resumed_count = await MoldImportTaskService.resume_incomplete_tasks()

            self.assertEqual(resumed_count, 1)
            start_task_mock.assert_called_once_with("task-b")
        finally:
            MoldImportTaskService.RUNNING_TASKS.clear()

    async def test_resume_incomplete_tasks_only_restarts_latest_task_per_mold(self):
        incomplete_tasks = [
            types.SimpleNamespace(task_id="task-old", mold_id=100, mold_no="M-A", id=1, created_at=datetime(2026, 4, 28, 19, 0, 0)),
            types.SimpleNamespace(task_id="task-new", mold_id=100, mold_no="M-A", id=2, created_at=datetime(2026, 4, 28, 19, 5, 0)),
            types.SimpleNamespace(task_id="task-b", mold_id=200, mold_no="M-B", id=3, created_at=datetime(2026, 4, 28, 19, 10, 0)),
        ]

        with (
            patch("module_admin.service.mold_import_task_service.AsyncSessionLocal") as session_factory_mock,
            patch("module_admin.service.mold_import_task_service.MoldImportTaskDao.get_incomplete_tasks", AsyncMock(return_value=incomplete_tasks)),
            patch.object(MoldImportTaskService, "start_import_task", return_value=None) as start_task_mock,
        ):
            session_factory_mock.return_value.__aenter__ = AsyncMock(return_value=object())
            session_factory_mock.return_value.__aexit__ = AsyncMock(return_value=None)
            resumed_count = await MoldImportTaskService.resume_incomplete_tasks()

        self.assertEqual(resumed_count, 2)
        start_task_mock.assert_any_call("task-new")
        start_task_mock.assert_any_call("task-b")
        started_task_ids = {call.args[0] for call in start_task_mock.call_args_list}
        self.assertNotIn("task-old", started_task_ids)

    async def test_start_import_task_uses_background_thread(self):
        MoldImportTaskService.RUNNING_TASKS.clear()

        class _FakeAsyncTask:
            def __init__(self):
                self._done = False
                self._callbacks = []

            def add_done_callback(self, callback):
                self._callbacks.append(callback)

            def done(self):
                return self._done

        fake_task = _FakeAsyncTask()

        def _fake_create_task(coro, name=None):
            coro.close()
            return fake_task

        with patch("module_admin.service.mold_import_task_service.asyncio.create_task", side_effect=_fake_create_task):
            MoldImportTaskService.start_import_task("task-thread")

        self.assertIn("task-thread", MoldImportTaskService.RUNNING_TASKS)
        self.assertFalse(MoldImportTaskService.RUNNING_TASKS["task-thread"].done())

    async def test_run_import_task_uses_snapshot_after_first_heartbeat_commit(self):
        fake_db = _FakeDb()
        task = _ExpiringTask(
            task_id="task-expire",
            mold_id=901,
            mold_no="MTESTIMPORT-P1",
            status="part_enriching",
            workspace_root=str(WORKSPACE_ROOT / "output" / "MTESTIMPORT-P1"),
            total_json_files=1,
            skeleton_created_count=1,
            processed_part_count=0,
            success_part_count=0,
            failed_part_count=0,
            part_failures_json=None,
            started_at=None,
            created_by=1,
        )
        heartbeat_stages = []

        async def _heartbeat_side_effect(*args, **kwargs):
            stage = kwargs.get("stage")
            heartbeat_stages.append(stage)
            if stage == "preparing_workspace":
                task.expire()
                return None
            raise asyncio.CancelledError()

        with (
            patch("module_admin.service.mold_import_task_service.AsyncSessionLocal") as session_factory_mock,
            patch("module_admin.service.mold_import_task_service.MoldImportTaskDao.get_task_by_task_id", AsyncMock(return_value=task)),
            patch("module_admin.service.mold_import_task_service.MoldDao.edit_mold_dao", AsyncMock()) as edit_mold_mock,
            patch.object(MoldImportTaskService, "_update_task_heartbeat", AsyncMock(side_effect=_heartbeat_side_effect)),
        ):
            session_factory_mock.return_value.__aenter__ = AsyncMock(return_value=fake_db)
            session_factory_mock.return_value.__aexit__ = AsyncMock(return_value=None)
            with self.assertRaises(asyncio.CancelledError):
                await MoldImportTaskService._run_import_task("task-expire")

        self.assertEqual(heartbeat_stages[:2], ["preparing_workspace", "resolving_json_root"])
        payload = edit_mold_mock.await_args.args[1]
        self.assertEqual(payload["id"], 901)
        self.assertEqual(payload["last_import_task_id"], "task-expire")

    async def test_run_import_task_resets_progress_counters_when_resuming_same_task(self):
        workspace_root = WORKSPACE_ROOT / "output" / "MRESUME-P1"
        json_root = workspace_root / "06_CAM" / "Engineering_Order_Data" / "JSON鏁版嵁_Enriched"
        sheet_root = workspace_root / "07_Output" / "Engineering_Sheets"
        nc_root = workspace_root / "07_Output" / "NC_Code"
        json_root.mkdir(parents=True, exist_ok=True)
        sheet_root.mkdir(parents=True, exist_ok=True)
        nc_root.mkdir(parents=True, exist_ok=True)
        json_file = json_root / "TEST-PART-MRESUME-P1.json"
        json_file.write_text("{}", encoding="utf-8")

        fake_db = _FakeDb()
        task = types.SimpleNamespace(
            task_id="task-resume",
            mold_id=902,
            mold_no="MRESUME-P1",
            status="part_enriching",
            workspace_root=str(workspace_root),
            total_json_files=66,
            skeleton_created_count=66,
            processed_part_count=34,
            success_part_count=34,
            failed_part_count=0,
            part_failures_json=None,
            started_at=datetime(2026, 4, 28, 20, 0, 0),
            created_by=1,
        )
        processed_payload = {}

        async def _heartbeat_side_effect(*args, **kwargs):
            stage = kwargs.get("stage")
            extra_payload = kwargs.get("extra_payload") or {}
            if stage == "part_enriching" and extra_payload:
                processed_payload.update(extra_payload)
                raise asyncio.CancelledError()
            return None

        try:
            with (
                patch("module_admin.service.mold_import_task_service.AsyncSessionLocal") as session_factory_mock,
                patch("module_admin.service.mold_import_task_service.MoldImportTaskDao.get_task_by_task_id", AsyncMock(return_value=task)),
                patch("module_admin.service.mold_import_task_service.MoldDao.edit_mold_dao", AsyncMock()),
                patch.object(MoldImportTaskService, "_update_task_heartbeat", AsyncMock(side_effect=_heartbeat_side_effect)),
                patch("module_admin.service.mold_service.MoldService._resolve_json_root", return_value=json_root),
                patch("module_admin.service.mold_service.MoldService._collect_json_files", return_value=[json_file]),
                patch("module_admin.service.program_sheet_check_service.ProgramSheetCheckService.build_file_lookup_index", return_value={}),
                patch("module_admin.service.program_sheet_check_service.ProgramSheetCheckService.build_directory_lookup_index", return_value={}),
                patch.object(PartService, "import_part_json_bytes_services", AsyncMock(return_value={"action": "updated"})),
            ):
                session_factory_mock.return_value.__aenter__ = AsyncMock(return_value=fake_db)
                session_factory_mock.return_value.__aexit__ = AsyncMock(return_value=None)
                with self.assertRaises(asyncio.CancelledError):
                    await MoldImportTaskService._run_import_task("task-resume")

            self.assertEqual(processed_payload["processed_part_count"], 1)
            self.assertEqual(processed_payload["success_part_count"], 1)
            self.assertEqual(processed_payload["failed_part_count"], 0)
        finally:
            if workspace_root.exists():
                shutil.rmtree(workspace_root, ignore_errors=True)

    async def test_update_task_heartbeat_writes_stage_and_current_part(self):
        fake_db = _FakeDb()

        with patch(
            "module_admin.service.mold_import_task_service.MoldImportTaskDao.edit_task_by_task_id",
            AsyncMock(),
        ) as edit_task_mock:
            await MoldImportTaskService._update_task_heartbeat(
                fake_db,
                task_id="task-heartbeat",
                stage="building_sheet_index",
                current_part_no="DIE-07",
                error_summary="testing",
                updated_by=1,
            )

        edit_task_mock.assert_awaited_once()
        kwargs = edit_task_mock.await_args.args[2]
        self.assertEqual(kwargs["current_stage"], "building_sheet_index")
        self.assertEqual(kwargs["current_part_no"], "DIE-07")
        self.assertEqual(kwargs["error_summary"], "testing")
        self.assertEqual(fake_db.commit_count, 1)

    async def test_watch_incomplete_tasks_invokes_resume_loop(self):
        resume_mock = AsyncMock(side_effect=[1, asyncio.CancelledError()])
        with patch.object(MoldImportTaskService, "resume_incomplete_tasks", resume_mock):
            with self.assertRaises(asyncio.CancelledError):
                await MoldImportTaskService.watch_incomplete_tasks(interval_seconds=0)

        self.assertGreaterEqual(resume_mock.await_count, 1)


if __name__ == "__main__":
    unittest.main()
