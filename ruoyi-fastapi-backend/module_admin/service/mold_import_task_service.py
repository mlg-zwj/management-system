import asyncio
import json
from datetime import datetime
from pathlib import Path
from uuid import uuid4

from config.database import AsyncSessionLocal
from module_admin.dao.mold_dao import MoldDao
from module_admin.dao.mold_import_task_dao import MoldImportTaskDao
from module_admin.dao.part_dao import PartDao
from exceptions.exception import ServiceException
from module_admin.entity.vo.mold_import_task_vo import (
    MoldImportTaskLaunchResultModel,
    MoldImportTaskModel,
    MoldImportTaskProgressModel,
)
from module_admin.service.material_requirement_service import MaterialRequirementService
from module_admin.service.part_service import PartService
from utils.log_util import logger


class MoldImportTaskService:
    RUNNING_TASKS: dict[str, asyncio.Task] = {}

    @classmethod
    async def create_import_task_services(
        cls,
        db,
        *,
        mold_id: int,
        mold_no: str,
        zip_file_name: str,
        workspace_root: str,
        total_json_files: int,
        skeleton_created_count: int,
        current_user_id: int,
    ) -> MoldImportTaskModel:
        task_model = MoldImportTaskModel(
            task_id=uuid4().hex,
            mold_id=mold_id,
            mold_no=mold_no,
            status='part_enriching',
            zip_file_name=zip_file_name,
            workspace_root=workspace_root,
            total_json_files=total_json_files,
            skeleton_created_count=skeleton_created_count,
            processed_part_count=0,
            success_part_count=0,
            failed_part_count=0,
            generated_work_order_count=0,
            current_stage='pending',
            created_by=current_user_id,
            updated_by=current_user_id,
        )
        db_task = await MoldImportTaskDao.add_task_dao(db, task_model)
        return MoldImportTaskModel.model_validate(db_task)

    @classmethod
    def start_import_task(cls, task_id: str) -> None:
        running_task = cls.RUNNING_TASKS.get(task_id)
        if cls._is_task_running(running_task):
            return
        task = asyncio.create_task(cls._run_import_task(task_id), name=f'mold-import-{task_id[:8]}')
        cls.RUNNING_TASKS[task_id] = task
        task.add_done_callback(lambda _: cls.RUNNING_TASKS.pop(task_id, None))

    @classmethod
    async def resume_incomplete_tasks(cls) -> int:
        resumed_count = 0
        async with AsyncSessionLocal() as db:
            tasks = await MoldImportTaskDao.get_incomplete_tasks(db)
        for task in cls._select_latest_incomplete_tasks(tasks):
            task_id = str(getattr(task, 'task_id', '') or '')
            if not task_id:
                continue
            running_task = cls.RUNNING_TASKS.get(task_id)
            if cls._is_task_running(running_task):
                continue
            cls.start_import_task(task_id)
            resumed_count += 1
        if resumed_count:
            logger.info('恢复未完成模具导入任务 {} 个', resumed_count)
        return resumed_count

    @classmethod
    def _select_latest_incomplete_tasks(cls, tasks: list) -> list:
        latest_by_mold: dict[str, object] = {}
        mold_order: list[str] = []
        for task in tasks or []:
            mold_key = str(getattr(task, 'mold_id', '') or getattr(task, 'mold_no', '') or getattr(task, 'task_id', ''))
            if mold_key not in latest_by_mold:
                latest_by_mold[mold_key] = task
                mold_order.append(mold_key)
                continue
            latest_by_mold[mold_key] = cls._pick_newer_task(latest_by_mold[mold_key], task)
        return [latest_by_mold[key] for key in mold_order]

    @classmethod
    def _pick_newer_task(cls, left, right):
        left_created_at = getattr(left, 'created_at', None)
        right_created_at = getattr(right, 'created_at', None)
        if left_created_at and right_created_at:
            if right_created_at > left_created_at:
                return right
            if left_created_at > right_created_at:
                return left

        left_id = int(getattr(left, 'id', 0) or 0)
        right_id = int(getattr(right, 'id', 0) or 0)
        if right_id >= left_id:
            return right
        return left

    @staticmethod
    def _is_task_running(task) -> bool:
        if task is None:
            return False
        if hasattr(task, 'done'):
            try:
                return not task.done()
            except Exception:
                return False
        if hasattr(task, 'is_alive'):
            try:
                return task.is_alive()
            except Exception:
                return False
        return False

    @classmethod
    async def watch_incomplete_tasks(cls, interval_seconds: int = 3) -> None:
        while True:
            await cls.resume_incomplete_tasks()
            await asyncio.sleep(interval_seconds)

    @classmethod
    async def get_import_task_progress_services(cls, db, task_id: str) -> MoldImportTaskProgressModel | None:
        task = await MoldImportTaskDao.get_task_by_task_id(db, task_id)
        return cls._build_progress_model(task) if task else None

    @classmethod
    async def launch_mold_recheck_services(cls, db, mold_id: int, current_user_id: int) -> dict:
        mold = await MoldDao.get_mold_by_id(db, mold_id)
        if mold is None:
            raise ServiceException('关联模具不存在')

        source_task = await cls._resolve_reusable_task_by_mold_id(
            db,
            mold_id,
            preferred_task_id=str(getattr(mold, 'last_import_task_id', '') or ''),
        )
        json_files = await cls._collect_json_files_from_workspace(source_task.workspace_root)
        now = datetime.now()
        task_model = await cls.create_import_task_services(
            db,
            mold_id=int(getattr(source_task, 'mold_id', 0) or 0),
            mold_no=str(getattr(source_task, 'mold_no', '') or ''),
            zip_file_name=str(getattr(source_task, 'zip_file_name', '') or ''),
            workspace_root=str(getattr(source_task, 'workspace_root', '') or ''),
            total_json_files=len(json_files),
            skeleton_created_count=len(json_files),
            current_user_id=current_user_id,
        )
        await MoldDao.edit_mold_dao(
            db,
            {
                'id': mold_id,
                'import_status': 'part_enriching',
                'last_import_task_id': task_model.task_id,
                'last_import_at': now,
            },
        )
        await db.commit()
        cls.start_import_task(str(task_model.task_id))
        return cls.build_launch_result(task_model)

    @classmethod
    async def retry_import_task_services(cls, db, task_id: str, current_user_id: int) -> dict:
        source_task = await MoldImportTaskDao.get_task_by_task_id(db, task_id)
        if source_task is None:
            raise ServiceException('导入任务不存在')

        json_files = await cls._collect_json_files_from_workspace(source_task.workspace_root)
        now = datetime.now()
        task_model = await cls.create_import_task_services(
            db,
            mold_id=int(getattr(source_task, 'mold_id', 0) or 0),
            mold_no=str(getattr(source_task, 'mold_no', '') or ''),
            zip_file_name=str(getattr(source_task, 'zip_file_name', '') or ''),
            workspace_root=str(getattr(source_task, 'workspace_root', '') or ''),
            total_json_files=len(json_files),
            skeleton_created_count=len(json_files),
            current_user_id=current_user_id,
        )
        await MoldDao.edit_mold_dao(
            db,
            {
                'id': getattr(source_task, 'mold_id', None),
                'import_status': 'part_enriching',
                'last_import_task_id': task_model.task_id,
                'last_import_at': now,
            },
        )
        await db.commit()
        cls.start_import_task(str(task_model.task_id))
        return cls.build_launch_result(task_model)

    @classmethod
    def build_launch_result(cls, task: MoldImportTaskModel) -> dict:
        return MoldImportTaskLaunchResultModel(
            task_id=str(task.task_id or ''),
            mold_id=int(task.mold_id or 0),
            mold_no=str(task.mold_no or ''),
            status=str(task.status or 'part_enriching'),
            total_json_files=int(task.total_json_files or 0),
            skeleton_created_count=int(task.skeleton_created_count or 0),
        ).model_dump(by_alias=True)

    @classmethod
    def _build_progress_model(cls, task) -> MoldImportTaskProgressModel:
        return MoldImportTaskProgressModel(
            task_id=str(getattr(task, 'task_id', '') or ''),
            mold_id=int(getattr(task, 'mold_id', 0) or 0),
            mold_no=str(getattr(task, 'mold_no', '') or ''),
            status=str(getattr(task, 'status', '') or ''),
            current_stage=getattr(task, 'current_stage', None),
            current_part_no=getattr(task, 'current_part_no', None),
            total_json_files=int(getattr(task, 'total_json_files', 0) or 0),
            skeleton_created_count=int(getattr(task, 'skeleton_created_count', 0) or 0),
            processed_part_count=int(getattr(task, 'processed_part_count', 0) or 0),
            success_part_count=int(getattr(task, 'success_part_count', 0) or 0),
            failed_part_count=int(getattr(task, 'failed_part_count', 0) or 0),
            generated_work_order_count=int(getattr(task, 'generated_work_order_count', 0) or 0),
            error_summary=getattr(task, 'error_summary', None),
            started_at=getattr(task, 'started_at', None),
            finished_at=getattr(task, 'finished_at', None),
        )

    @classmethod
    async def _run_import_task(cls, task_id: str) -> None:
        async with AsyncSessionLocal() as db:
            task = await MoldImportTaskDao.get_task_by_task_id(db, task_id)
            if task is None:
                logger.error('模具导入任务不存在 task_id={}', task_id)
                return

            task_context = cls._snapshot_task_context(task)

            now = datetime.now()
            await cls._update_task_heartbeat(
                db,
                task_id=task_id,
                stage='preparing_workspace',
                updated_by=task_context['created_by'],
                extra_payload={
                    'status': 'part_enriching',
                    'started_at': task_context['started_at'] or now,
                },
            )
            await MoldDao.edit_mold_dao(
                db,
                {
                    'id': task_context['mold_id'],
                    'import_status': 'part_enriching',
                    'last_import_task_id': task_id,
                    'last_import_at': now,
                },
            )
            await db.commit()

            try:
                from module_admin.service.mold_service import MoldService
                from module_admin.service.program_sheet_check_service import ProgramSheetCheckService

                workspace_root = Path(task_context['workspace_root']).resolve()
                await cls._update_task_heartbeat(
                    db,
                    task_id=task_id,
                    stage='resolving_json_root',
                    updated_by=task_context['created_by'],
                )
                json_root = MoldService._resolve_json_root(workspace_root)
                sheet_root = workspace_root / '07_Output' / 'Engineering_Sheets'
                nc_root = workspace_root / '07_Output' / 'NC_Code'

                if json_root is None or not json_root.exists():
                    raise ValueError(f'导入任务工作区缺少 JSON 目录: {workspace_root}')

                await cls._update_task_heartbeat(
                    db,
                    task_id=task_id,
                    stage='collecting_json_files',
                    updated_by=task_context['created_by'],
                )
                json_files = MoldService._collect_json_files(json_root)
                await cls._update_task_heartbeat(
                    db,
                    task_id=task_id,
                    stage='building_sheet_index',
                    updated_by=task_context['created_by'],
                )
                program_sheet_lookup_index = ProgramSheetCheckService.build_file_lookup_index(
                    sheet_root,
                    '*.xlsx',
                    '*.xlsm',
                )
                await cls._update_task_heartbeat(
                    db,
                    task_id=task_id,
                    stage='building_nc_index',
                    updated_by=task_context['created_by'],
                )
                program_nc_directory_index = ProgramSheetCheckService.build_directory_lookup_index(nc_root)
                program_nc_program_lookup_cache: dict[str, dict[str, str]] = {}
                await cls._update_task_heartbeat(
                    db,
                    task_id=task_id,
                    stage='awaiting_first_part',
                    updated_by=task_context['created_by'],
                )

                failures = []
                success_count = 0
                failed_count = 0
                processed_count = 0

                for json_file in json_files:
                    part_no, _ = PartService._parse_json_filename(json_file.name)
                    await cls._update_task_heartbeat(
                        db,
                        task_id=task_id,
                        stage='part_enriching',
                        current_part_no=part_no,
                        updated_by=task_context['created_by'],
                    )

                    try:
                        await PartService.import_part_json_bytes_services(
                            db,
                            filename=json_file.name,
                            contents=json_file.read_bytes(),
                            current_user_id=task_context['created_by'],
                            program_sheet_root=str(sheet_root) if sheet_root.exists() else None,
                            program_nc_root=str(nc_root) if nc_root.exists() else None,
                            program_sheet_lookup_index=program_sheet_lookup_index,
                            program_nc_directory_index=program_nc_directory_index,
                            program_nc_program_lookup_cache=program_nc_program_lookup_cache,
                            import_task_id=task_id,
                        )
                        success_count += 1
                    except Exception as exc:
                        await db.rollback()
                        failed_count += 1
                        failures.append({'partNo': part_no, 'filename': json_file.name, 'message': str(exc)})
                        await cls._mark_part_failed(
                            db,
                            mold_id=task_context['mold_id'],
                            part_no=part_no,
                            task_id=task_id,
                            error_message=str(exc),
                        )

                    processed_count += 1
                    await cls._update_task_heartbeat(
                        db,
                        task_id=task_id,
                        stage='part_enriching',
                        current_part_no=part_no,
                        error_summary=failures[-1]['message'] if failures else None,
                        updated_by=task_context['created_by'],
                        extra_payload={
                            'processed_part_count': processed_count,
                            'success_part_count': success_count,
                            'failed_part_count': failed_count,
                            'part_failures_json': json.dumps(failures, ensure_ascii=False) if failures else None,
                        },
                    )

                await cls._update_task_heartbeat(
                    db,
                    task_id=task_id,
                    stage='requirement_syncing',
                    current_part_no=None,
                    updated_by=task_context['created_by'],
                    extra_payload={'status': 'requirement_syncing'},
                )
                await MoldDao.edit_mold_dao(
                    db,
                    {
                        'id': task_context['mold_id'],
                        'import_status': 'requirement_syncing',
                        'last_import_task_id': task_id,
                    },
                )
                await db.commit()

                requirement_sync_error = None
                try:
                    await MaterialRequirementService.sync_shared_group_requirements_by_mold_services(
                        db,
                        task_context['mold_id'],
                        task_context['created_by'],
                    )
                except Exception as exc:
                    await db.rollback()
                    requirement_sync_error = str(exc)

                final_status = 'completed'
                if requirement_sync_error or failed_count > 0:
                    final_status = 'partial_failed'

                finished_at = datetime.now()
                await cls._update_task_heartbeat(
                    db,
                    task_id=task_id,
                    stage=final_status,
                    current_part_no=None,
                    error_summary=requirement_sync_error or (failures[-1]['message'] if failures else None),
                    updated_by=task_context['created_by'],
                    extra_payload={
                        'status': final_status,
                        'finished_at': finished_at,
                        'part_failures_json': json.dumps(failures, ensure_ascii=False) if failures else None,
                    },
                )
                await MoldDao.edit_mold_dao(
                    db,
                    {
                        'id': task_context['mold_id'],
                        'import_status': final_status,
                        'last_import_task_id': task_id,
                        'last_import_at': finished_at,
                    },
                )
                await db.commit()
            except Exception as exc:
                await db.rollback()
                logger.exception('模具导入后台任务执行失败 task_id={} error={}', task_id, exc)
                finished_at = datetime.now()
                await cls._update_task_heartbeat(
                    db,
                    task_id=task_id,
                    stage='failed',
                    current_part_no=None,
                    error_summary=str(exc),
                    updated_by=task_context['created_by'],
                    extra_payload={
                        'status': 'failed',
                        'finished_at': finished_at,
                    },
                )
                await MoldDao.edit_mold_dao(
                    db,
                    {
                        'id': task_context['mold_id'],
                        'import_status': 'failed',
                        'last_import_task_id': task_id,
                        'last_import_at': finished_at,
                    },
                )
                await db.commit()

    @classmethod
    def _snapshot_task_context(cls, task) -> dict:
        return {
            'task_id': str(getattr(task, 'task_id', '') or ''),
            'mold_id': int(getattr(task, 'mold_id', 0) or 0),
            'workspace_root': str(getattr(task, 'workspace_root', '') or ''),
            'started_at': getattr(task, 'started_at', None),
            'created_by': int(getattr(task, 'created_by', 0) or 0),
            'processed_part_count': int(getattr(task, 'processed_part_count', 0) or 0),
            'success_part_count': int(getattr(task, 'success_part_count', 0) or 0),
            'failed_part_count': int(getattr(task, 'failed_part_count', 0) or 0),
            'failures': cls._load_failures(task),
        }

    @classmethod
    async def _mark_part_failed(cls, db, *, mold_id: int, part_no: str, task_id: str, error_message: str) -> None:
        part = await PartDao.get_part_by_mold_and_part_no(db, mold_id, part_no, include_deleted=True)
        if part is None:
            return
        await PartDao.edit_part_dao(
            db,
            {
                'id': getattr(part, 'id', None),
                'import_status': 'failed',
                'last_import_task_id': task_id,
                'last_import_error': error_message[:500],
                'last_verified_at': datetime.now(),
            },
        )
        await db.commit()

    @staticmethod
    def _load_failures(task) -> list[dict]:
        raw_value = getattr(task, 'part_failures_json', None)
        if not raw_value:
            return []
        try:
            parsed = json.loads(raw_value)
            return parsed if isinstance(parsed, list) else []
        except json.JSONDecodeError:
            return []

    @classmethod
    async def _resolve_reusable_task_by_mold_id(cls, db, mold_id: int, preferred_task_id: str | None = None):
        source_task = None
        if preferred_task_id:
            source_task = await MoldImportTaskDao.get_task_by_task_id(db, preferred_task_id)
        if source_task is None:
            source_task = await MoldImportTaskDao.get_latest_task_by_mold_id(db, mold_id)
        if source_task is None:
            raise ServiceException('未找到可复用的导入任务工作区')
        return source_task

    @classmethod
    async def _collect_json_files_from_workspace(cls, workspace_root: str | None) -> list[Path]:
        from module_admin.service.mold_service import MoldService

        workspace_path = Path(str(workspace_root or '')).resolve()
        if not workspace_path.exists():
            raise ServiceException(f'导入工作区不存在: {workspace_root}')
        json_root = MoldService._resolve_json_root(workspace_path)
        if json_root is None or not json_root.exists():
            raise ServiceException(f'导入工作区缺少 JSON 目录: {workspace_root}')
        json_files = MoldService._collect_json_files(json_root)
        if not json_files:
            raise ServiceException('导入工作区中未找到可重校验的 JSON 文件')
        return json_files

    @classmethod
    async def _update_task_heartbeat(
        cls,
        db,
        *,
        task_id: str,
        stage: str,
        current_part_no: str | None = None,
        error_summary: str | None = None,
        updated_by: int | None = None,
        extra_payload: dict | None = None,
    ) -> None:
        payload = {
            'current_stage': stage,
            'current_part_no': current_part_no,
            'error_summary': error_summary,
            'updated_by': updated_by,
        }
        if extra_payload:
            payload.update(extra_payload)
        await MoldImportTaskDao.edit_task_by_task_id(db, task_id, payload)
        await db.commit()
