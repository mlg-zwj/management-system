import base64
import hashlib
import io
import json
import re
from datetime import datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

import pandas as pd
from openpyxl import load_workbook
from openpyxl.utils import get_column_letter
from sqlalchemy import func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from config.env import ProgramSheetConfig
from exceptions.exception import ServiceException
from module_admin.dao.bom_dao import BomDao
from module_admin.dao.material_requirement_dao import MaterialRequirementDao
from module_admin.dao.mold_dao import MoldDao
from module_admin.dao.mold_import_task_dao import MoldImportTaskDao
from module_admin.dao.operation_dao import OperationDao
from module_admin.dao.part_dao import PartDao
from module_admin.dao.part_nc_requirement_dao import PartNcRequirementDao
from module_admin.dao.process_dao import ProcessDao
from module_admin.dao.work_order_dao import WorkOrderDao
from module_admin.entity.do.part_do import Part
from module_admin.entity.do.process_operation_do import ProcessOperation
from module_admin.entity.do.process_operation_face_do import ProcessOperationFace
from module_admin.entity.vo.operation_vo import OperationModel
from module_admin.entity.vo.part_vo import DeletePartModel, PartModel, PartOutsourceBatchLaunchModel, PartPageQueryModel
from module_admin.entity.vo.process_operation_face_vo import ProcessOperationFaceModel
from module_admin.entity.vo.process_operation_vo import ProcessOperationModel
from module_admin.entity.vo.process_vo import ProcessModel
from module_admin.service.external_hours_lookup_service import ExternalHoursLookupService
from module_admin.service.operation_code_mapping import OperationCodeMapping
from module_admin.service.program_sheet_check_service import ProgramSheetCheckService
from module_entrust.entity.do.entrust_do import EntrustMold, EntrustPart, EntrustProject
from utils.excel_util import ExcelUtil
from utils.log_util import logger


