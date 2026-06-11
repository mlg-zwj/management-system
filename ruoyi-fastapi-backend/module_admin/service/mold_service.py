from collections import defaultdict
from datetime import datetime
from io import BytesIO
from pathlib import Path, PurePosixPath
import re
import shutil
from uuid import uuid4
from zipfile import ZipFile

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from exceptions.exception import ServiceException
from module_admin.dao.bom_dao import BomDao
from module_admin.dao.material_dao import MaterialDao
from module_admin.dao.material_requirement_dao import MaterialRequirementDao
from module_admin.dao.mold_dao import MoldDao
from module_admin.dao.mold_import_task_dao import MoldImportTaskDao
from module_admin.dao.part_dao import PartDao
from module_admin.dao.part_nc_requirement_dao import PartNcRequirementDao
from module_admin.dao.process_dao import ProcessDao
from module_admin.dao.project_dao import ProjectDao
from module_admin.entity.do.mold_do import Mold
from module_admin.entity.vo.mold_vo import DeleteMoldModel, MoldAmountModel, MoldModel, MoldPageQueryModel
from module_admin.service.part_service import PartService
from module_admin.service.program_sheet_check_service import ProgramSheetCheckService
from module_entrust.entity.do.entrust_do import EntrustMold, EntrustPart, EntrustProject


