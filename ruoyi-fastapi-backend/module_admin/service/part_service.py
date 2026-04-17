import hashlib
import io
import json
import re
from datetime import datetime
from decimal import Decimal, InvalidOperation
from typing import Any

import pandas as pd
from sqlalchemy import func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from exceptions.exception import ServiceException
from module_admin.dao.mold_dao import MoldDao
from module_admin.dao.operation_dao import OperationDao
from module_admin.dao.part_dao import PartDao
from module_admin.dao.process_dao import ProcessDao
from module_admin.dao.work_order_dao import WorkOrderDao
from module_admin.entity.do.part_do import Part
from module_admin.entity.do.process_operation_do import ProcessOperation
from module_admin.entity.do.process_operation_face_do import ProcessOperationFace
from module_admin.entity.vo.operation_vo import OperationModel
from module_admin.entity.vo.part_vo import DeletePartModel, PartModel, PartPageQueryModel
from module_admin.entity.vo.process_operation_face_vo import ProcessOperationFaceModel
from module_admin.entity.vo.process_operation_vo import ProcessOperationModel
from module_admin.entity.vo.process_vo import ProcessModel
from module_admin.service.program_sheet_check_service import ProgramSheetCheckService


class PartService:
    """
    零件管理服务层
    """

    QUOTE_SHEET_NC_FIELD_MAPPING = {
        'NC主视图(h)': {'field': 'nc_main_view_hours', 'face_code': 'A'},
        'NC背面(h)': {'field': 'nc_back_view_hours', 'face_code': 'B'},
        'NC侧面正面(h)': {'field': 'nc_side_front_hours', 'face_code': 'C'},
        'NC侧背(h)': {'field': 'nc_side_back_hours', 'face_code': 'D'},
        'NC正面(h)': {'field': 'nc_front_view_hours', 'face_code': 'E'},
        'NC正面的背面(h)': {'field': 'nc_front_back_view_hours', 'face_code': 'F'},
    }

    JSON_FILENAME_PATTERN = re.compile(r'^(?P<part_no>.+)-(?P<mold_no>M[^-]+-P\d+)$', re.IGNORECASE)
    JSON_OPERATION_ALIAS_MAP = {
        '钻孔': 'CNC钻孔',
        '检验': '质检',
        '检查': '质检',
    }
    JSON_OPERATION_DEFAULTS = {
        'CNC开粗': {'hours': Decimal('0'), 'workstation': 'CNC开粗工位'},
        'CNC钻孔': {'hours': Decimal('0'), 'workstation': 'CNC钻孔工位'},
        '热处理': {'hours': Decimal('0'), 'workstation': '热处理工位', 'is_outsourceable': 1},
        '小磨床': {'hours': Decimal('0'), 'workstation': '小磨床工位'},
        '中丝': {'hours': Decimal('0'), 'workstation': '中丝工位', 'is_outsourceable': 1},
        'CNC精铣': {'hours': Decimal('0'), 'workstation': 'CNC精铣工位'},
        '质检': {'hours': Decimal('0'), 'workstation': '质检工位'},
    }
    JSON_OPERATION_PROGRAM_SHEET_DEFAULTS = {
        'CNC开粗': {
            'requires_program_sheet': 1,
            'supports_face_detail': 1,
            'program_sheet_type': 'nc_program',
            'program_check_mode': 'by_requirement',
        },
        'CNC钻孔': {
            'requires_program_sheet': 1,
            'supports_face_detail': 1,
            'program_sheet_type': 'nc_program',
            'program_check_mode': 'by_requirement',
        },
        'CNC精铣': {
            'requires_program_sheet': 1,
            'supports_face_detail': 1,
            'program_sheet_type': 'nc_program',
            'program_check_mode': 'by_requirement',
        },
    }

    @classmethod
    async def get_part_list_services(
        cls, db: AsyncSession, query_object: PartPageQueryModel, is_page: bool = False
    ) -> PageModel | list[PartModel]:
        result = await PartDao.get_part_list(db, query_object, is_page)
        return await cls._decorate_part_collection_runtime_status(db, result)

    @classmethod
    async def add_part_services(cls, db: AsyncSession, part: PartModel) -> None:
        await cls.sync_relation_fields(db, part)
        await cls.validate_part_uniqueness(db, part)
        await PartDao.add_part_dao(db, part)
        await db.commit()

    @classmethod
    async def edit_part_services(cls, db: AsyncSession, part: PartModel) -> None:
        await cls.sync_relation_fields(db, part)
        await cls.validate_part_uniqueness(db, part, current_part_id=cls._parse_int(part.id))
        part_dict = part.model_dump(exclude_unset=True, exclude={'created_at', 'updated_at'})
        await PartDao.edit_part_dao(db, part_dict)
        await db.commit()

    @classmethod
    async def delete_part_services(cls, db: AsyncSession, delete_part: DeletePartModel) -> None:
        part_id_list = delete_part.ids.split(',') if delete_part.ids else []
        if part_id_list:
            await PartDao.delete_part_dao(db, [int(part_id) for part_id in part_id_list])
            await db.commit()

    @classmethod
    async def get_part_detail_services(cls, db: AsyncSession, part_id: int) -> dict | Part | None:
        part = await PartDao.get_part_by_id(db, part_id)
        if not part:
            return None
        part_dict = {**part.__dict__}
        part_dict.pop('_sa_instance_state', None)
        part_dict['status'] = await cls.resolve_runtime_part_status(db, part_dict)
        return part_dict

    @classmethod
    async def get_part_process_operations_services(
        cls, db: AsyncSession, part_id: int
    ) -> list[ProcessOperationModel]:
        part = await PartDao.get_part_by_id(db, part_id)
        if not part:
            return []
        process_id = cls._parse_int(getattr(part, 'process_id', None))
        if process_id is None:
            return []
        operations = await ProcessDao.get_process_operations(db, process_id)
        return ProgramSheetCheckService.enrich_operations(part, operations)

    @classmethod
    async def resolve_runtime_part_status(cls, db: AsyncSession, part: Any) -> str:
        quantity = cls._parse_int(cls._read_attr(part, 'quantity'))
        completed_quantity = cls._parse_int(cls._read_attr(part, 'completed_quantity', 'completedQuantity')) or 0
        current_status = str(cls._read_attr(part, 'status') or '').strip()

        if quantity and completed_quantity >= quantity:
            return 'completed'
        if current_status == 'completed':
            return 'completed'

        process_id = cls._parse_int(cls._read_attr(part, 'process_id', 'processId'))
        if process_id is not None:
            operations = await ProcessDao.get_process_operations(db, process_id)
            enriched_operations = ProgramSheetCheckService.enrich_operations(part, operations)
            if any((item.operation_status or '') == 'missing_program' for item in enriched_operations):
                return 'missing_program'

        part_id = cls._parse_int(cls._read_attr(part, 'id'))
        if part_id is not None:
            work_orders = await WorkOrderDao.get_work_order_list_by_part_id(db, part_id)
            if work_orders:
                return 'machining'

        if current_status in {'machining', 'missing_program', 'pending'}:
            return current_status
        return 'pending'

    @classmethod
    async def _decorate_part_collection_runtime_status(
        cls,
        db: AsyncSession,
        data: PageModel | list[PartModel] | list[dict[str, Any]],
    ) -> PageModel | list[PartModel] | list[dict[str, Any]]:
        if isinstance(data, PageModel):
            data.rows = await cls._decorate_part_rows_runtime_status(db, data.rows)
            return data
        return await cls._decorate_part_rows_runtime_status(db, data)

    @classmethod
    async def _decorate_part_rows_runtime_status(
        cls,
        db: AsyncSession,
        rows: list[Any],
    ) -> list[Any]:
        decorated_rows: list[Any] = []
        for row in rows or []:
            runtime_status = await cls.resolve_runtime_part_status(db, row)
            if isinstance(row, dict):
                decorated_rows.append({**row, 'status': runtime_status})
                continue
            if isinstance(row, PartModel):
                decorated_rows.append(row.model_copy(update={'status': runtime_status}))
                continue
            row_dict = {**getattr(row, '__dict__', {})}
            row_dict.pop('_sa_instance_state', None)
            row_dict['status'] = runtime_status
            decorated_rows.append(row_dict)
        return decorated_rows

    @classmethod
    async def import_part_excel_services(
        cls,
        db: AsyncSession,
        file,
        mold_id: int,
        current_user_id: int,
    ) -> dict:
        """
        导入零件 Excel，同时同步零件基础信息与报价单面明细线索。
        """

        mold = await MoldDao.get_mold_by_id(db, mold_id)
        if not mold:
            raise ServiceException('关联模具不存在')

        contents = await file.read()
        await file.close()
        dataframe = cls._read_excel_dataframe(io.BytesIO(contents), file.filename, header=None, dtype=object)
        dataframe = dataframe.where(pd.notnull(dataframe), None)
        if dataframe.empty:
            return {'totalCount': 0, 'createCount': 0, 'updateCount': 0}

        header_row_index = cls._find_import_header_row(dataframe)
        if header_row_index is None:
            raise ServiceException('未识别到报价单表头，请确认文件包含零件名称、编号、材质、长/mm、宽/mm、厚/mm、数量、重量/kg等列')

        header_row = [cls._clean(cell) for cell in dataframe.iloc[header_row_index].tolist()]
        detail_df = dataframe.iloc[header_row_index + 1 :].copy()
        detail_df.columns = header_row
        detail_df.rename(columns=cls._import_header_mapping(), inplace=True)
        detail_df = detail_df.where(pd.notnull(detail_df), None)
        detail_df = (
            detail_df[detail_df['part_no'].map(cls._clean).notna()]
            if 'part_no' in detail_df.columns
            else detail_df.iloc[0:0]
        )
        if detail_df.empty:
            return {'totalCount': 0, 'createCount': 0, 'updateCount': 0}

        create_count = 0
        update_count = 0

        for excel_index, row in detail_df.iterrows():
            row_dict = row.to_dict()
            part_no = cls._clean(row_dict.get('part_no'))
            part_name = cls._clean(row_dict.get('part_name'))
            material = cls._clean(row_dict.get('material'))
            length = cls._parse_decimal(row_dict.get('length'))
            width = cls._parse_decimal(row_dict.get('width'))
            height = cls._parse_decimal(row_dict.get('height'))
            quantity = cls._parse_int(row_dict.get('quantity'))
            weight = cls._parse_decimal(row_dict.get('weight'))
            face_details = cls._extract_quote_sheet_face_details(row_dict)

            if not part_no:
                raise ServiceException(f'第 {excel_index + 1} 行缺少编号')
            if not part_name:
                raise ServiceException(f'第 {excel_index + 1} 行缺少零件名称')

            dimension = cls._build_dimension(length, width, height)
            exists_part = await PartDao.get_part_by_mold_and_part_no(db, mold_id, part_no, include_deleted=True)

            if exists_part:
                restoring_deleted_part = int(getattr(exists_part, 'is_deleted', 0) or 0) == 1
                payload = {
                    'id': exists_part.id,
                    'mold_id': mold_id,
                    'mold_no': mold.mold_no,
                    'part_name': part_name,
                    'material': material,
                    'length': length,
                    'width': width,
                    'height': height,
                    'quantity': quantity if quantity is not None else exists_part.quantity,
                    'weight': weight,
                    'dimension': dimension,
                    'process_id': exists_part.process_id,
                    'process_name': exists_part.process_name,
                    'is_deleted': 0,
                    'status': 'pending' if restoring_deleted_part else (exists_part.status or 'pending'),
                    'updated_by': current_user_id,
                }
                await PartDao.edit_part_dao(db, payload)
                await cls.sync_quote_sheet_face_details(
                    db=db,
                    process_id=cls._parse_int(exists_part.process_id),
                    face_details=face_details,
                )
                update_count += 1
                continue

            part_model = PartModel(
                moldId=mold_id,
                moldNo=mold.mold_no,
                partNo=part_no,
                partName=part_name,
                material=material,
                length=length,
                width=width,
                height=height,
                quantity=quantity or 1,
                weight=weight,
                dimension=dimension,
                processId=None,
                processName=None,
                status='pending',
                createdBy=current_user_id,
            )
            part_model.created_at = None
            await cls.sync_relation_fields(db, part_model)
            await PartDao.add_part_dao(db, part_model)
            await cls.sync_quote_sheet_face_details(
                db=db,
                process_id=cls._parse_int(part_model.process_id),
                face_details=face_details,
            )
            create_count += 1

        await db.commit()
        return {
            'totalCount': int(len(detail_df.index)),
            'createCount': create_count,
            'updateCount': update_count,
        }

    @classmethod
    async def validate_part_uniqueness(
        cls,
        db: AsyncSession,
        part: PartModel,
        *,
        current_part_id: int | None = None,
    ) -> None:
        part_no = cls._clean(part.part_no)
        if not part_no:
            return
        existed_part = await PartDao.get_part_by_mold_and_part_no(
            db,
            part.mold_id,
            part_no,
            include_deleted=True,
        )
        if not existed_part:
            return
        existed_part_id = cls._parse_int(getattr(existed_part, 'id', None))
        if current_part_id is not None and existed_part_id == current_part_id:
            return
        if int(getattr(existed_part, 'is_deleted', 0) or 0) == 1:
            return
        mold_display = part.mold_no or (str(part.mold_id) if part.mold_id is not None else '未绑定模具')
        raise ServiceException(f'零件编号[{part_no}]在模具[{mold_display}]下已存在，请勿重复创建')

    @classmethod
    async def import_part_json_services(
        cls,
        db: AsyncSession,
        file,
        current_user_id: int,
    ) -> dict[str, Any]:
        if not str(getattr(file, 'filename', '') or '').lower().endswith('.json'):
            raise ServiceException('仅支持导入 JSON 文件')

        contents = await file.read()
        await file.close()
        if not contents:
            raise ServiceException('JSON 文件内容为空')

        try:
            payload = json.loads(contents.decode('utf-8-sig'))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise ServiceException('JSON 文件格式不正确，请检查编码和内容') from exc

        part_no, import_mold_no = cls._parse_json_filename(file.filename)
        mold = await cls._resolve_mold_by_import_no(db, import_mold_no)
        processing = cls._clean(((payload.get('meta_data') or {}).get('processing')))
        if not processing:
            raise ServiceException('JSON 中缺少 meta_data.processing，无法生成工艺路线')

        volume_data = ((payload.get('batch_meta') or {}).get('volume_data') or {})
        length = cls._parse_decimal(volume_data.get('length_mm'))
        width = cls._parse_decimal(volume_data.get('width_mm'))
        height = cls._parse_decimal(volume_data.get('height_mm'))
        dimension = cls._build_dimension(length, width, height)
        workpiece_name = cls._resolve_json_part_name(file.filename, payload, part_no)
        workbook_summary = ProgramSheetCheckService.get_workbook_summary(
            {'part_no': part_no, 'mold_no': getattr(mold, 'mold_no', None), 'part_name': workpiece_name}
        )
        process, process_created, created_operation_names = await cls._get_or_create_process_by_json_route(
            db,
            processing,
            part_no=part_no,
            mold_no=getattr(mold, 'mold_no', None),
            workbook_summary=workbook_summary,
        )
        mold_id = cls._parse_int(getattr(mold, 'id', None))
        mold_no = cls._clean(getattr(mold, 'mold_no', None))
        existed_part = await PartDao.get_part_by_mold_and_part_no(
            db,
            mold.id,
            part_no,
            include_deleted=True,
        )

        process_id = str(process.id) if getattr(process, 'id', None) is not None else None
        process_id_value = cls._parse_int(getattr(process, 'id', None))
        process_name = cls._clean(getattr(process, 'process_name', None))
        normalized_process_name = process_name[:200] if process_name else None
        result_action = 'created'

        if existed_part:
            await PartDao.edit_part_dao(
                db,
                {
                    'id': existed_part.id,
                    'mold_id': mold_id,
                    'mold_no': mold_no,
                    'part_no': part_no,
                    'part_name': workpiece_name,
                    'process_id': process_id,
                    'process_name': normalized_process_name,
                    'length': length,
                    'width': width,
                    'height': height,
                    'dimension': dimension,
                    'quantity': cls._parse_int(getattr(existed_part, 'quantity', None)) or 1,
                    'status': getattr(existed_part, 'status', None) or 'pending',
                    'is_deleted': 0,
                    'updated_by': current_user_id,
                },
            )
            result_action = 'updated'
            part_id = int(existed_part.id)
        else:
            part_model = PartModel(
                moldId=mold_id,
                moldNo=mold_no,
                partNo=part_no,
                partName=workpiece_name,
                processId=process_id,
                processName=normalized_process_name,
                length=length,
                width=width,
                height=height,
                dimension=dimension,
                quantity=1,
                status='pending',
                createdBy=current_user_id,
            )
            await cls.validate_part_uniqueness(db, part_model)
            db_part = await PartDao.add_part_dao(db, part_model)
            part_id = int(db_part.id)

        await db.commit()
        return {
            'action': result_action,
            'partId': part_id,
            'partNo': part_no,
            'partName': workpiece_name,
            'moldId': mold_id,
            'moldNo': mold_no,
            'processId': process_id_value,
            'processName': process_name,
            'processCreated': process_created,
            'createdOperations': created_operation_names,
        }

    @classmethod
    def _parse_json_filename(cls, filename: str | None) -> tuple[str, str]:
        source_name = (filename or '').strip()
        base_name = source_name.rsplit('.', 1)[0]
        matched = cls.JSON_FILENAME_PATTERN.match(base_name)
        if not matched:
            raise ServiceException('JSON 文件名格式不正确，需满足：零件编号-模具编号.json')
        part_no = cls._clean(matched.group('part_no'))
        mold_no = cls._clean(matched.group('mold_no'))
        if not part_no or not mold_no:
            raise ServiceException('JSON 文件名中缺少零件编号或模具编号')
        return part_no, mold_no

    @classmethod
    def _resolve_json_part_name(cls, filename: str | None, payload: dict[str, Any], part_no: str) -> str:
        raw_name = cls._clean(((payload.get('meta_data') or {}).get('workpiece_name')))
        if not raw_name:
            return part_no

        base_name = cls._clean((filename or '').rsplit('.', 1)[0])
        # 导出的默认工件名通常与文件名一致，此时回退为零件编号，避免零件名称冗长且重复。
        if base_name and raw_name == base_name:
            return part_no
        return raw_name

    @classmethod
    async def _resolve_mold_by_import_no(cls, db: AsyncSession, mold_no: str):
        for candidate in cls._build_mold_no_candidates(mold_no):
            mold = await MoldDao.get_mold_by_mold_no(db, candidate)
            if mold:
                return mold
        raise ServiceException(f'未找到模具编号[{mold_no}]对应的模具，请先准备模具基础数据')

    @classmethod
    def _build_mold_no_candidates(cls, mold_no: str) -> list[str]:
        normalized = cls._clean(mold_no)
        if not normalized:
            return []
        candidates: list[str] = []
        for item in [normalized, normalized.replace('-', '.'), normalized.replace('.', '-')]:
            if item and item not in candidates:
                candidates.append(item)
        return candidates

    @classmethod
    async def _get_or_create_process_by_json_route(
        cls,
        db: AsyncSession,
        processing: str,
        part_no: str,
        mold_no: str,
        workbook_summary=None,
    ):
        raw_steps = [item for item in (cls._clean(step) for step in processing.split('->')) if item]
        if not raw_steps:
            raise ServiceException('工艺路线为空，无法创建工艺')

        process_operations: list[ProcessOperationModel] = []
        normalized_names: list[str] = []
        created_operation_names: list[str] = []
        total_hours = Decimal('0')

        for index, raw_step in enumerate(raw_steps, start=1):
            normalized_name, description = cls._normalize_json_route_step(raw_step)
            operation, created = await cls._ensure_operation_for_json_route(db, normalized_name)
            if created:
                created_operation_names.append(normalized_name)

            default_hours = cls._parse_decimal(getattr(operation, 'hours', None)) or Decimal('0')
            faces = cls._build_json_route_operation_faces(normalized_name, workbook_summary)
            hours = cls._resolve_json_route_operation_hours(default_hours, faces)
            total_hours += hours
            normalized_names.append(normalized_name)
            process_operations.append(
                ProcessOperationModel(
                    operation_id=int(operation.id),
                    operation_name=normalized_name,
                    sequence=index,
                    hours=hours,
                    reserve_hours=Decimal('0'),
                    is_outsourceable=int(getattr(operation, 'is_outsourceable', 0) or 0),
                    workstation=getattr(operation, 'workstation', None),
                    quality_std=getattr(operation, 'quality_std', None),
                    description=description,
                    faces=faces,
                )
            )

        process_name = '->'.join(normalized_names)
        process_no = cls._build_json_part_process_no(part_no, mold_no)
        existing_process = await ProcessDao.get_process_by_process_no(db, process_no, include_deleted=True)
        if existing_process:
            refreshed_process = await cls._sync_json_route_process(
                db,
                reusable_process_id=int(existing_process.id),
                process_no=process_no,
                process_name=process_name,
                processing=processing,
                total_hours=total_hours,
                process_operations=process_operations,
            )
            return refreshed_process, False, created_operation_names

        process_model = ProcessModel(
            process_no=process_no,
            process_name=process_name,
            description=processing,
            is_standard=0,
            total_hours=total_hours,
        )
        try:
            async with db.begin_nested():
                db_process = await ProcessDao.add_process_dao(db, process_model)
        except IntegrityError:
            existing_process = await ProcessDao.get_process_by_process_no(db, process_no, include_deleted=True)
            if not existing_process:
                raise
            refreshed_process = await cls._sync_json_route_process(
                db,
                reusable_process_id=int(existing_process.id),
                process_no=process_no,
                process_name=process_name,
                processing=processing,
                total_hours=total_hours,
                process_operations=process_operations,
            )
            return refreshed_process, False, created_operation_names

        await ProcessDao.update_process_operations_dao(db, int(db_process.id), process_operations)
        return db_process, True, created_operation_names

    @classmethod
    async def _sync_json_route_process(
        cls,
        db: AsyncSession,
        reusable_process_id: int,
        process_no: str,
        process_name: str,
        processing: str,
        total_hours: Decimal,
        process_operations: list[ProcessOperationModel],
    ):
        await ProcessDao.edit_process_dao(
            db,
            {
                'id': reusable_process_id,
                'process_no': process_no,
                'process_name': process_name,
                'description': processing,
                'is_standard': 0,
                'total_hours': total_hours,
                'is_deleted': 0,
            },
        )
        await ProcessDao.update_process_operations_dao(db, reusable_process_id, process_operations)
        return await ProcessDao.get_process_by_id(db, reusable_process_id)

    @classmethod
    async def _ensure_operation_for_json_route(
        cls,
        db: AsyncSession,
        operation_name: str,
    ):
        existed_operation = await OperationDao.get_operation_by_name_any(db, operation_name)
        program_sheet_defaults = cls.JSON_OPERATION_PROGRAM_SHEET_DEFAULTS.get(operation_name, {})
        if existed_operation:
            active_update_payload = cls._build_existing_json_operation_program_payload(
                existed_operation,
                program_sheet_defaults,
            )
            if active_update_payload:
                await OperationDao.edit_operation_dao(db, active_update_payload)
            if int(getattr(existed_operation, 'is_deleted', 0) or 0) == 1:
                defaults = cls.JSON_OPERATION_DEFAULTS.get(operation_name, {})
                await OperationDao.edit_operation_dao(
                    db,
                    {
                        'id': existed_operation.id,
                        'is_deleted': 0,
                        'workstation': defaults.get('workstation', getattr(existed_operation, 'workstation', None)),
                        'hours': defaults.get('hours', getattr(existed_operation, 'hours', None)),
                        'is_outsourceable': defaults.get(
                            'is_outsourceable',
                            int(getattr(existed_operation, 'is_outsourceable', 0) or 0),
                        ),
                        **program_sheet_defaults,
                    },
                )
            return existed_operation, False

        defaults = cls.JSON_OPERATION_DEFAULTS.get(operation_name, {})
        operation_no = f"JSON-OP-{hashlib.sha1(operation_name.encode('utf-8')).hexdigest()[:10].upper()}"
        operation_model = OperationModel(
            operation_no=operation_no,
            operation_name=operation_name,
            hours=defaults.get('hours', Decimal('0')),
            is_outsourceable=defaults.get('is_outsourceable', 0),
            workstation=defaults.get('workstation'),
            requires_program_sheet=program_sheet_defaults.get('requires_program_sheet', 0),
            supports_face_detail=program_sheet_defaults.get('supports_face_detail', 0),
            program_sheet_type=program_sheet_defaults.get('program_sheet_type'),
            program_check_mode=program_sheet_defaults.get('program_check_mode'),
            description='JSON 导入自动补齐的标准工序',
        )
        db_operation = await OperationDao.add_operation_dao(db, operation_model)
        return db_operation, True

    @classmethod
    def _build_json_route_operation_faces(
        cls,
        operation_name: str,
        workbook_summary,
    ) -> list[ProcessOperationFaceModel]:
        if not workbook_summary or not getattr(workbook_summary, 'file_name', None):
            return []

        expected_type = ProgramSheetCheckService.infer_expected_machining_type(operation_name)
        if not expected_type:
            return []

        matched_face_codes = [
            face_code
            for face_code in ProgramSheetCheckService.FACE_CODES
            if expected_type in (workbook_summary.face_types.get(face_code) or set())
        ]
        if not matched_face_codes:
            return []

        return [
            ProcessOperationFaceModel(
                face_code=face_code,
                face_name=f'{face_code}面',
                sequence=index,
                plan_hours=ProgramSheetCheckService.get_face_type_adjusted_hours(
                    workbook_summary, face_code, expected_type
                ),
                reserve_hours=Decimal('0'),
                requires_program_sheet=1,
                program_requirement_code=face_code,
                remark=f'根据程序单 {workbook_summary.file_name} 自动配置',
            )
            for index, face_code in enumerate(matched_face_codes, start=1)
        ]

    @classmethod
    def _resolve_json_route_operation_hours(
        cls,
        default_hours: Decimal,
        faces: list[ProcessOperationFaceModel],
    ) -> Decimal:
        if not faces:
            return default_hours
        total_face_hours = sum((cls._parse_decimal(face.plan_hours) or Decimal('0')) for face in faces)
        return total_face_hours if total_face_hours > 0 else default_hours

    @classmethod
    def _build_existing_json_operation_program_payload(
        cls,
        operation,
        program_sheet_defaults: dict[str, Any],
    ) -> dict[str, Any] | None:
        if not program_sheet_defaults:
            return None

        payload: dict[str, Any] = {'id': int(operation.id)}
        changed = False
        for field_name, expected_value in program_sheet_defaults.items():
            if getattr(operation, field_name, None) == expected_value:
                continue
            payload[field_name] = expected_value
            changed = True
        return payload if changed else None

    @classmethod
    def _build_json_part_process_no(cls, part_no: str, mold_no: str) -> str:
        normalized_part_no = (cls._clean(part_no) or '').upper()
        normalized_mold_no = (cls._clean(mold_no) or '').upper()
        source = f'{normalized_mold_no}|{normalized_part_no}'
        digest = hashlib.sha1(source.encode('utf-8')).hexdigest()[:16].upper()
        return f'JSON-PART-{digest}'

    @classmethod
    def _normalize_json_route_step(cls, raw_step: str) -> tuple[str, str]:
        source_text = cls._clean(raw_step)
        if not source_text:
            raise ServiceException('工艺步骤中存在空白节点，请检查 processing 配置')
        normalized_text = re.sub(r'[（(].*?[）)]', '', source_text).strip()
        normalized_text = cls.JSON_OPERATION_ALIAS_MAP.get(normalized_text, normalized_text)
        if not normalized_text:
            raise ServiceException(f'无法识别工艺步骤[{raw_step}]')
        return normalized_text, source_text

    @classmethod
    async def sync_quote_sheet_face_details(
        cls,
        db: AsyncSession,
        process_id: int | None,
        face_details: list[dict[str, Any]],
    ) -> None:
        if process_id is None or not face_details:
            return
        target_process_operation_id = await cls._resolve_quote_sheet_target_process_operation_id(db, process_id)
        if target_process_operation_id is None:
            return
        await cls._upsert_quote_sheet_faces(db, target_process_operation_id, face_details)

    @classmethod
    async def _resolve_quote_sheet_target_process_operation_id(
        cls, db: AsyncSession, process_id: int | None
    ) -> int | None:
        if process_id is None:
            return None
        process_operations = await ProcessDao.get_process_operations(db, int(process_id))
        for item in process_operations:
            if item.id is None:
                continue
            if int(item.requires_program_sheet or 0) != 1:
                continue
            if int(item.supports_face_detail or 0) != 1:
                continue
            if (item.program_sheet_type or '') != 'nc_program':
                continue
            if (item.program_check_mode or 'by_requirement') != 'by_requirement':
                continue
            return int(item.id)
        return None

    @classmethod
    async def _upsert_quote_sheet_faces(
        cls,
        db: AsyncSession,
        process_operation_id: int,
        face_details: list[dict[str, Any]],
    ) -> None:
        normalized_rows = cls._normalize_quote_sheet_face_rows(face_details)
        if not normalized_rows:
            return

        existing_result = await db.execute(
            select(ProcessOperationFace).where(
                ProcessOperationFace.process_operation_id == process_operation_id,
                ProcessOperationFace.is_deleted == 0,
            )
        )
        existing_rows = existing_result.scalars().all()
        existing_map = {(row.face_code or '').strip().upper(): row for row in existing_rows}
        existing_max_sequence = max((int(row.sequence or 0) for row in existing_rows), default=0)
        now = datetime.now()

        for index, row in enumerate(normalized_rows, start=1):
            face_code = row['face_code']
            plan_hours = row['plan_hours']
            matched = existing_map.get(face_code)
            if matched:
                matched.face_name = matched.face_name or f'{face_code}面'
                matched.requires_program_sheet = 1
                matched.program_requirement_code = face_code
                matched.plan_hours = plan_hours
                matched.reserve_hours = matched.reserve_hours if matched.reserve_hours is not None else Decimal('0')
                matched.updated_at = now
                continue

            db.add(
                ProcessOperationFace(
                    process_operation_id=process_operation_id,
                    face_code=face_code,
                    face_name=f'{face_code}面',
                    sequence=existing_max_sequence + index,
                    plan_hours=plan_hours,
                    reserve_hours=Decimal('0'),
                    requires_program_sheet=1,
                    program_requirement_code=face_code,
                    remark='Excel导入同步',
                    created_at=now,
                    updated_at=now,
                    is_deleted=0,
                )
            )

        await db.flush()
        total_result = await db.execute(
            select(
                func.coalesce(func.sum(ProcessOperationFace.plan_hours), 0),
                func.coalesce(func.sum(ProcessOperationFace.reserve_hours), 0),
            ).where(
                ProcessOperationFace.process_operation_id == process_operation_id,
                ProcessOperationFace.is_deleted == 0,
            )
        )
        total_plan_hours, total_reserve_hours = total_result.one()
        await db.execute(
            update(ProcessOperation)
            .where(ProcessOperation.id == process_operation_id)
            .values(hours=total_plan_hours, reserve_hours=total_reserve_hours)
        )

    @classmethod
    def _normalize_quote_sheet_face_rows(cls, face_details: list[dict[str, Any]]) -> list[dict[str, Any]]:
        normalized: list[dict[str, Any]] = []
        for row in face_details:
            face_code = str(row.get('face_code') or '').strip().upper()
            if not face_code:
                continue
            plan_hours = row.get('plan_hours')
            if plan_hours is None:
                continue
            if not isinstance(plan_hours, Decimal):
                parsed_value = cls._parse_decimal(plan_hours)
                if parsed_value is None:
                    continue
                plan_hours = parsed_value
            if plan_hours <= 0:
                continue
            normalized.append({'face_code': face_code, 'plan_hours': plan_hours})
        return normalized

    @classmethod
    def _extract_quote_sheet_face_details(cls, row_dict: dict[str, Any]) -> list[dict[str, Any]]:
        face_details: list[dict[str, Any]] = []
        for config in cls.QUOTE_SHEET_NC_FIELD_MAPPING.values():
            source_code = config['field']
            raw_value = row_dict.get(source_code)
            parsed_value = cls._parse_decimal(raw_value)
            if parsed_value is None or parsed_value <= 0:
                continue
            face_details.append(
                {
                    'face_code': config['face_code'],
                    'plan_hours': parsed_value,
                    'source_code': source_code,
                }
            )
        return face_details

    @classmethod
    async def sync_relation_fields(cls, db: AsyncSession, part: PartModel) -> None:
        if part.mold_id is None:
            part.mold_no = None
            return

        mold = await MoldDao.get_mold_by_id(db, part.mold_id)
        if not mold:
            raise ServiceException('关联模具不存在')

        part.mold_no = mold.mold_no
        process_id = cls._parse_int(part.process_id)
        if process_id is None:
            return
        process = await ProcessDao.get_process_by_id(db, process_id)
        if process:
            part.process_name = cls._clean(process.process_name)

    @staticmethod
    def _find_import_header_row(dataframe: pd.DataFrame) -> int | None:
        for index in range(min(len(dataframe.index), 10)):
            row_values = {PartService._clean(value) for value in dataframe.iloc[index].tolist()}
            if {'零件名称', '编号', '材质'}.issubset(row_values):
                return index
        return None

    @classmethod
    def _import_header_mapping(cls) -> dict[str, str]:
        return {
            '零件名称': 'part_name',
            '编号': 'part_no',
            '材质': 'material',
            '长/mm': 'length',
            '宽/mm': 'width',
            '厚/mm': 'height',
            '数量': 'quantity',
            '重量/kg': 'weight',
            **{header: config['field'] for header, config in cls.QUOTE_SHEET_NC_FIELD_MAPPING.items()},
        }

    @staticmethod
    def _clean(value) -> str | None:
        if value is None:
            return None
        text = str(value).strip()
        return text or None

    @staticmethod
    def _read_attr(source: Any, *names: str) -> Any:
        if source is None:
            return None
        for name in names:
            if isinstance(source, dict) and name in source:
                return source.get(name)
            if hasattr(source, name):
                return getattr(source, name)
        return None

    @classmethod
    def _parse_decimal(cls, value) -> Decimal | None:
        if value in (None, ''):
            return None
        cleaned = str(value).replace(',', '').strip()
        if not cleaned:
            return None
        try:
            return Decimal(cleaned)
        except (InvalidOperation, ValueError, TypeError):
            return None

    @staticmethod
    def _parse_int(value) -> int | None:
        if value in (None, ''):
            return None
        try:
            return int(Decimal(str(value)))
        except (InvalidOperation, ValueError, TypeError):
            return None

    @classmethod
    def _read_excel_dataframe(cls, file_obj, filename: str | None, **kwargs):
        suffix = (filename or '').lower()
        try:
            if suffix.endswith('.xlsx'):
                return pd.read_excel(file_obj, engine='openpyxl', **kwargs)
            if suffix.endswith('.xls'):
                return pd.read_excel(file_obj, engine='xlrd', **kwargs)
            return pd.read_excel(file_obj, **kwargs)
        except ImportError as exc:
            if suffix.endswith('.xls'):
                raise ServiceException(
                    '当前导入的是 .xls 文件，服务端需要安装 xlrd>=2.0.1，或先另存为 .xlsx 后再导入'
                ) from exc
            raise

    @staticmethod
    def _build_dimension(
        length: Decimal | None,
        width: Decimal | None,
        height: Decimal | None,
    ) -> str | None:
        values = [length, width, height]
        if any(value is None for value in values):
            return None
        return ' x '.join(format(value.normalize(), 'f') for value in values)