class PartService:
    """
    零件管理服务层
    """

    NC_PROGRAM_STATUS_UNKNOWN = 'unknown'
    NC_PROGRAM_STATUS_READY = 'ready'
    NC_PROGRAM_STATUS_MISSING = 'missing_program'
    NC_PROGRAM_STATUS_NOT_REQUIRED = 'not_required'
    NC_PROGRAM_STATUS_VERIFYING = 'verifying'
    NC_PROGRAM_STATUS_VERIFY_FAILED = 'verify_failed'
    PART_STATUS_OUTSOURCING = 'outsourcing'

    NC_PROGRAM_STATUS_LABEL_MAP = {
        NC_PROGRAM_STATUS_UNKNOWN: '待校验',
        NC_PROGRAM_STATUS_READY: '齐全',
        NC_PROGRAM_STATUS_MISSING: '缺失',
        NC_PROGRAM_STATUS_NOT_REQUIRED: '不涉及',
        NC_PROGRAM_STATUS_VERIFYING: '校验中',
        NC_PROGRAM_STATUS_VERIFY_FAILED: '校验失败',
    }
    _PROCESS_TEXT_SPLIT_RE = re.compile(r'\s*(?:->|→|[-－—,，、])\s*')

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
        '大水磨': {'hours': Decimal('0'), 'workstation': '大水磨工位'},
        'CNC开粗': {'hours': Decimal('0'), 'workstation': 'CNC开粗工位'},
        'CNC钻孔': {'hours': Decimal('0'), 'workstation': 'CNC钻孔工位'},
        '热处理': {'hours': Decimal('0'), 'workstation': '热处理工位', 'is_outsourceable': 1},
        '小磨床': {'hours': Decimal('0'), 'workstation': '小磨床工位'},
        '中丝': {'hours': Decimal('0'), 'workstation': '中丝工位', 'is_outsourceable': 1},
        '快丝': {'hours': Decimal('0'), 'workstation': '快丝工位', 'is_outsourceable': 1},
        '慢丝': {'hours': Decimal('0'), 'workstation': '慢丝工位', 'is_outsourceable': 1},
        '线割': {'hours': Decimal('0'), 'workstation': '线割工位', 'is_outsourceable': 1},
        '电火花': {'hours': Decimal('0'), 'workstation': '电火花工位', 'is_outsourceable': 1},
        '放电加工': {'hours': Decimal('0'), 'workstation': '放电加工工位', 'is_outsourceable': 1},
        '雕刻': {'hours': Decimal('0'), 'workstation': '雕刻工位'},
        '铣床': {'hours': Decimal('0'), 'workstation': '铣床工位'},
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
    JSON_OPERATION_MACHINE_GROUP_MAP = {
        '大水磨': 'GRINDING_LARGE',
        '小磨床': 'GRINDING_SMALL',
        'CNC开粗': 'CNC_ROUGHING',
        'CNC钻孔': 'CNC_DRILLING',
        'CNC精铣': 'CNC_FINISHING',
        '铣床': 'MILLING_MACHINE',
        '钻铣床': 'MILLING_DRILL',
        '中丝': 'WIRE',
        '快丝': 'WIRE',
        '慢丝': 'WIRE',
        '线割': 'WIRE',
        '电火花': 'EDM',
        '放电': 'EDM',
        '放电加工': 'EDM',
        '雕刻': 'ENGRAVING',
        '热处理': 'HEAT',
        '质检': 'QC',
    }

    @classmethod
    async def get_part_list_services(
        cls, db: AsyncSession, query_object: PartPageQueryModel, is_page: bool = False
    ) -> PageModel | list[PartModel]:
        return await PartDao.get_part_list(db, query_object, is_page)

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
            part_ids = [int(part_id) for part_id in part_id_list]
            await BomDao.delete_boms_by_part_ids_hard(db, part_ids)
            await MaterialRequirementDao.hard_delete_by_part_ids(db, part_ids)
            await PartNcRequirementDao.soft_delete_by_part_ids(db, part_ids)
            await PartDao.delete_part_dao(db, part_ids)
            await db.commit()

    @classmethod
    async def get_part_detail_services(cls, db: AsyncSession, part_id: int) -> dict | Part | None:
        part = await PartDao.get_part_by_id(db, part_id)
        if not part:
            return None
        part_dict = {**part.__dict__}
        part_dict.pop('_sa_instance_state', None)
        return part_dict

    @classmethod
    async def launch_part_outsource_project_services(
        cls, db: AsyncSession, part_id: int, current_user_id: int
    ) -> dict:
        part = await PartDao.get_part_by_id(db, part_id)
        if not part or getattr(part, 'is_deleted', 0) == 1:
            raise ServiceException('零件不存在')

        part_no = str(getattr(part, 'part_no', '') or '').strip()
        if not part_no:
            raise ServiceException('零件编号不能为空')

        mold_no = str(getattr(part, 'mold_no', '') or '').strip()
        mold_id = cls._parse_int(getattr(part, 'mold_id', None))
        if not mold_no and mold_id is not None:
            mold = await MoldDao.get_mold_by_id(db, mold_id)
            mold_no = str(getattr(mold, 'mold_no', '') or '').strip() if mold else ''
        if not mold_no:
            raise ServiceException('当前零件未关联模具号，无法发起零件委外')

        now = datetime.now()
        existing_project = (
            await db.execute(
                select(EntrustProject)
                .join(EntrustMold, EntrustMold.project_id == EntrustProject.id)
                .join(
                    EntrustPart,
                    (EntrustPart.project_id == EntrustProject.id) & (EntrustPart.mold_id == EntrustMold.id),
                )
                .where(
                    EntrustProject.outsource_type == 'part',
                    EntrustProject.status != 'completed',
                    EntrustMold.name == mold_no,
                    EntrustPart.part_no == part_no,
                )
                .order_by(EntrustProject.id.desc())
            )
        ).scalars().first()
        if existing_project:
            await cls._mark_part_outsourcing(db, part_id, current_user_id, now)
            await db.commit()
            return cls._build_part_outsource_result(existing_project, created=False)

        project_no = await cls._generate_entrust_project_no(db)
        project = EntrustProject(
            project_no=project_no,
            name=cls._build_part_outsource_project_name(part, mold_no),
            customer='',
            status='drafted',
            drawing_status='none',
            created_by=current_user_id,
            created_at=now,
            outsource_type='part',
        )
        db.add(project)
        await db.flush()

        entrust_mold = EntrustMold(
            project_id=project.id,
            name=mold_no,
            sort_no=1,
            created_at=now,
        )
        db.add(entrust_mold)
        await db.flush()

        db.add(
            EntrustPart(
                project_id=project.id,
                mold_id=entrust_mold.id,
                part_no=part_no,
                part_name=getattr(part, 'part_name', None),
                material=getattr(part, 'material', None),
                qty=int(getattr(part, 'quantity', None) or 1),
                spec=getattr(part, 'dimension', None),
                length_val=getattr(part, 'length', None),
                width_val=getattr(part, 'width', None),
                thickness_val=getattr(part, 'height', None),
                height_val=getattr(part, 'height', None),
                weight_kg=getattr(part, 'weight', None),
                accounting_process=await cls.resolve_part_process_code_route(db, part),
                part_type=getattr(part, 'category', None),
                created_at=now,
            )
        )
        await cls._mark_part_outsourcing(db, part_id, current_user_id, now)
        await db.commit()
        return cls._build_part_outsource_result(project, created=True)

    @classmethod
    async def _mark_part_outsourcing(
        cls, db: AsyncSession, part_id: int, current_user_id: int | None, now: datetime | None = None
    ) -> None:
        await db.execute(
            update(Part)
            .where(Part.id == part_id)
            .values(
                status=cls.PART_STATUS_OUTSOURCING,
                updated_by=current_user_id,
                updated_at=now or datetime.now(),
            )
        )

    @classmethod
    async def batch_launch_part_outsource_project_services(
        cls, db: AsyncSession, request: PartOutsourceBatchLaunchModel, current_user_id: int
    ) -> dict:
        normalized_part_ids: list[int] = []
        seen_part_ids: set[int] = set()
        for raw_part_id in request.part_ids or []:
            part_id = cls._parse_int(raw_part_id)
            if part_id is None or part_id <= 0 or part_id in seen_part_ids:
                continue
            normalized_part_ids.append(part_id)
            seen_part_ids.add(part_id)

        if not normalized_part_ids:
            raise ServiceException('请选择需要发送委外的零件')

        results: list[dict[str, Any]] = []
        failed: list[dict[str, Any]] = []
        for part_id in normalized_part_ids:
            try:
                result = await cls.launch_part_outsource_project_services(db, part_id, current_user_id)
                results.append({'partId': part_id, **result})
            except Exception as exc:
                await db.rollback()
                failed.append({'partId': part_id, 'message': str(exc)})

        created_count = sum(1 for item in results if item.get('created') is True)
        existing_count = sum(1 for item in results if item.get('created') is False)
        return {
            'selectedCount': len(normalized_part_ids),
            'successCount': len(results),
            'createdCount': created_count,
            'existingCount': existing_count,
            'failedCount': len(failed),
            'results': results,
            'failed': failed,
        }

    @classmethod
    async def resolve_part_process_code_route(cls, db: AsyncSession, part: Part) -> str | None:
        process_id = cls._parse_int(getattr(part, 'process_id', None))
        if process_id is not None:
            operation_rows = await ProcessDao.get_process_operations(db, process_id)
            codes: list[str] = []
            for operation in operation_rows:
                code = OperationCodeMapping.resolve_code(
                    getattr(operation, 'operation_name', None),
                    getattr(operation, 'operation_no', None),
                )
                if code:
                    codes.append(code)
            if codes:
                return '-'.join(codes)

        process_name = cls._clean(getattr(part, 'process_name', None))
        return cls._resolve_process_text_code_route(process_name)

    @classmethod
    def _resolve_process_text_code_route(cls, process_text: str | None) -> str | None:
        process_text = cls._clean(process_text)
        if not process_text:
            return None

        direct_code = cls._map_known_process_token(process_text)
        if direct_code:
            return direct_code
        if '工艺路线' in process_text or '/' in process_text:
            return None

        tokens = [token for token in cls._PROCESS_TEXT_SPLIT_RE.split(process_text) if token]
        if len(tokens) <= 1:
            return None

        codes: list[str] = []
        for token in tokens:
            code = cls._map_known_process_token(token)
            if not code:
                return None
            codes.append(code)
        return '-'.join(codes) if codes else None

    @staticmethod
    def _map_known_process_token(token: str | None) -> str | None:
        normalized = OperationCodeMapping.normalize_name(token)
        if not normalized:
            return None
        mapped = OperationCodeMapping.NAME_TO_CODE.get(normalized)
        if mapped:
            return mapped
        known_codes = {str(code).strip() for code in OperationCodeMapping.NAME_TO_CODE.values() if str(code).strip()}
        return normalized if normalized in known_codes else None

    @classmethod
    async def export_parts_by_mold_services(cls, db: AsyncSession, mold_id: int) -> bytes:
        mold = await MoldDao.get_mold_by_id(db, mold_id)
        if not mold:
            raise ServiceException(message='模具不存在，无法导出零件')
        part_list = await PartDao.get_part_list_by_mold_id(db, mold_id)
        if not part_list:
            raise ServiceException(message='当前模具暂无可导出的零件')
        mapping_dict = {
            'moldNo': '模具编号',
            'partNo': '零件编号',
            'partName': '零件名称',
            'processName': '工艺路线',
            'category': '零件类别',
            'material': '材质',
            'dimension': '长宽高',
            'length': '长(mm)',
            'width': '宽(mm)',
            'height': '高(mm)',
            'weight': '重量(KG)',
            'quantity': '数量',
            'completedQuantity': '完成数量',
            'statusText': '状态',
            'drawingNo': '图号',
            'drawingVersion': '图纸版本',
            'hardness': '硬度',
            'surfaceTreatment': '表面处理',
            'ncProgramStatusLabel': 'NC程序状态',
            'ncProgramCheckMessage': 'NC校验说明',
            'createdAtText': '创建时间',
            'updatedAtText': '更新时间',
        }
        export_rows = [cls._normalize_part_export_item(item) for item in part_list]
        return ExcelUtil.export_list2excel(export_rows, mapping_dict)

    @classmethod
    async def get_part_nc_program_attachments_services(cls, db: AsyncSession, part_id: int) -> list[dict[str, Any]]:
        part = await PartDao.get_part_by_id(db, part_id)
        if not part:
            raise ServiceException(message='零件不存在')

        mold_id = cls._parse_int(getattr(part, 'mold_id', None))
        if mold_id is None:
            return []

        latest_task = None
        preferred_task_id = str(getattr(part, 'last_import_task_id', '') or '').strip()
        if preferred_task_id:
            latest_task = await MoldImportTaskDao.get_task_by_task_id(db, preferred_task_id)
        if latest_task is None:
            latest_task = await MoldImportTaskDao.get_latest_task_by_mold_id(db, mold_id)
        if latest_task is None:
            return []

        workspace_root = Path(str(getattr(latest_task, 'workspace_root', '') or '')).resolve()
        sheet_root = workspace_root / '07_Output' / 'Engineering_Sheets'
        if not sheet_root.exists():
            return []

        lookup_index = ProgramSheetCheckService.build_file_lookup_index(sheet_root, '*.xlsx', '*.xlsm')
        workbook_path = ProgramSheetCheckService._resolve_workbook_path(
            sheet_root,
            part,
            lookup_index=lookup_index,
        )
        if workbook_path is None or not workbook_path.exists():
            return []

        workbook = ProgramSheetCheckService.get_workbook_summary(
            {
                'partNo': getattr(part, 'part_no', None),
                'partName': getattr(part, 'part_name', None),
                'moldNo': getattr(part, 'mold_no', None),
                'program_sheet_root': str(sheet_root),
                'program_sheet_lookup_index': lookup_index,
            }
        )
        stat = workbook_path.stat()
        face_codes = sorted((workbook.face_programs or {}).keys()) or sorted((workbook.face_types or {}).keys())
        program_count = sum(
            len(programs)
            for programs_by_type in (workbook.face_programs or {}).values()
            for programs in programs_by_type.values()
        )
        display_file_name = cls._build_nc_program_sheet_display_name(workbook_path)
        return [
            {
                'name': display_file_name,
                'fileName': display_file_name,
                'sourceFileName': workbook_path.name,
                'filePath': str(workbook_path),
                'size': stat.st_size,
                'updatedAt': datetime.fromtimestamp(stat.st_mtime),
                'faceCodes': face_codes,
                'programCount': program_count,
                'source': 'zip_import',
            }
        ]

    @staticmethod
    def _build_nc_program_sheet_display_name(workbook_path: Path) -> str:
        suffix = workbook_path.suffix or '.xlsx'
        stem = workbook_path.stem
        if 'NC程序单' in stem:
            return workbook_path.name
        return f'{stem}-NC程序单{suffix}'

    @classmethod
    def build_nc_program_attachment_preview(cls, workbook_path: Path) -> dict[str, Any]:
        workbook = load_workbook(workbook_path, data_only=False, read_only=False)
        sheets: list[dict[str, Any]] = []
        try:
            for worksheet in workbook.worksheets:
                cells: list[dict[str, Any]] = []
                content_max_row = 0
                content_max_column = 0
                for row in worksheet.iter_rows():
                    for cell in row:
                        value = cell.value
                        if value is None:
                            continue
                        text = str(value)
                        if text == '':
                            continue
                        content_max_row = max(content_max_row, cell.row)
                        content_max_column = max(content_max_column, cell.column)
                        cells.append(
                            {
                                'row': cell.row,
                                'col': cell.column,
                                'value': text,
                            }
                        )

                merge_ranges = []
                for item in worksheet.merged_cells.ranges:
                    has_content = any(
                        cell['row'] >= item.min_row
                        and cell['row'] <= item.max_row
                        and cell['col'] >= item.min_col
                        and cell['col'] <= item.max_col
                        for cell in cells
                    )
                    if has_content:
                        content_max_row = max(content_max_row, item.max_row)
                        content_max_column = max(content_max_column, item.max_col)
                    merge_ranges.append(
                        {
                            'minRow': item.min_row,
                            'maxRow': item.max_row,
                            'minCol': item.min_col,
                            'maxCol': item.max_col,
                        }
                    )
                images: list[dict[str, Any]] = []
                for image_index, image in enumerate(getattr(worksheet, '_images', []) or [], start=1):
                    anchor = getattr(image, 'anchor', None)
                    anchor_from = getattr(anchor, '_from', None)
                    ext = getattr(anchor, 'ext', None)
                    image_bytes = image._data() if hasattr(image, '_data') else b''
                    image_format = (getattr(image, 'format', None) or 'png').lower()
                    from_row = (getattr(anchor_from, 'row', 0) or 0) + 1
                    from_col = (getattr(anchor_from, 'col', 0) or 0) + 1
                    width_px = round((getattr(ext, 'cx', 0) or getattr(image, 'width', 0) or 0) / 9525, 2)
                    height_px = round((getattr(ext, 'cy', 0) or getattr(image, 'height', 0) or 0) / 9525, 2)
                    content_max_row = max(content_max_row, from_row)
                    content_max_column = max(content_max_column, from_col)
                    images.append(
                        {
                            'id': image_index,
                            'name': getattr(image, 'path', None) or f'image-{image_index}',
                            'mimeType': f'image/{image_format}',
                            'src': f'data:image/{image_format};base64,{base64.b64encode(image_bytes).decode("ascii")}'
                            if image_bytes
                            else '',
                            'fromRow': from_row,
                            'fromCol': from_col,
                            'rowOffsetPx': round((getattr(anchor_from, 'rowOff', 0) or 0) / 9525, 2),
                            'colOffsetPx': round((getattr(anchor_from, 'colOff', 0) or 0) / 9525, 2),
                            'widthPx': width_px,
                            'heightPx': height_px,
                        }
                    )
                max_row = content_max_row
                max_column = content_max_column
                column_widths = {
                    index: float(
                        worksheet.column_dimensions[get_column_letter(index)].width
                        or worksheet.sheet_format.defaultColWidth
                        or 8
                    )
                    for index in range(1, max_column + 1)
                }
                row_heights = {
                    index: float(
                        worksheet.row_dimensions[index].height
                        or worksheet.sheet_format.defaultRowHeight
                        or 15
                    )
                    for index in range(1, max_row + 1)
                }
                sheets.append(
                    {
                        'name': worksheet.title,
                        'maxRow': max_row,
                        'maxColumn': max_column,
                        'cells': cells,
                        'merges': merge_ranges,
                        'images': images,
                        'columnWidths': column_widths,
                        'rowHeights': row_heights,
                    }
                )
        finally:
            workbook.close()

        return {
            'fileName': cls._build_nc_program_sheet_display_name(workbook_path),
            'sourceFileName': workbook_path.name,
            'sheets': sheets,
        }

    @classmethod
    async def recheck_part_services(cls, db: AsyncSession, part_id: int, current_user_id: int) -> dict[str, Any]:
        part = await PartDao.get_part_by_id(db, part_id)
        if not part:
            raise ServiceException('关联零件不存在')
        mold_id = cls._parse_int(getattr(part, 'mold_id', None))
        if mold_id is None:
            raise ServiceException('当前零件未关联模具，无法重校验')

        mold = await MoldDao.get_mold_by_id(db, mold_id)
        if not mold:
            raise ServiceException('关联模具不存在，无法重校验')

        latest_task = None
        preferred_task_id = str(getattr(mold, 'last_import_task_id', '') or '').strip()
        if preferred_task_id:
            latest_task = await MoldImportTaskDao.get_task_by_task_id(db, preferred_task_id)
        if latest_task is None:
            latest_task = await MoldImportTaskDao.get_latest_task_by_mold_id(db, mold_id)
        if latest_task is None:
            raise ServiceException('未找到可复用的导入工作区')

        from module_admin.service.mold_service import MoldService
        from module_admin.service.program_sheet_check_service import ProgramSheetCheckService

        workspace_root = Path(str(getattr(latest_task, 'workspace_root', '') or '')).resolve()
        if not workspace_root.exists():
            raise ServiceException('导入工作区不存在，无法重校验')
        json_root = MoldService._resolve_json_root(workspace_root)
        if json_root is None or not json_root.exists():
            raise ServiceException('导入工作区缺少 JSON 目录，无法重校验')

        target_part_no = str(getattr(part, 'part_no', '') or '').strip()
        target_json_file = None
        for json_file in MoldService._collect_json_files(json_root):
            candidate_part_no, _ = cls._parse_json_filename(json_file.name)
            if candidate_part_no == target_part_no:
                target_json_file = json_file
                break
        if target_json_file is None:
            raise ServiceException(f'未找到零件[{target_part_no}]对应的 JSON 文件')

        sheet_root = workspace_root / '07_Output' / 'Engineering_Sheets'
        nc_root = workspace_root / '07_Output' / 'NC_Code'
        program_sheet_lookup_index = ProgramSheetCheckService.build_file_lookup_index(sheet_root, '*.xlsx', '*.xlsm')
        program_nc_directory_index = ProgramSheetCheckService.build_directory_lookup_index(nc_root)
        program_nc_program_lookup_cache: dict[str, dict[str, str]] = {}

        await PartDao.edit_part_dao(
            db,
            {
                'id': getattr(part, 'id', None),
                'import_status': 'enriching',
                'last_import_error': None,
                'last_import_task_id': getattr(latest_task, 'task_id', None),
                'last_verified_at': datetime.now(),
                'nc_program_status': cls.NC_PROGRAM_STATUS_VERIFYING,
                'nc_program_status_label': cls.NC_PROGRAM_STATUS_LABEL_MAP[cls.NC_PROGRAM_STATUS_VERIFYING],
                'nc_program_check_message': None,
                'nc_program_missing_names': None,
                'updated_by': current_user_id,
            },
        )
        await db.commit()

        try:
            return await cls.import_part_json_bytes_services(
                db,
                filename=target_json_file.name,
                contents=target_json_file.read_bytes(),
                current_user_id=current_user_id,
                program_sheet_root=str(sheet_root) if sheet_root.exists() else None,
                program_nc_root=str(nc_root) if nc_root.exists() else None,
                program_sheet_lookup_index=program_sheet_lookup_index,
                program_nc_directory_index=program_nc_directory_index,
                program_nc_program_lookup_cache=program_nc_program_lookup_cache,
                import_task_id=getattr(latest_task, 'task_id', None),
            )
        except Exception as exc:
            await db.rollback()
            await PartDao.edit_part_dao(
                db,
                {
                    'id': getattr(part, 'id', None),
                    'import_status': 'failed',
                    'last_import_error': str(exc)[:500],
                    'last_import_task_id': getattr(latest_task, 'task_id', None),
                    'last_verified_at': datetime.now(),
                    'nc_program_status': cls.NC_PROGRAM_STATUS_VERIFY_FAILED,
                    'nc_program_status_label': cls.NC_PROGRAM_STATUS_LABEL_MAP[cls.NC_PROGRAM_STATUS_VERIFY_FAILED],
                    'nc_program_check_message': str(exc)[:1000],
                    'nc_program_missing_names': None,
                    'updated_by': current_user_id,
                },
            )
            await db.commit()
            raise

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
        enriched_operations = ProgramSheetCheckService.enrich_operations(part, operations)
        return cls._attach_reserve_hours_formulas(enriched_operations)

    @classmethod
    def build_nc_program_snapshot(
        cls,
        part: Any,
        process_operations: list[ProcessOperationModel] | None,
    ) -> dict[str, Any]:
        if not process_operations:
            return {
                'nc_program_status': cls.NC_PROGRAM_STATUS_UNKNOWN,
                'nc_program_status_label': cls.NC_PROGRAM_STATUS_LABEL_MAP[cls.NC_PROGRAM_STATUS_UNKNOWN],
                'nc_program_check_message': '未配置工艺工序',
                'nc_program_missing_names': None,
            }

        enriched_operations = ProgramSheetCheckService.enrich_operations(part, process_operations)
        should_check_program_sheet = any(
            int(getattr(item, 'requires_program_sheet', 0) or 0) == 1
            and (getattr(item, 'program_sheet_type', None) or '') == 'nc_program'
            and (getattr(item, 'program_check_mode', None) or 'by_requirement') == 'by_requirement'
            for item in enriched_operations
        )
        if not should_check_program_sheet:
            return {
                'nc_program_status': cls.NC_PROGRAM_STATUS_NOT_REQUIRED,
                'nc_program_status_label': cls.NC_PROGRAM_STATUS_LABEL_MAP[cls.NC_PROGRAM_STATUS_NOT_REQUIRED],
                'nc_program_check_message': None,
                'nc_program_missing_names': None,
            }

        missing_names = sorted(
            {
                str(program_name).strip()
                for item in enriched_operations
                for program_name in (getattr(item, 'missing_program_names', None) or [])
                if str(program_name or '').strip()
            }
        )
        check_messages = [
            str(getattr(item, 'program_sheet_check_message', '') or '').strip()
            for item in enriched_operations
            if str(getattr(item, 'program_sheet_check_message', '') or '').strip()
        ]
        has_missing_program = any(
            (getattr(item, 'operation_status', None) or '') == cls.NC_PROGRAM_STATUS_MISSING
            for item in enriched_operations
        )
        status = cls.NC_PROGRAM_STATUS_MISSING if has_missing_program else cls.NC_PROGRAM_STATUS_READY
        return {
            'nc_program_status': status,
            'nc_program_status_label': cls.NC_PROGRAM_STATUS_LABEL_MAP[status],
            'nc_program_check_message': '；'.join(dict.fromkeys(check_messages))[:1000] or None,
            'nc_program_missing_names': json.dumps(missing_names, ensure_ascii=False) if missing_names else None,
        }

    @classmethod
    async def refresh_part_nc_program_snapshot(
        cls,
        db: AsyncSession,
        *,
        part_id: int,
        process_id: int | None,
        part_context: Any,
        source: str,
        current_user_id: int | None = None,
        current_status: str | None = None,
    ) -> dict[str, Any]:
        process_operations = (
            await ProcessDao.get_process_operations(db, process_id)
            if process_id is not None and hasattr(db, 'execute')
            else []
        )
        snapshot = cls.build_nc_program_snapshot(part_context, process_operations)
        next_status = str(current_status or '').strip()
        if snapshot['nc_program_status'] == cls.NC_PROGRAM_STATUS_MISSING:
            if next_status not in {'machining', 'completed'}:
                next_status = cls.NC_PROGRAM_STATUS_MISSING
        elif next_status == cls.NC_PROGRAM_STATUS_MISSING:
            next_status = 'pending'

        update_payload = {
            'id': part_id,
            'nc_program_status': snapshot['nc_program_status'],
            'nc_program_status_label': snapshot['nc_program_status_label'],
            'nc_program_check_message': snapshot['nc_program_check_message'],
            'nc_program_missing_names': snapshot['nc_program_missing_names'],
            'nc_program_verified_at': datetime.now(),
            'nc_program_check_source': source,
            'nc_program_check_version': 'v1',
            'last_verified_at': datetime.now(),
        }
        if current_user_id is not None:
            update_payload['updated_by'] = current_user_id
        if next_status:
            update_payload['status'] = next_status
        await PartDao.edit_part_dao(db, update_payload)
        return snapshot

    @classmethod
    async def resolve_runtime_part_status(cls, db: AsyncSession, part: Any) -> str:
        quantity = cls._parse_int(cls._read_attr(part, 'quantity'))
        completed_quantity = cls._parse_int(cls._read_attr(part, 'completed_quantity', 'completedQuantity')) or 0
        current_status = str(cls._read_attr(part, 'status') or '').strip()
        nc_program_status = str(cls._read_attr(part, 'nc_program_status', 'ncProgramStatus') or '').strip()

        if quantity and completed_quantity >= quantity:
            return 'completed'
        if current_status == 'completed':
            return 'completed'
        if nc_program_status == cls.NC_PROGRAM_STATUS_MISSING:
            return cls.NC_PROGRAM_STATUS_MISSING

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
        contents = await file.read()
        await file.close()
        return await cls.import_part_json_bytes_services(
            db,
            filename=getattr(file, 'filename', None),
            contents=contents,
            current_user_id=current_user_id,
        )

    @classmethod
    async def import_part_json_bytes_services(
        cls,
        db: AsyncSession,
        *,
        filename: str | None,
        contents: bytes,
        current_user_id: int,
        program_sheet_root: str | None = None,
        program_nc_root: str | None = None,
        program_sheet_lookup_index: dict[str, list[str]] | None = None,
        program_nc_directory_index: dict[str, list[str]] | None = None,
        program_nc_program_lookup_cache: dict[str, dict[str, str]] | None = None,
        import_task_id: str | None = None,
    ) -> dict[str, Any]:
        if not str(filename or '').lower().endswith('.json'):
            raise ServiceException('仅支持导入 JSON 文件')
        if not contents:
            raise ServiceException('JSON 文件内容为空')

        try:
            payload = json.loads(contents.decode('utf-8-sig'))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise ServiceException('JSON 文件格式不正确，请检查编码和内容') from exc

        part_no, import_mold_no = cls._parse_json_filename(filename)
        mold = await cls._resolve_mold_by_import_no(db, import_mold_no)
        processing = cls._clean(((payload.get('meta_data') or {}).get('processing')))
        if not processing:
            raise ServiceException('JSON 中缺少 meta_data.processing，无法生成工艺路线')

        volume_data = ((payload.get('batch_meta') or {}).get('volume_data') or {})
        length = cls._parse_decimal(volume_data.get('length_mm'))
        width = cls._parse_decimal(volume_data.get('width_mm'))
        height = cls._parse_decimal(volume_data.get('height_mm'))
        dimension = cls._build_dimension(length, width, height)
        workpiece_name = cls._resolve_json_part_name(filename, payload, part_no)
        external_hours_result = await ExternalHoursLookupService.get_part_operation_hours(
            getattr(mold, 'mold_no', None),
            part_no,
        )
        resolved_part_name = cls._resolve_import_part_name(
            json_part_name=workpiece_name,
            remote_part_name=external_hours_result.part_name,
            part_no=part_no,
        )
        external_weight = cls._resolve_external_weight(external_hours_result)
        external_material = cls._clean(external_hours_result.material)
        external_quantity = cls._select_first_positive_int(external_hours_result.quantity)
        external_hardness, external_surface_treatment = cls._resolve_external_requirement_fields(
            external_hours_result.heat_treatment
        )
        workbook_summary = ProgramSheetCheckService.get_workbook_summary(
            {
                'part_no': part_no,
                'mold_no': getattr(mold, 'mold_no', None),
                'part_name': resolved_part_name,
                'program_sheet_root': program_sheet_root,
                'program_nc_root': program_nc_root,
                'program_sheet_lookup_index': program_sheet_lookup_index,
                'program_nc_directory_index': program_nc_directory_index,
                'program_nc_program_lookup_cache': program_nc_program_lookup_cache,
            }
        )
        process, process_created, created_operation_names = await cls._get_or_create_process_by_json_route(
            db,
            processing,
            part_no=part_no,
            mold_no=getattr(mold, 'mold_no', None),
            part_name=resolved_part_name,
            workbook_summary=workbook_summary,
            external_hours_result=external_hours_result,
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
        resolved_length = cls._select_first_decimal(
            length,
            cls._parse_decimal(getattr(existed_part, 'length', None)) if existed_part else None,
        )
        resolved_width = cls._select_first_decimal(
            width,
            cls._parse_decimal(getattr(existed_part, 'width', None)) if existed_part else None,
        )
        resolved_height = cls._select_first_decimal(
            height,
            cls._parse_decimal(getattr(existed_part, 'height', None)) if existed_part else None,
        )
        resolved_dimension = cls._build_dimension(resolved_length, resolved_width, resolved_height) or cls._select_first_text(
            dimension,
            cls._clean(getattr(existed_part, 'dimension', None)) if existed_part else None,
        )
        resolved_weight = cls._select_first_decimal(
            external_weight,
            cls._parse_decimal(getattr(existed_part, 'weight', None)) if existed_part else None,
        )
        resolved_material = cls._select_first_text(
            external_material,
            cls._clean(getattr(existed_part, 'material', None)) if existed_part else None,
        )
        resolved_quantity = cls._select_first_positive_int(
            external_quantity,
            cls._parse_int(getattr(existed_part, 'quantity', None)) if existed_part else None,
        )
        resolved_hardness = cls._select_first_text(
            cls._clean(getattr(existed_part, 'hardness', None)) if existed_part else None,
            external_hardness,
        )
        resolved_surface_treatment = cls._select_first_text(
            cls._clean(getattr(existed_part, 'surface_treatment', None)) if existed_part else None,
            external_surface_treatment,
        )

        if existed_part:
            await PartDao.edit_part_dao(
                db,
                {
                    'id': existed_part.id,
                    'mold_id': mold_id,
                    'mold_no': mold_no,
                    'part_no': part_no,
                    'part_name': resolved_part_name,
                    'process_id': process_id,
                    'process_name': normalized_process_name,
                    'material': resolved_material,
                    'hardness': resolved_hardness,
                    'surface_treatment': resolved_surface_treatment,
                    'length': resolved_length,
                    'width': resolved_width,
                    'height': resolved_height,
                    'dimension': resolved_dimension,
                    'weight': resolved_weight,
                    'quantity': resolved_quantity,
                    'status': getattr(existed_part, 'status', None) or 'pending',
                    'import_status': 'ready',
                    'last_import_task_id': import_task_id,
                    'last_import_error': None,
                    'last_verified_at': datetime.now(),
                    'nc_program_status': cls.NC_PROGRAM_STATUS_VERIFYING,
                    'nc_program_status_label': cls.NC_PROGRAM_STATUS_LABEL_MAP[cls.NC_PROGRAM_STATUS_VERIFYING],
                    'nc_program_check_message': None,
                    'nc_program_missing_names': None,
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
                partName=resolved_part_name,
                processId=process_id,
                processName=normalized_process_name,
                material=resolved_material,
                hardness=resolved_hardness,
                surfaceTreatment=resolved_surface_treatment,
                length=resolved_length,
                width=resolved_width,
                height=resolved_height,
                dimension=resolved_dimension,
                weight=resolved_weight,
                quantity=resolved_quantity,
                status='pending',
                importStatus='ready',
                lastImportTaskId=import_task_id,
                lastImportError=None,
                ncProgramStatus=cls.NC_PROGRAM_STATUS_VERIFYING,
                ncProgramStatusLabel=cls.NC_PROGRAM_STATUS_LABEL_MAP[cls.NC_PROGRAM_STATUS_VERIFYING],
                lastVerifiedAt=datetime.now(),
                createdBy=current_user_id,
            )
            await cls.validate_part_uniqueness(db, part_model)
            db_part = await PartDao.add_part_dao(db, part_model)
            part_id = int(db_part.id)

        part_runtime_context = {
            'id': part_id,
            'part_no': part_no,
            'mold_no': mold_no,
            'part_name': resolved_part_name,
            'program_sheet_root': program_sheet_root,
            'program_nc_root': program_nc_root,
            'program_sheet_lookup_index': program_sheet_lookup_index,
            'program_nc_directory_index': program_nc_directory_index,
            'program_nc_program_lookup_cache': program_nc_program_lookup_cache,
        }
        await cls.refresh_part_nc_program_snapshot(
            db,
            part_id=part_id,
            process_id=process_id_value,
            part_context=part_runtime_context,
            source='mold_import',
            current_user_id=current_user_id,
            current_status=getattr(existed_part, 'status', None) if existed_part else 'pending',
        )

        await db.commit()
        return {
            'action': result_action,
            'partId': part_id,
            'partNo': part_no,
            'partName': resolved_part_name,
            'moldId': mold_id,
            'moldNo': mold_no,
            'processId': process_id_value,
            'processName': process_name,
            'processCreated': process_created,
            'createdOperations': created_operation_names,
            'externalPartName': external_hours_result.part_name,
            'externalWeightKg': external_weight,
            'externalMaterial': external_material,
            'externalQuantity': external_quantity,
            'externalHeatTreatment': cls._clean(external_hours_result.heat_treatment),
        }

    @classmethod
    async def import_part_json_skeleton_bytes_services(
        cls,
        db: AsyncSession,
        *,
        filename: str | None,
        contents: bytes,
        current_user_id: int,
        import_task_id: str | None = None,
    ) -> dict[str, Any]:
        if not str(filename or '').lower().endswith('.json'):
            raise ServiceException('浠呮敮鎸佸鍏?JSON 鏂囦欢')
        if not contents:
            raise ServiceException('JSON 鏂囦欢鍐呭涓虹┖')

        try:
            payload = json.loads(contents.decode('utf-8-sig'))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise ServiceException('JSON 鏂囦欢鏍煎紡涓嶆纭紝璇锋鏌ョ紪鐮佸拰鍐呭') from exc

        part_no, import_mold_no = cls._parse_json_filename(filename)
        mold = await cls._resolve_mold_by_import_no(db, import_mold_no)
        volume_data = ((payload.get('batch_meta') or {}).get('volume_data') or {})
        length = cls._parse_decimal(volume_data.get('length_mm'))
        width = cls._parse_decimal(volume_data.get('width_mm'))
        height = cls._parse_decimal(volume_data.get('height_mm'))
        dimension = cls._build_dimension(length, width, height)
        resolved_part_name = cls._resolve_json_part_name(filename, payload, part_no)
        existed_part = await PartDao.get_part_by_mold_and_part_no(
            db,
            getattr(mold, 'id', None),
            part_no,
            include_deleted=True,
        )

        result_action = 'created'
        if existed_part:
            resolved_length = cls._select_first_decimal(length, getattr(existed_part, 'length', None))
            resolved_width = cls._select_first_decimal(width, getattr(existed_part, 'width', None))
            resolved_height = cls._select_first_decimal(height, getattr(existed_part, 'height', None))
            await PartDao.edit_part_dao(
                db,
                {
                    'id': getattr(existed_part, 'id', None),
                    'mold_id': getattr(mold, 'id', None),
                    'mold_no': getattr(mold, 'mold_no', None),
                    'part_no': part_no,
                    'part_name': resolved_part_name,
                    'length': resolved_length,
                    'width': resolved_width,
                    'height': resolved_height,
                    'dimension': cls._build_dimension(resolved_length, resolved_width, resolved_height)
                    or getattr(existed_part, 'dimension', None),
                    'material': getattr(existed_part, 'material', None),
                    'quantity': cls._select_first_positive_int(getattr(existed_part, 'quantity', None)) or 1,
                    'status': getattr(existed_part, 'status', None) or 'pending',
                    'import_status': 'skeleton_only',
                    'last_import_task_id': import_task_id,
                    'last_import_error': None,
                    'nc_program_status': cls.NC_PROGRAM_STATUS_UNKNOWN,
                    'nc_program_status_label': cls.NC_PROGRAM_STATUS_LABEL_MAP[cls.NC_PROGRAM_STATUS_UNKNOWN],
                    'nc_program_check_message': None,
                    'nc_program_missing_names': None,
                    'is_deleted': 0,
                    'updated_by': current_user_id,
                },
            )
            part_id = int(getattr(existed_part, 'id', 0) or 0)
            result_action = 'updated'
        else:
            part_model = PartModel(
                moldId=getattr(mold, 'id', None),
                moldNo=getattr(mold, 'mold_no', None),
                partNo=part_no,
                partName=resolved_part_name,
                length=length,
                width=width,
                height=height,
                dimension=dimension,
                quantity=1,
                status='pending',
                importStatus='skeleton_only',
                lastImportTaskId=import_task_id,
                lastImportError=None,
                ncProgramStatus=cls.NC_PROGRAM_STATUS_UNKNOWN,
                ncProgramStatusLabel=cls.NC_PROGRAM_STATUS_LABEL_MAP[cls.NC_PROGRAM_STATUS_UNKNOWN],
                createdBy=current_user_id,
            )
            await cls.validate_part_uniqueness(db, part_model)
            db_part = await PartDao.add_part_dao(db, part_model)
            part_id = int(getattr(db_part, 'id', 0) or 0)

        return {
            'action': result_action,
            'partId': part_id,
            'partNo': part_no,
            'partName': resolved_part_name,
            'moldId': int(getattr(mold, 'id', 0) or 0),
            'moldNo': str(getattr(mold, 'mold_no', '') or ''),
            'importStatus': 'skeleton_only',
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
    def _resolve_import_part_name(
        cls,
        json_part_name: str | None,
        remote_part_name: str | None,
        part_no: str | None,
    ) -> str:
        normalized_json_name = cls._clean(json_part_name)
        normalized_remote_name = cls._clean(remote_part_name)
        normalized_part_no = cls._clean(part_no)

        if normalized_json_name and normalized_json_name != normalized_part_no:
            return normalized_json_name
        if normalized_remote_name:
            return normalized_remote_name
        return normalized_json_name or normalized_part_no or ''

    @classmethod
    def _resolve_external_weight(cls, external_hours_result) -> Decimal | None:
        return cls._select_first_decimal(
            cls._parse_decimal(getattr(external_hours_result, 'weight_kg', None)),
            cls._parse_decimal(getattr(external_hours_result, 'calculated_weight_kg', None)),
        )

    @classmethod
    def _resolve_external_requirement_fields(cls, heat_treatment: str | None) -> tuple[str | None, str | None]:
        normalized = cls._clean(heat_treatment)
        if not normalized:
            return None, None
        if cls._looks_like_hardness_requirement(normalized):
            return normalized[:50], None
        return None, normalized[:100]

    @staticmethod
    def _looks_like_hardness_requirement(value: str) -> bool:
        return bool(
            re.search(r'(HRC|HB|HV|HS|HSD|硬度|热处理|淬火|回火|渗氮|氮化|\d+\s*~\s*\d+)', value, re.IGNORECASE)
        )

    @classmethod
    def _select_first_decimal(cls, *values) -> Decimal | None:
        for value in values:
            parsed = cls._parse_decimal(value)
            if parsed is not None:
                return parsed
        return None

    @classmethod
    def _select_first_positive_int(cls, *values) -> int | None:
        for value in values:
            parsed = cls._parse_int(value)
            if parsed is not None and parsed > 0:
                return parsed
        return None

    @classmethod
    def _normalize_part_export_item(cls, item: dict | Part) -> dict:
        def read(field_name: str):
            if isinstance(item, dict):
                return item.get(field_name)
            return getattr(item, field_name, None)

        return {
            'moldNo': read('mold_no'),
            'partNo': read('part_no'),
            'partName': read('part_name'),
            'processName': read('process_name'),
            'category': read('category'),
            'material': read('material'),
            'dimension': read('dimension'),
            'length': cls._decimal_text(read('length')),
            'width': cls._decimal_text(read('width')),
            'height': cls._decimal_text(read('height')),
            'weight': cls._decimal_text(read('weight')),
            'quantity': read('quantity'),
            'completedQuantity': read('completed_quantity'),
            'hardness': read('hardness'),
            'surfaceTreatment': read('surface_treatment'),
            'statusText': cls._part_status_text(read('status')),
            'ncProgramStatusLabel': read('nc_program_status_label'),
            'ncProgramCheckMessage': read('nc_program_check_message'),
            'createdAtText': cls._datetime_text(read('created_at')),
            'updatedAtText': cls._datetime_text(read('updated_at')),
        }

    @staticmethod
    def _part_status_text(value: str | None) -> str:
        mapping = {
            'pending': '待加工',
            'maching': '加工中',
            'machining': '加工中',
            'missing_program': '缺NC程序',
            'completed': '已完成',
        }
        return mapping.get(str(value or ''), str(value or '') or '-')

    @staticmethod
    def _datetime_text(value) -> str:
        if not value:
            return ''
        if isinstance(value, datetime):
            return value.strftime('%Y-%m-%d %H:%M:%S')
        return str(value)

    @classmethod
    def _decimal_text(cls, value) -> str:
        parsed = cls._parse_decimal(value)
        if parsed is None:
            return ''
        return format(parsed.normalize(), 'f')

    @classmethod
    def _select_first_text(cls, *values) -> str | None:
        for value in values:
            cleaned = cls._clean(value)
            if cleaned:
                return cleaned
        return None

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
        part_name: str | None = None,
        workbook_summary=None,
        external_hours_result=None,
    ):
        raw_steps = [item for item in (cls._clean(step) for step in processing.split('->')) if item]
        if not raw_steps:
            raise ServiceException('工艺路线为空，无法创建工艺')

        process_operations: list[ProcessOperationModel] = []
        normalized_names: list[str] = []
        created_operation_names: list[str] = []
        total_hours = Decimal('0')
        if external_hours_result is None:
            external_hours_result = await ExternalHoursLookupService.get_part_operation_hours(mold_no, part_no)

        for index, raw_step in enumerate(raw_steps, start=1):
            normalized_name, description = cls._normalize_json_route_step(raw_step)
            operation, created = await cls._ensure_operation_for_json_route(db, normalized_name)
            if created:
                created_operation_names.append(normalized_name)

            default_hours = cls._parse_decimal(getattr(operation, 'hours', None)) or Decimal('0')
            faces = cls._build_json_route_operation_faces(normalized_name, workbook_summary)
            hours = cls._resolve_json_route_operation_hours(
                default_hours,
                faces,
                external_hours_result.hours_by_operation.get(normalized_name),
            )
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
                    requires_program_sheet=int(getattr(operation, 'requires_program_sheet', 0) or 0),
                    supports_face_detail=int(getattr(operation, 'supports_face_detail', 0) or 0),
                    requires_face_detail=int(getattr(operation, 'requires_face_detail', 0) or 0),
                    program_sheet_type=getattr(operation, 'program_sheet_type', None),
                    program_check_mode=getattr(operation, 'program_check_mode', None),
                    quality_std=getattr(operation, 'quality_std', None),
                    description=description,
                    faces=faces,
                )
            )

        process_operations = [
            ProgramSheetCheckService._enrich_operation(operation, workbook_summary)
            for operation in process_operations
        ]
        total_hours = sum((cls._parse_decimal(operation.hours) or Decimal('0')) for operation in process_operations)
        cls._apply_json_route_reserve_hours(process_operations)
        requested_external_operations = [
            operation_name
            for operation_name in normalized_names
            if ExternalHoursLookupService.is_external_operation(operation_name)
        ]
        zero_or_missing_external_operations = [
            operation_name
            for operation_name in requested_external_operations
            if cls._is_zero_or_missing_hour(external_hours_result.hours_by_operation.get(operation_name))
        ]
        if requested_external_operations:
            logger.info(
                'JSON导入外部工时摘要 mold_no={} part_no={} requested_external_operations={} matched_job_id={} '
                'matched_subgraph_id={} process_description={} reserve_summary={} zero_or_missing_external_operations={}',
                mold_no,
                part_no,
                requested_external_operations,
                external_hours_result.job_id,
                external_hours_result.subgraph_id,
                external_hours_result.process_description,
                cls._build_operation_reserve_summary(process_operations),
                zero_or_missing_external_operations,
            )
            if zero_or_missing_external_operations:
                logger.warning(
                    'JSON导入存在未取到工时的非NC工序 mold_no={} part_no={} matched_job_id={} '
                    'matched_subgraph_id={} missing_or_zero_operations={}',
                    mold_no,
                    part_no,
                    external_hours_result.job_id,
                    external_hours_result.subgraph_id,
                    zero_or_missing_external_operations,
                )

        process_name = cls._build_json_part_process_name(part_no, mold_no, part_name)
        process_no = cls._build_json_part_process_no(part_no, mold_no)
        existing_process = await ProcessDao.get_process_by_process_no(db, process_no, include_deleted=True)
        if not existing_process:
            existing_process = await cls._get_existing_json_part_process_by_old_no(db, part_no, mold_no)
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
        operation_no = OperationCodeMapping.resolve_code(operation_name)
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
        external_hours: Decimal | None = None,
    ) -> Decimal:
        if faces:
            total_face_hours = sum((cls._parse_decimal(face.plan_hours) or Decimal('0')) for face in faces)
            if total_face_hours > 0:
                return total_face_hours
        if external_hours is not None:
            return external_hours
        return default_hours

    @classmethod
    def _build_existing_json_operation_program_payload(
        cls,
        operation,
        program_sheet_defaults: dict[str, Any],
    ) -> dict[str, Any] | None:
        payload: dict[str, Any] = {'id': int(operation.id)}
        changed = False
        mapped_operation_no = OperationCodeMapping.resolve_code(
            getattr(operation, 'operation_name', None),
            getattr(operation, 'operation_no', None),
        )
        if mapped_operation_no and getattr(operation, 'operation_no', None) != mapped_operation_no:
            payload['operation_no'] = mapped_operation_no
            changed = True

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
        if normalized_mold_no and normalized_part_no:
            return f'GY-{normalized_mold_no}-{normalized_part_no}'
        if normalized_part_no:
            return f'GY-{normalized_part_no}'
        source = f'{normalized_mold_no}|{normalized_part_no}'
        digest = hashlib.sha1(source.encode('utf-8')).hexdigest()[:16].upper()
        return f'JSON-PART-{digest}'

    @classmethod
    def _build_legacy_json_part_process_no(cls, part_no: str, mold_no: str) -> str:
        normalized_part_no = (cls._clean(part_no) or '').upper()
        normalized_mold_no = (cls._clean(mold_no) or '').upper()
        source = f'{normalized_mold_no}|{normalized_part_no}'
        digest = hashlib.sha1(source.encode('utf-8')).hexdigest()[:16].upper()
        return f'JSON-PART-{digest}'

    @classmethod
    def _build_json_part_process_name(cls, part_no: str, mold_no: str, part_name: str | None = None) -> str:
        parts = [
            cls._clean(mold_no),
            cls._clean(part_no),
            cls._clean(part_name),
        ]
        label = ' / '.join(item for item in parts if item)
        return f'{label} 工艺路线' if label else '零件工艺路线'

    @classmethod
    async def _get_existing_json_part_process_by_old_no(cls, db: AsyncSession, part_no: str, mold_no: str):
        legacy_process_no = cls._build_legacy_json_part_process_no(part_no, mold_no)
        return await ProcessDao.get_process_by_process_no(db, legacy_process_no, include_deleted=True)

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

    @staticmethod
    def _is_zero_or_missing_hour(value: Decimal | None) -> bool:
        return value is None or value <= 0

    @classmethod
    def _apply_json_route_reserve_hours(cls, process_operations: list[ProcessOperationModel]) -> None:
        face_change_hours = cls._get_program_decimal_config('program_reserve_face_change_hours')
        machine_change_hours = cls._get_program_decimal_config('program_reserve_machine_change_hours')

        for operation in process_operations:
            operation.reserve_hours = Decimal('0')
            if face_change_hours > 0:
                cls._apply_face_change_reserve(operation, face_change_hours)
            if machine_change_hours > 0 and cls._should_apply_base_reserve(operation):
                cls._append_operation_reserve(operation, machine_change_hours)
            cls._refresh_operation_reserve_hours(operation)

    @classmethod
    def _apply_face_change_reserve(cls, operation: ProcessOperationModel, face_change_hours: Decimal) -> None:
        if not operation.faces:
            return
        for face in operation.faces:
            face.reserve_hours = face_change_hours

    @classmethod
    def _should_apply_base_reserve(cls, operation: ProcessOperationModel) -> bool:
        operation_name = cls._clean(getattr(operation, 'operation_name', None)) or ''
        return operation_name != '质检'

    @classmethod
    def _append_operation_reserve(
        cls,
        operation: ProcessOperationModel,
        reserve_hours: Decimal,
    ) -> None:
        if reserve_hours <= 0:
            return
        current_operation_reserve = cls._parse_decimal(operation.reserve_hours) or Decimal('0')
        operation.reserve_hours = current_operation_reserve + reserve_hours

    @classmethod
    def _refresh_operation_reserve_hours(cls, operation: ProcessOperationModel) -> None:
        base_operation_reserve = cls._parse_decimal(operation.reserve_hours) or Decimal('0')
        if operation.faces:
            face_reserve_total = sum(
                (cls._parse_decimal(face.reserve_hours) or Decimal('0')) for face in operation.faces
            )
            operation.reserve_hours = base_operation_reserve + face_reserve_total
            return
        operation.reserve_hours = base_operation_reserve

    @classmethod
    def _build_operation_reserve_summary(cls, process_operations: list[ProcessOperationModel]) -> list[dict[str, str]]:
        summary: list[dict[str, str]] = []
        for operation in process_operations:
            reserve_hours = cls._parse_decimal(getattr(operation, 'reserve_hours', None)) or Decimal('0')
            if reserve_hours <= 0:
                continue
            summary.append(
                {
                    'operation_name': cls._clean(getattr(operation, 'operation_name', None)) or '',
                    'reserve_hours': str(reserve_hours),
                }
            )
        return summary

    @staticmethod
    def _get_program_decimal_config(field_name: str) -> Decimal:
        value = getattr(ProgramSheetConfig, field_name, 0)
        try:
            return Decimal(str(value))
        except (InvalidOperation, TypeError, ValueError):
            return Decimal('0')

    @classmethod
    def _attach_reserve_hours_formulas(
        cls, operations: list[ProcessOperationModel]
    ) -> list[ProcessOperationModel]:
        formula_operations: list[ProcessOperationModel] = []
        for operation in operations:
            face_models = [
                face.model_copy(
                    update={
                        'reserve_hours_formula': cls._build_face_reserve_formula(face),
                    }
                )
                for face in (operation.faces or [])
            ]
            formula_operations.append(
                operation.model_copy(
                    update={
                        'faces': face_models,
                        'reserve_hours_formula': cls._build_operation_reserve_formula(operation, face_models),
                    }
                )
            )
        return formula_operations

    @classmethod
    def _build_face_reserve_formula(cls, face: ProcessOperationFaceModel) -> str | None:
        reserve_hours = cls._parse_decimal(getattr(face, 'reserve_hours', None)) or Decimal('0')
        if reserve_hours <= 0:
            return None
        return cls._format_formula_decimal(reserve_hours)

    @classmethod
    def _build_operation_reserve_formula(
        cls,
        operation: ProcessOperationModel,
        faces: list[ProcessOperationFaceModel],
    ) -> str | None:
        total_reserve = cls._parse_decimal(getattr(operation, 'reserve_hours', None)) or Decimal('0')
        if total_reserve <= 0:
            return None

        face_reserves = [
            cls._parse_decimal(getattr(face, 'reserve_hours', None)) or Decimal('0')
            for face in (faces or [])
            if (cls._parse_decimal(getattr(face, 'reserve_hours', None)) or Decimal('0')) > 0
        ]
        face_reserve_total = sum(face_reserves, Decimal('0'))
        base_reserve = total_reserve - face_reserve_total
        if base_reserve < 0:
            base_reserve = Decimal('0')

        expression_parts: list[str] = []
        if base_reserve > 0:
            expression_parts.append(cls._format_formula_decimal(base_reserve))

        if face_reserves:
            uniform_face_reserve = all(item == face_reserves[0] for item in face_reserves)
            if uniform_face_reserve and len(face_reserves) > 1:
                expression_parts.append(
                    f'{cls._format_formula_decimal(face_reserves[0])}x{len(face_reserves)}'
                )
            else:
                expression_parts.extend(cls._format_formula_decimal(item) for item in face_reserves)

        if not expression_parts:
            return cls._format_formula_decimal(total_reserve)

        expression = '+'.join(expression_parts)
        if len(expression_parts) == 1 and expression == cls._format_formula_decimal(total_reserve):
            return expression
        return f'{expression}={cls._format_formula_decimal(total_reserve)}'

    @staticmethod
    def _format_formula_decimal(value: Decimal | None) -> str:
        if value is None:
            return '0.0'
        normalized = value.quantize(Decimal('0.01')).normalize()
        text = format(normalized, 'f')
        if '.' not in text:
            return f'{text}.0'
        text = text.rstrip('0').rstrip('.')
        if '.' not in text:
            return f'{text}.0'
        return text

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
        existing_face_reserve_total = sum((cls._parse_decimal(row.reserve_hours) or Decimal('0')) for row in existing_rows)
        current_operation_result = await db.execute(
            select(ProcessOperation.reserve_hours).where(ProcessOperation.id == process_operation_id)
        )
        current_operation_reserve = cls._parse_decimal(current_operation_result.scalar_one_or_none()) or Decimal('0')
        base_operation_reserve = current_operation_reserve - existing_face_reserve_total
        if base_operation_reserve < 0:
            base_operation_reserve = Decimal('0')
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
            .values(hours=total_plan_hours, reserve_hours=base_operation_reserve + total_reserve_hours)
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
    def _build_part_outsource_project_name(part: Part, mold_no: str) -> str:
        part_no = str(getattr(part, 'part_no', '') or '').strip()
        part_name = str(getattr(part, 'part_name', '') or '').strip()
        return '零件委外-' + ' / '.join([item for item in [mold_no, part_no, part_name] if item])

    @staticmethod
    def _build_part_outsource_result(project: EntrustProject, created: bool) -> dict:
        return {
            'projectId': project.id,
            'projectNo': project.project_no,
            'name': project.name,
            'outsourceType': project.outsource_type,
            'status': project.status,
            'created': created,
        }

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