class MoldService:
    ZIP_MOLD_NO_PATTERN = re.compile(r'(M[^-\\\/]+-P\d+)', re.IGNORECASE)
    STANDARD_JSON_DIR_NAME = 'JSON\u6570\u636e_Enriched'
    PROJECT_TYPE_TO_MOLD_TYPE = {
        1: '新模开发',
        2: '备模制作',
        3: '模具改模',
        4: '其他',
    }

    @classmethod
    async def get_mold_list_services(
        cls, db: AsyncSession, query_object: MoldPageQueryModel, is_page: bool = False
    ) -> PageModel | list[MoldModel]:
        return await MoldDao.get_mold_list(db, query_object, is_page)

    @classmethod
    async def add_mold_services(cls, db: AsyncSession, mold: MoldModel) -> None:
        if mold.status is None:
            mold.status = 'designing'
        await cls.sync_relation_fields(db, mold)
        await MoldDao.add_mold_dao(db, mold)
        await db.commit()

    @classmethod
    async def cascade_delete_molds(cls, db: AsyncSession, mold_ids: list[int]) -> None:
        normalized_mold_ids = [int(mold_id) for mold_id in mold_ids if mold_id is not None]
        if not normalized_mold_ids:
            return

        parts = await PartDao.get_parts_by_mold_ids(db, normalized_mold_ids)
        part_ids = [int(part.id) for part in parts if getattr(part, 'id', None) is not None]
        process_ids = cls._extract_process_ids(parts)

        await BomDao.delete_boms_by_mold_ids_hard(db, normalized_mold_ids)
        if part_ids:
            await BomDao.delete_boms_by_part_ids_hard(db, part_ids)
            await PartNcRequirementDao.soft_delete_by_part_ids(db, part_ids)
            await MaterialRequirementDao.hard_delete_by_part_ids(db, part_ids)
            await MaterialDao.delete_by_part_ids(db, part_ids)
        if process_ids:
            await ProcessDao.delete_process_dao(db, process_ids)

        await MoldImportTaskDao.delete_tasks_by_mold_ids(db, normalized_mold_ids)
        await MaterialDao.delete_by_mold_ids(db, normalized_mold_ids)
        await MaterialRequirementDao.hard_delete_by_mold_ids(db, normalized_mold_ids)
        await PartDao.delete_parts_by_mold_ids_hard(db, normalized_mold_ids)
        await MoldDao.delete_mold_amounts_by_relation_ids(db, mold_ids=normalized_mold_ids)
        await MoldDao.delete_mold_dao(db, normalized_mold_ids)

    @classmethod
    async def import_mold_zip_services(
        cls,
        db: AsyncSession,
        file,
        current_user_id: int,
        project_id: int | None = None,
    ) -> dict:
        filename = str(getattr(file, 'filename', '') or '').strip()
        if not filename.lower().endswith('.zip'):
            raise ServiceException('仅支持导入 ZIP 文件')

        contents = await file.read()
        await file.close()
        if not contents:
            raise ServiceException('ZIP 文件内容为空')

        repo_root = Path(__file__).resolve().parents[3]
        output_root = repo_root / 'output'
        temp_root = (
            output_root
            / '.temp'
            / f'mold_zip_import_{datetime.now().strftime("%Y%m%d%H%M%S")}_{uuid4().hex[:8]}'
        )
        temp_root.mkdir(parents=True, exist_ok=True)

        try:
            with ZipFile(BytesIO(contents)) as zip_file:
                cls._safe_extract_zip(zip_file, temp_root)

            workspace_root = cls._detect_workspace_root(temp_root)
            if workspace_root is None:
                raise ServiceException('ZIP 中未识别到包含 06_CAM 和 07_Output 的模具目录')

            mold_no = cls._extract_mold_no_from_workspace(workspace_root)
            if not mold_no:
                raise ServiceException('未能从 ZIP 目录或 JSON 文件名中识别模具编号')

            persisted_root = output_root / workspace_root.name
            cls._merge_directory_tree(workspace_root, persisted_root)
            cls._normalize_workspace_structure(persisted_root)
            ProgramSheetCheckService.clear_lookup_caches()

            json_root = cls._resolve_json_root(persisted_root)

            if json_root is None or not json_root.exists():
                raise ServiceException(cls._build_missing_json_root_message(persisted_root))

            mold_snapshot, mold_action = await cls._upsert_import_mold(
                db,
                mold_no=mold_no,
                project_id=project_id,
                current_user_id=current_user_id,
            )

            json_files = cls._collect_json_files(json_root)
            if not json_files:
                raise ServiceException(f'{json_root.name} 目录下未找到 JSON 文件')

            skeleton_created_count = 0

            for json_file in json_files:
                await PartService.import_part_json_skeleton_bytes_services(
                    db,
                    filename=json_file.name,
                    contents=json_file.read_bytes(),
                    current_user_id=current_user_id,
                )
                skeleton_created_count += 1

            from module_admin.service.mold_import_task_service import MoldImportTaskService

            now = datetime.now()
            await MoldDao.edit_mold_dao(
                db,
                {
                    'id': mold_snapshot.get('id'),
                    'import_status': 'part_enriching',
                    'last_import_at': now,
                },
            )
            task_model = await MoldImportTaskService.create_import_task_services(
                db,
                mold_id=int(mold_snapshot.get('id') or 0),
                mold_no=str(mold_snapshot.get('mold_no') or mold_no),
                zip_file_name=filename,
                workspace_root=str(persisted_root),
                total_json_files=len(json_files),
                skeleton_created_count=skeleton_created_count,
                current_user_id=current_user_id,
            )
            await MoldDao.edit_mold_dao(
                db,
                {
                    'id': mold_snapshot.get('id'),
                    'import_status': 'part_enriching',
                    'last_import_task_id': task_model.task_id,
                    'last_import_at': now,
                },
            )
            await db.commit()
            MoldImportTaskService.start_import_task(str(task_model.task_id))
            return MoldImportTaskService.build_launch_result(task_model)
            """

            
                        'message': f'共料需求同步失败: {exc}',
                    }

            """
        finally:
            shutil.rmtree(temp_root, ignore_errors=True)

    @classmethod
    async def edit_mold_services(cls, db: AsyncSession, mold: MoldModel) -> None:
        old_mold = await MoldDao.get_mold_by_id(db, mold.id)
        
        if old_mold:
            if mold.project_id is not None and mold.project_id != old_mold.project_id:
                await cls.sync_relation_fields(db, mold)
            elif mold.project_id is None:
                mold.project_no = None
            else:
                mold.project_id = old_mold.project_id
                mold.project_no = old_mold.project_no
        else:
            await cls.sync_relation_fields(db, mold)
        
        mold_dict = mold.model_dump(exclude_unset=True, exclude={'created_at', 'updated_at'})
        await MoldDao.edit_mold_dao(db, mold_dict)
        await db.commit()

    @classmethod
    async def delete_mold_services(cls, db: AsyncSession, delete_mold: DeleteMoldModel) -> None:
        mold_id_list = delete_mold.ids.split(',') if delete_mold.ids else []
        if mold_id_list:
            mold_ids = [int(mold_id) for mold_id in mold_id_list]
            await cls.cascade_delete_molds(db, mold_ids)
            await db.commit()

    @classmethod
    async def get_mold_detail_services(cls, db: AsyncSession, mold_id: int) -> Mold | None:
        mold = await MoldDao.get_mold_by_id(db, mold_id)
        if not mold:
            return None
        return mold

    @classmethod
    async def launch_mold_outsource_project_services(
        cls, db: AsyncSession, mold_id: int, current_user_id: int
    ) -> dict:
        mold = await MoldDao.get_mold_by_id(db, mold_id)
        if not mold or getattr(mold, 'is_deleted', 0) == 1:
            raise ServiceException('模具不存在')

        mold_no = str(getattr(mold, 'mold_no', '') or '').strip()
        if not mold_no:
            raise ServiceException('模具编号不能为空')

        existing_project = (
            await db.execute(
                select(EntrustProject)
                .join(EntrustMold, EntrustMold.project_id == EntrustProject.id)
                .where(
                    EntrustProject.outsource_type == 'mold',
                    EntrustProject.status != 'completed',
                    EntrustMold.name == mold_no,
                )
                .order_by(EntrustProject.id.desc())
            )
        ).scalars().first()
        if existing_project:
            await MoldDao.edit_mold_dao(
                db,
                {
                    'id': mold.id,
                    'is_outsourced': 1,
                    'outsource_status': existing_project.status,
                    'outsource_id': str(existing_project.id),
                    'updated_by': current_user_id,
                    'updated_at': datetime.now(),
                },
            )
            await db.commit()
            return cls._build_mold_outsource_result(existing_project, created=False)

        parts = await PartDao.get_part_list_by_mold_id(db, int(mold.id))
        project_no = await cls._generate_entrust_project_no(db)
        project_name = cls._build_mold_outsource_project_name(mold)
        now = datetime.now()

        project = EntrustProject(
            project_no=project_no,
            name=project_name,
            customer='',
            status='drafted',
            drawing_status='none',
            created_by=current_user_id,
            created_at=now,
            outsource_type='mold',
        )
        db.add(project)
        await db.flush()

        entrust_mold = EntrustMold(
            project_id=project.id,
            name=mold_no,
            sort_no=1,
            remark=getattr(mold, 'mold_name', None),
            created_at=now,
        )
        db.add(entrust_mold)
        await db.flush()

        for part in parts:
            entrust_part = EntrustPart(
                project_id=project.id,
                mold_id=entrust_mold.id,
                part_no=str(getattr(part, 'part_no', '') or ''),
                part_name=getattr(part, 'part_name', None),
                material=getattr(part, 'material', None),
                qty=int(getattr(part, 'quantity', None) or 1),
                spec=getattr(part, 'dimension', None),
                length_val=getattr(part, 'length', None),
                width_val=getattr(part, 'width', None),
                thickness_val=getattr(part, 'height', None),
                height_val=getattr(part, 'height', None),
                weight_kg=getattr(part, 'weight', None),
                accounting_process=await PartService.resolve_part_process_code_route(db, part),
                part_type=getattr(part, 'category', None),
                created_at=now,
            )
            db.add(entrust_part)

        await MoldDao.edit_mold_dao(
            db,
            {
                'id': mold.id,
                'is_outsourced': 1,
                'outsource_status': 'drafted',
                'outsource_id': str(project.id),
                'updated_by': current_user_id,
                'updated_at': now,
            },
        )
        await db.commit()
        return cls._build_mold_outsource_result(project, created=True)

    @classmethod
    async def get_mold_amount_services(cls, db: AsyncSession, mold_id: int) -> MoldAmountModel | None:
        amount = await MoldDao.get_mold_amount(db, mold_id)
        return MoldAmountModel.model_validate(amount) if amount else None

    @classmethod
    async def get_mold_amount_list_by_mold_id_services(cls, db: AsyncSession, mold_id: int) -> list[MoldAmountModel]:
        amount_list = await MoldDao.get_mold_amount_list_by_mold_id(db, mold_id)
        return [MoldAmountModel.model_validate(item) for item in amount_list]

    @classmethod
    async def get_mold_amount_list_services(cls, db: AsyncSession, project_id: int) -> list[MoldAmountModel]:
        amount_list = await MoldDao.get_mold_amount_list(db, project_id)
        return [MoldAmountModel.model_validate(item) for item in amount_list]

    @classmethod
    async def add_mold_amount_services(cls, db: AsyncSession, amount: MoldAmountModel) -> None:
        await MoldDao.add_mold_amount_dao(db, amount)
        await db.commit()

    @classmethod
    async def edit_mold_amount_services(cls, db: AsyncSession, amount: MoldAmountModel) -> None:
        amount_dict = amount.model_dump(exclude_unset=True, exclude={'created_at', 'updated_at'})
        await MoldDao.edit_mold_amount_dao(db, amount_dict)
        await db.commit()

    @classmethod
    async def delete_mold_amount_services(cls, db: AsyncSession, amount_id: int) -> None:
        await MoldDao.delete_mold_amount_dao(db, amount_id)
        await db.commit()

    @classmethod
    async def sync_relation_fields(cls, db: AsyncSession, mold: MoldModel) -> None:
        if mold.project_id is None:
            mold.project_no = None
            return

        project = await ProjectDao.get_project_by_id(db, mold.project_id)
        if not project:
            raise ServiceException('关联项目不存在')

        mold.project_no = project.project_no
        derived_mold_type = cls._derive_mold_type_from_project(project)
        if cls._is_blank_mold_type(mold.mold_type) and derived_mold_type:
            mold.mold_type = derived_mold_type

    @classmethod
    async def _generate_entrust_project_no(cls, db: AsyncSession) -> str:
        year_suffix = datetime.now().strftime('%y')
        count = (await db.execute(select(func.count()).select_from(EntrustProject))).scalar() or 0
        seq = count + 1
        while True:
            project_no = f'E{year_suffix}-{seq:04d}'
            exists = (
                await db.execute(select(EntrustProject.id).where(EntrustProject.project_no == project_no))
            ).scalar_one_or_none()
            if exists is None:
                return project_no
            seq += 1

    @staticmethod
    def _build_mold_outsource_project_name(mold: Mold) -> str:
        mold_no = str(getattr(mold, 'mold_no', '') or '').strip()
        mold_name = str(getattr(mold, 'mold_name', '') or '').strip()
        return '模具委外-' + ' / '.join([item for item in [mold_no, mold_name] if item])

    @staticmethod
    def _build_mold_outsource_result(project: EntrustProject, created: bool) -> dict:
        return {
            'projectId': project.id,
            'projectNo': project.project_no,
            'name': project.name,
            'outsourceType': project.outsource_type,
            'status': project.status,
            'created': created,
        }

    @staticmethod
    def _is_blank_mold_type(value: str | None) -> bool:
        return value is None or str(value).strip() == ''

    @classmethod
    def _derive_mold_type_from_project(cls, project) -> str | None:
        return cls.PROJECT_TYPE_TO_MOLD_TYPE.get(getattr(project, 'project_type', None))

    @classmethod
    async def _decorate_mold_collection_runtime_status(
        cls,
        db: AsyncSession,
        data: PageModel | list[MoldModel] | list[Mold],
    ) -> PageModel | list[MoldModel] | list[dict]:
        if isinstance(data, PageModel):
            data.rows = await cls._decorate_mold_rows_runtime_status(db, data.rows)
            return data
        return await cls._decorate_mold_rows_runtime_status(db, data)

    @classmethod
    async def _decorate_mold_rows_runtime_status(cls, db: AsyncSession, rows: list) -> list:
        mold_rows = rows or []
        mold_ids: list[int] = []
        for mold in mold_rows:
            mold_id = mold.id if hasattr(mold, 'id') else mold.get('id')
            if mold_id is not None:
                mold_ids.append(int(mold_id))

        parts = await PartDao.get_parts_by_mold_ids(db, mold_ids)
        part_status_map: dict[int, list[str]] = defaultdict(list)
        for part in parts:
            if part.mold_id is None:
                continue
            runtime_status = await PartService.resolve_runtime_part_status(db, part)
            part_status_map[int(part.mold_id)].append(runtime_status)

        decorated_rows: list = []
        for row in mold_rows:
            mold_id = row.id if hasattr(row, 'id') else row.get('id')
            mold_part_statuses = part_status_map.get(int(mold_id), []) if mold_id is not None else []
            runtime_status = cls._resolve_runtime_mold_status(row, mold_part_statuses)
            if isinstance(row, dict):
                decorated_rows.append({**row, 'status': runtime_status})
                continue
            if isinstance(row, MoldModel):
                decorated_rows.append(row.model_copy(update={'status': runtime_status}))
                continue
            row_dict = {**getattr(row, '__dict__', {})}
            row_dict.pop('_sa_instance_state', None)
            row_dict['status'] = runtime_status
            decorated_rows.append(row_dict)
        return decorated_rows

    @classmethod
    async def _decorate_single_mold_runtime_status(
        cls, db: AsyncSession, mold: Mold | dict | MoldModel
    ) -> dict | MoldModel:
        mold_id = mold.id if hasattr(mold, 'id') else mold.get('id')
        parts = await PartDao.get_part_list_by_mold_id(db, int(mold_id)) if mold_id is not None else []
        part_statuses = [await PartService.resolve_runtime_part_status(db, item) for item in parts]
        runtime_status = cls._resolve_runtime_mold_status(mold, part_statuses)
        if isinstance(mold, dict):
            return {**mold, 'status': runtime_status}
        if isinstance(mold, MoldModel):
            return mold.model_copy(update={'status': runtime_status})
        mold_dict = {**getattr(mold, '__dict__', {})}
        mold_dict.pop('_sa_instance_state', None)
        mold_dict['status'] = runtime_status
        return mold_dict

    @classmethod
    def _resolve_runtime_mold_status(cls, mold: Mold | dict | MoldModel, part_statuses: list[str]) -> str:
        if isinstance(mold, dict):
            raw_status = str(mold.get('status') or '').strip()
        else:
            raw_status = str(getattr(mold, 'status', '') or '').strip()
        if raw_status in {'completed', 'assembling'}:
            return raw_status
        if any(status == 'missing_program' for status in part_statuses):
            return 'missing_program'
        return raw_status or 'designing'

    @staticmethod
    def _extract_process_ids(parts: list) -> list[int]:
        process_ids: set[int] = set()
        for part in parts or []:
            raw_process_id = getattr(part, 'process_id', None)
            if raw_process_id in (None, ''):
                continue
            try:
                process_ids.add(int(str(raw_process_id).strip()))
            except (TypeError, ValueError):
                continue
        return sorted(process_ids)

    @classmethod
    async def _upsert_import_mold(
        cls,
        db: AsyncSession,
        *,
        mold_no: str,
        project_id: int | None,
        current_user_id: int,
    ):
        derived_project_no = cls._derive_project_no_from_mold_no(mold_no)
        resolved_project_id = project_id
        if resolved_project_id is None and derived_project_no:
            resolved_project = await ProjectDao.get_project_by_project_no(db, derived_project_no)
            if resolved_project and getattr(resolved_project, 'id', None) is not None:
                resolved_project_id = int(resolved_project.id)
        existing_mold = await MoldDao.get_mold_by_mold_no(db, mold_no)
        if existing_mold:
            mold_id = int(existing_mold.id)
            effective_project_id = (
                resolved_project_id
                if resolved_project_id is not None
                else getattr(existing_mold, 'project_id', None)
            )
            fallback_project_no = derived_project_no or getattr(existing_mold, 'project_no', None)
            update_payload = MoldModel(
                id=mold_id,
                moldNo=getattr(existing_mold, 'mold_no', None) or mold_no,
                moldName=getattr(existing_mold, 'mold_name', None) or mold_no,
                projectId=effective_project_id,
                projectNo=fallback_project_no,
                status=getattr(existing_mold, 'status', None) or 'designing',
                quantity=getattr(existing_mold, 'quantity', None) or 1,
                updatedBy=current_user_id,
                updatedAt=datetime.now(),
            )
            if effective_project_id is not None:
                await cls.sync_relation_fields(db, update_payload)
            elif derived_project_no:
                update_payload.project_no = derived_project_no
            await MoldDao.edit_mold_dao(
                db,
                update_payload.model_dump(exclude_unset=True, exclude={'created_at'}),
            )
            mold_snapshot = {
                'id': mold_id,
                'mold_no': update_payload.mold_no or mold_no,
                'mold_name': update_payload.mold_name or mold_no,
                'project_no': update_payload.project_no,
            }
            await db.commit()
            return mold_snapshot, 'updated'

        mold_model = MoldModel(
            moldNo=mold_no,
            moldName=mold_no,
            projectId=resolved_project_id,
            projectNo=derived_project_no if resolved_project_id is None else None,
            status='designing',
            quantity=1,
            createdBy=current_user_id,
            createdAt=datetime.now(),
        )
        if resolved_project_id is not None:
            await cls.sync_relation_fields(db, mold_model)
        db_mold = await MoldDao.add_mold_dao(db, mold_model)
        mold_snapshot = {
            'id': getattr(db_mold, 'id', None),
            'mold_no': mold_model.mold_no or mold_no,
            'mold_name': mold_model.mold_name or mold_no,
            'project_no': mold_model.project_no,
        }
        await db.commit()
        return mold_snapshot, 'created'

    @classmethod
    def _safe_extract_zip(cls, zip_file: ZipFile, target_root: Path) -> None:
        target_root = target_root.resolve()
        for member in zip_file.infolist():
            member_name = cls._normalize_zip_member_name(member.filename)
            member_path = target_root / member_name
            resolved_path = member_path.resolve()
            if not str(resolved_path).startswith(str(target_root)):
                raise ServiceException('ZIP 文件包含非法路径，已拒绝解压')
        for member in zip_file.infolist():
            member_name = cls._normalize_zip_member_name(member.filename)
            if not member_name:
                continue
            target_path = (target_root / member_name).resolve()
            if member.is_dir() or member.filename.endswith('/'):
                target_path.mkdir(parents=True, exist_ok=True)
                continue
            target_path.parent.mkdir(parents=True, exist_ok=True)
            with zip_file.open(member, 'r') as source, open(target_path, 'wb') as target_file:
                shutil.copyfileobj(source, target_file)

    @classmethod
    def _normalize_zip_member_name(cls, member_name: str | None) -> str:
        normalized_parts: list[str] = []
        for part in PurePosixPath(str(member_name or '')).parts:
            cleaned_part = str(part or '').strip()
            if not cleaned_part or cleaned_part in {'.', '/'}:
                continue
            normalized_parts.append(cls._normalize_workspace_component_name(cleaned_part))
        return str(PurePosixPath(*normalized_parts)) if normalized_parts else ''

    @classmethod
    def _normalize_workspace_component_name(cls, name: str | None) -> str:
        text = str(name or '').strip()
        normalized_name = cls._normalize_path_name(text)
        expected_json_dir = cls._normalize_path_name(cls.STANDARD_JSON_DIR_NAME)
        if normalized_name == expected_json_dir or (
            normalized_name.startswith('json') and normalized_name.endswith('enriched')
        ):
            return cls.STANDARD_JSON_DIR_NAME
        return text

    @classmethod
    def _normalize_workspace_structure(cls, workspace_root: Path) -> None:
        engineering_root = workspace_root / '06_CAM' / 'Engineering_Order_Data'
        if not engineering_root.exists() or not engineering_root.is_dir():
            return

        canonical_json_root = engineering_root / cls.STANDARD_JSON_DIR_NAME
        expected_json_dir = cls._normalize_path_name(cls.STANDARD_JSON_DIR_NAME)
        for child in list(engineering_root.iterdir()):
            if not child.is_dir() or child == canonical_json_root:
                continue
            child_normalized = cls._normalize_path_name(child.name)
            if child_normalized != expected_json_dir and not (
                child_normalized.startswith('json') and child_normalized.endswith('enriched')
            ):
                continue
            if canonical_json_root.exists():
                cls._merge_directory_tree(child, canonical_json_root)
                shutil.rmtree(child, ignore_errors=True)
            else:
                child.rename(canonical_json_root)

    @classmethod
    def _detect_workspace_root(cls, temp_root: Path) -> Path | None:
        candidates: list[Path] = []
        for path in [temp_root, *[item for item in temp_root.rglob('*') if item.is_dir()]]:
            child_names = {child.name for child in path.iterdir() if child.is_dir()} if path.exists() else set()
            if {'06_CAM', '07_Output'}.issubset(child_names):
                candidates.append(path)
        if not candidates:
            return None
        return sorted(candidates, key=lambda item: (len(item.parts), str(item)))[0]

    @classmethod
    def _extract_mold_no_from_workspace(cls, workspace_root: Path) -> str | None:
        mold_no = cls._extract_mold_no_from_text(workspace_root.name)
        if mold_no:
            return mold_no
        json_root = cls._resolve_json_root(workspace_root)
        if json_root is None:
            return None
        for json_file in cls._collect_json_files(json_root):
            try:
                _, parsed_mold_no = PartService._parse_json_filename(json_file.name)
                if parsed_mold_no:
                    return parsed_mold_no
            except Exception:
                continue
        return None

    @classmethod
    def _extract_mold_no_from_text(cls, text: str | None) -> str | None:
        normalized = str(text or '').strip()
        matched = cls.ZIP_MOLD_NO_PATTERN.search(normalized)
        return matched.group(1).upper() if matched else None

    @staticmethod
    def _derive_project_no_from_mold_no(mold_no: str | None) -> str | None:
        normalized = str(mold_no or '').strip().upper()
        if '-' not in normalized:
            return None
        project_no = normalized.split('-', 1)[0].strip()
        return project_no or None

    @classmethod
    def _resolve_json_root(cls, workspace_root: Path) -> Path | None:
        engineering_root = workspace_root / '06_CAM' / 'Engineering_Order_Data'
        if not engineering_root.exists() or not engineering_root.is_dir():
            return None

        direct_candidates: list[tuple] = []
        for child in engineering_root.iterdir():
            if not child.is_dir():
                continue
            json_count = cls._count_json_files(child)
            normalized_name = cls._normalize_path_name(child.name)
            if json_count <= 0 and not normalized_name.startswith('json') and 'enriched' not in normalized_name:
                continue
            direct_candidates.append(
                (
                    0 if json_count > 0 else 1,
                    0 if child.name == cls.STANDARD_JSON_DIR_NAME else 1,
                    0 if normalized_name.startswith('json') else 1,
                    0 if 'enriched' in normalized_name else 1,
                    -json_count,
                    len(child.name),
                    str(child),
                    child,
                )
            )

        if direct_candidates:
            return sorted(direct_candidates)[0][-1]

        nested_candidates: list[tuple] = []
        for child in engineering_root.rglob('*'):
            if not child.is_dir():
                continue
            json_count = cls._count_json_files(child)
            if json_count <= 0:
                continue
            normalized_name = cls._normalize_path_name(child.name)
            nested_candidates.append(
                (
                    0 if child.name == cls.STANDARD_JSON_DIR_NAME else 1,
                    0 if child.parent == engineering_root else 1,
                    0 if normalized_name.startswith('json') else 1,
                    0 if 'enriched' in normalized_name else 1,
                    -json_count,
                    len(child.parts),
                    str(child),
                    child,
                )
            )

        if nested_candidates:
            return sorted(nested_candidates)[0][-1]
        return None

    @classmethod
    def _build_missing_json_root_message(cls, workspace_root: Path) -> str:
        engineering_root = workspace_root / '06_CAM' / 'Engineering_Order_Data'
        if not engineering_root.exists() or not engineering_root.is_dir():
            return 'ZIP 中未找到 06_CAM/Engineering_Order_Data 目录，无法批量导入零件'

        child_dirs = sorted(child.name for child in engineering_root.iterdir() if child.is_dir())
        if not child_dirs:
            return 'ZIP 中未找到可导入的 JSON Enriched 目录，Engineering_Order_Data 下没有子目录'

        preview = '、'.join(child_dirs[:5])
        suffix = ' 等' if len(child_dirs) > 5 else ''
        return (
            'ZIP 中未找到可导入的 JSON Enriched 目录，'
            f'Engineering_Order_Data 下现有目录: {preview}{suffix}'
        )

    @classmethod
    def _normalize_path_name(cls, name: str | None) -> str:
        return re.sub(r'[^a-z0-9]+', '', str(name or '').lower())

    @classmethod
    def _count_json_files(cls, root: Path) -> int:
        if not root.exists() or not root.is_dir():
            return 0
        return sum(1 for path in root.rglob('*.json') if path.is_file())

    @classmethod
    def _merge_directory_tree(cls, source_root: Path, target_root: Path) -> None:
        target_root.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(source_root, target_root, dirs_exist_ok=True)

    @classmethod
    def _collect_json_files(cls, json_root: Path) -> list[Path]:
        if not json_root.exists():
            return []
        return sorted(
            [path for path in json_root.rglob('*.json') if path.is_file()],
            key=lambda item: (str(item.parent), item.name),
        )

    @classmethod
    def _build_mold_snapshot(cls, mold, *, fallback_mold_no: str | None = None) -> dict:
        if mold is None:
            return {
                'id': None,
                'mold_no': fallback_mold_no,
                'mold_name': fallback_mold_no,
            }
        return {
            'id': getattr(mold, 'id', None),
            'mold_no': getattr(mold, 'mold_no', None) or fallback_mold_no,
            'mold_name': getattr(mold, 'mold_name', None) or fallback_mold_no,
        }
