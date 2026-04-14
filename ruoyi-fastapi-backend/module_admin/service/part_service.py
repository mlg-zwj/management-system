import io
from decimal import Decimal, InvalidOperation
from typing import Any

import pandas as pd
from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from exceptions.exception import ServiceException
from module_admin.dao.mold_dao import MoldDao
from module_admin.dao.part_dao import PartDao
from module_admin.dao.part_nc_requirement_dao import PartNcRequirementDao
from module_admin.dao.process_dao import ProcessDao
from module_admin.entity.do.part_do import Part
from module_admin.entity.vo.part_nc_requirement_vo import PartNcRequirementModel
from module_admin.entity.vo.part_vo import DeletePartModel, PartModel, PartPageQueryModel


class PartService:
    """
    零件管理服务层
    """

    QUOTE_SHEET_NC_FIELD_MAPPING = {
        'NC主视图(h)': {'field': 'nc_main_view_hours', 'requirement_code': 'A'},
        'NC背面(h)': {'field': 'nc_back_view_hours', 'requirement_code': 'B'},
        'NC侧面正面(h)': {'field': 'nc_side_front_hours', 'requirement_code': 'C'},
        'NC侧背(h)': {'field': 'nc_side_back_hours', 'requirement_code': 'D'},
        'NC正面(h)': {'field': 'nc_front_view_hours', 'requirement_code': 'E'},
        'NC正面的背面(h)': {'field': 'nc_front_back_view_hours', 'requirement_code': 'F'},
    }

    @classmethod
    async def get_part_list_services(
        cls, db: AsyncSession, query_object: PartPageQueryModel, is_page: bool = False
    ) -> PageModel | list[PartModel]:
        return await PartDao.get_part_list(db, query_object, is_page)

    @classmethod
    async def add_part_services(cls, db: AsyncSession, part: PartModel) -> None:
        await cls.sync_relation_fields(db, part)
        await PartDao.add_part_dao(db, part)
        await db.commit()

    @classmethod
    async def edit_part_services(cls, db: AsyncSession, part: PartModel) -> None:
        await cls.sync_relation_fields(db, part)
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
        summary_map = await PartNcRequirementDao.build_summary_map(db, [int(part_id)])
        summary = summary_map.get(int(part_id), {})
        part_dict = {
            **part.__dict__,
            'nc_requirement_count': int(summary.get('requirement_count') or 0),
            'nc_requirement_codes': summary.get('requirement_codes'),
        }
        part_dict.pop('_sa_instance_state', None)
        return part_dict

    @classmethod
    async def import_part_excel_services(
        cls,
        db: AsyncSession,
        file,
        mold_id: int,
        current_user_id: int,
    ) -> dict:
        """
        导入零件 Excel，同时同步零件基础信息与报价单 NC 需求。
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
            nc_requirements = cls._extract_quote_sheet_nc_requirements(row_dict)

            if not part_no:
                raise ServiceException(f'第 {excel_index + 1} 行缺少编号')
            if not part_name:
                raise ServiceException(f'第 {excel_index + 1} 行缺少零件名称')

            dimension = cls._build_dimension(length, width, height)
            exists_part = await PartDao.get_part_by_part_no(db, part_no)
            if not exists_part:
                exists_part = await PartDao.get_part_by_part_no_any(db, part_no)

            if (
                exists_part
                and int(getattr(exists_part, 'is_deleted', 0) or 0) == 0
                and exists_part.mold_id not in (None, mold_id)
            ):
                raise ServiceException(
                    f'零件编号[{part_no}]已绑定其他模具[{exists_part.mold_no or exists_part.mold_id}]，请先确认数据后再导入'
                )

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
                await cls.sync_quote_sheet_nc_requirements(
                    db=db,
                    part_id=int(exists_part.id),
                    process_id=cls._parse_int(exists_part.process_id),
                    requirements=nc_requirements,
                    current_user_id=current_user_id,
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
            created_part = await PartDao.add_part_dao(db, part_model)
            await cls.sync_quote_sheet_nc_requirements(
                db=db,
                part_id=int(created_part.id),
                process_id=cls._parse_int(part_model.process_id),
                requirements=nc_requirements,
                current_user_id=current_user_id,
            )
            create_count += 1

        await db.commit()
        return {
            'totalCount': int(len(detail_df.index)),
            'createCount': create_count,
            'updateCount': update_count,
        }

    @classmethod
    async def sync_quote_sheet_nc_requirements(
        cls,
        db: AsyncSession,
        part_id: int,
        process_id: int | None,
        requirements: list[dict[str, str]],
        current_user_id: int,
    ) -> None:
        source_codes = [item['source_code'] for item in requirements if item.get('source_code')]
        await PartNcRequirementDao.soft_delete_by_part_source(db, part_id, 'quote_sheet', source_codes or None)
        if not requirements:
            return

        target_operation_id = await cls._resolve_quote_sheet_target_operation_id(db, process_id)
        for item in requirements:
            requirement = PartNcRequirementModel(
                part_id=part_id,
                process_id=process_id,
                operation_id=target_operation_id,
                requirement_type='nc_program',
                requirement_code=item['requirement_code'],
                required_flag=1,
                source_type='quote_sheet',
                source_code=item['source_code'],
                source_value=item['source_value'],
                remark='Excel导入自动生成',
                created_by=current_user_id,
            )
            await PartNcRequirementDao.add_dao(db, requirement)

    @classmethod
    async def _resolve_quote_sheet_target_operation_id(cls, db: AsyncSession, process_id: int | None) -> int | None:
        if process_id is None:
            return None
        process_operations = await ProcessDao.get_process_operations(db, int(process_id))
        for item in process_operations:
            if item.operation_id is None:
                continue
            if int(item.requires_program_sheet or 0) != 1:
                continue
            if (item.program_sheet_type or '') != 'nc_program':
                continue
            if (item.program_check_mode or 'by_requirement') != 'by_requirement':
                continue
            return int(item.operation_id)
        return None

    @classmethod
    def _extract_quote_sheet_nc_requirements(cls, row_dict: dict[str, Any]) -> list[dict[str, str]]:
        requirements: list[dict[str, str]] = []
        for config in cls.QUOTE_SHEET_NC_FIELD_MAPPING.values():
            source_code = config['field']
            raw_value = row_dict.get(source_code)
            parsed_value = cls._parse_decimal(raw_value)
            if parsed_value is None or parsed_value <= 0:
                continue
            requirements.append(
                {
                    'requirement_code': config['requirement_code'],
                    'source_code': source_code,
                    'source_value': format(parsed_value.normalize(), 'f'),
                }
            )
        return requirements

    @classmethod
    async def sync_relation_fields(cls, db: AsyncSession, part: PartModel) -> None:
        if part.mold_id is None:
            part.mold_no = None
            return

        mold = await MoldDao.get_mold_by_id(db, part.mold_id)
        if not mold:
            raise ServiceException('关联模具不存在')

        part.mold_no = mold.mold_no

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
