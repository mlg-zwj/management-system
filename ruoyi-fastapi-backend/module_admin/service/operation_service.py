import io
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

import pandas as pd
from fastapi import UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from exceptions.exception import ServiceException
from module_admin.dao.operation_dao import OperationDao
from module_admin.entity.do.operation_do import Operation
from module_admin.entity.vo.operation_vo import DeleteOperationModel, OperationModel, OperationPageQueryModel

class OperationService:
    """
    工序管理模块服务层
    """

    DECIMAL_2 = Decimal('0.01')
    IMPORT_OPERATION_SPECS = (
        {
            'canonical_name': '慢丝',
            'default_no': 'AUTO-OP-SLOW-WIRE',
            'aliases': ('慢丝', '慢走丝', '慢丝线切割'),
        },
        {
            'canonical_name': '中丝',
            'default_no': 'AUTO-OP-MID-WIRE',
            'aliases': ('中丝', '中走丝', '中丝线切割'),
        },
        {
            'canonical_name': '快丝',
            'default_no': 'AUTO-OP-FAST-WIRE',
            'aliases': ('快丝', '快走丝', '快丝线切割'),
        },
        {
            'canonical_name': '大磨床',
            'default_no': 'AUTO-OP-GRINDING',
            'aliases': ('大磨床', '大水磨', '磨床', '磨削'),
        },
    )
    NAME_HEADER_ALIASES = ('工序名称', '工序', '名称', '项目', '加工项目', '工艺项目')
    PRICE_HEADER_ALIASES = ('价格/h', '价格/小时', '单价/h', '单价/小时', '元/h', '元/小时', '价格', '单价')
    NO_HEADER_ALIASES = ('工序编号', '编号', '代码', '工序代码')

    @staticmethod
    async def get_operation_import_template_services() -> bytes:
        """
        获取工序价格基准导入模板
        """
        sample_rows = [
            {'工序编号': 'AUTO-OP-SLOW-WIRE', '工序名称': '慢丝', '价格/h': 80},
            {'工序编号': 'AUTO-OP-MID-WIRE', '工序名称': '中丝', '价格/h': 40},
            {'工序编号': 'AUTO-OP-FAST-WIRE', '工序名称': '快丝', '价格/h': 20},
            {'工序编号': 'AUTO-OP-GRINDING', '工序名称': '大磨床', '价格/h': 60},
        ]
        dataframe = pd.DataFrame(sample_rows, columns=['工序编号', '工序名称', '价格/h'])
        output = io.BytesIO()
        dataframe.to_excel(output, index=False, engine='openpyxl')
        return output.getvalue()

    @classmethod
    async def get_operation_list_services(
        cls, db: AsyncSession, query_object: OperationPageQueryModel, is_page: bool = False
    ) -> PageModel | list[OperationModel]:
        """
        获取工序列表信息
        """
        operation_list_result = await OperationDao.get_operation_list(db, query_object, is_page)
        return operation_list_result

    @classmethod
    async def add_operation_services(cls, db: AsyncSession, operation: OperationModel) -> None:
        """
        新增工序信息
        """
        await OperationDao.add_operation_dao(db, operation)
        await db.commit()

    @classmethod
    async def edit_operation_services(cls, db: AsyncSession, operation: OperationModel) -> None:
        """
        编辑工序信息
        """
        operation_dict = operation.model_dump(exclude_unset=True, exclude={'created_at', 'updated_at'})
        await OperationDao.edit_operation_dao(db, operation_dict)
        await db.commit()

    @classmethod
    async def delete_operation_services(cls, db: AsyncSession, delete_operation: DeleteOperationModel) -> None:
        """
        删除工序信息
        """
        operation_id_list = delete_operation.ids.split(',') if delete_operation.ids else []
        if operation_id_list:
            await OperationDao.delete_operation_dao(db, [int(operation_id) for operation_id in operation_id_list])
            await db.commit()

    @classmethod
    async def get_operation_detail_services(cls, db: AsyncSession, operation_id: int) -> Operation | None:
        """
        获取工序详细信息
        """
        operation = await OperationDao.get_operation_by_id(db, operation_id)
        return operation

    @classmethod
    async def import_operation_excel_services(
        cls,
        db: AsyncSession,
        file: UploadFile,
    ) -> dict:
        contents = await file.read()
        await file.close()
        workbook = cls._read_excel_workbook(io.BytesIO(contents), file.filename, header=None, dtype=object)
        records: list[dict] = []
        for dataframe in workbook.values():
            dataframe = dataframe.where(pd.notnull(dataframe), None)
            if dataframe.empty:
                continue
            records.extend(cls._extract_import_records(dataframe))

        if not records:
            raise ServiceException('未识别到工序价格/小时数据，请确认 Excel 中包含“工序名称、价格/h”或核价基准表')

        merged_records = cls._merge_import_records(records)
        create_count = 0
        update_count = 0

        for record in merged_records:
            exists_operation = await cls._find_existing_operation_for_import(db, record['operation_name'])
            if exists_operation:
                await OperationDao.edit_operation_dao(
                    db,
                    {
                        'id': exists_operation.id,
                        'price_per_hour': record['price_per_hour'],
                    },
                )
                update_count += 1
                continue

            await OperationDao.add_operation_dao(
                db,
                OperationModel(
                    operationNo=record['operation_no'],
                    operationName=record['operation_name'],
                    pricePerHour=record['price_per_hour'],
                ),
            )
            create_count += 1

        await db.commit()
        return {
            'totalCount': len(merged_records),
            'createCount': create_count,
            'updateCount': update_count,
        }

    @classmethod
    async def _find_existing_operation_for_import(cls, db: AsyncSession, operation_name: str) -> Operation | None:
        aliases = cls._collect_operation_aliases(operation_name)
        for alias in aliases:
            operation = await OperationDao.get_operation_by_name(db, alias)
            if operation:
                return operation
        return None

    @classmethod
    def _extract_import_records(cls, dataframe: pd.DataFrame) -> list[dict]:
        header_row_index = cls._find_import_header_row(dataframe)
        if header_row_index is not None:
            records = cls._extract_structured_records(dataframe, header_row_index)
            if records:
                return records
        return cls._extract_alias_records(dataframe)

    @classmethod
    def _extract_structured_records(cls, dataframe: pd.DataFrame, header_row_index: int) -> list[dict]:
        header_row = [cls._clean(cell) for cell in dataframe.iloc[header_row_index].tolist()]
        detail_df = dataframe.iloc[header_row_index + 1 :].copy()
        detail_df.columns = header_row
        detail_df.rename(columns=cls._import_header_mapping(), inplace=True)
        detail_df = detail_df.where(pd.notnull(detail_df), None)

        records: list[dict] = []
        for _, row in detail_df.iterrows():
            row_dict = row.to_dict()
            raw_name = cls._clean(row_dict.get('operation_name'))
            operation_name = cls._normalize_operation_name(raw_name) or raw_name
            price_per_hour = cls._parse_decimal(row_dict.get('price_per_hour'))
            if not operation_name or price_per_hour is None or price_per_hour <= 0:
                continue
            operation_no = cls._clean(row_dict.get('operation_no')) or cls._default_operation_no(operation_name)
            records.append(
                {
                    'operation_name': operation_name,
                    'operation_no': operation_no,
                    'price_per_hour': cls._normalize_import_price(operation_name, cls._quantize(price_per_hour)),
                }
            )
        return records

    @classmethod
    def _extract_alias_records(cls, dataframe: pd.DataFrame) -> list[dict]:
        records: list[dict] = []
        for _, row in dataframe.iterrows():
            values = row.tolist()
            text_values = [cls._clean(value) for value in values]
            matched_name = None
            matched_index = -1
            for index, text in enumerate(text_values):
                normalized_name = cls._normalize_operation_name(text)
                if normalized_name:
                    matched_name = normalized_name
                    matched_index = index
                    break
            if not matched_name:
                continue
            price_per_hour = cls._extract_price_from_row(values, matched_index)
            if price_per_hour is None or price_per_hour <= 0:
                continue
            records.append(
                {
                    'operation_name': matched_name,
                    'operation_no': cls._default_operation_no(matched_name),
                    'price_per_hour': cls._normalize_import_price(matched_name, cls._quantize(price_per_hour)),
                }
            )
        return records

    @classmethod
    def _find_import_header_row(cls, dataframe: pd.DataFrame) -> int | None:
        for index in range(min(len(dataframe.index), 20)):
            row_values = [cls._clean(value) for value in dataframe.iloc[index].tolist()]
            if cls._row_contains_alias(row_values, cls.NAME_HEADER_ALIASES) and cls._row_contains_alias(
                row_values, cls.PRICE_HEADER_ALIASES
            ):
                return index
        return None

    @classmethod
    def _import_header_mapping(cls) -> dict[str, str]:
        mapping: dict[str, str] = {}
        for alias in cls.NAME_HEADER_ALIASES:
            mapping[alias] = 'operation_name'
        for alias in cls.PRICE_HEADER_ALIASES:
            mapping[alias] = 'price_per_hour'
        for alias in cls.NO_HEADER_ALIASES:
            mapping[alias] = 'operation_no'
        return mapping

    @classmethod
    def _row_contains_alias(cls, values: list[str | None], aliases: tuple[str, ...]) -> bool:
        for value in values:
            normalized = cls._normalize_text(value)
            if not normalized:
                continue
            for alias in aliases:
                if cls._normalize_text(alias) in normalized:
                    return True
        return False

    @classmethod
    def _normalize_operation_name(cls, value) -> str | None:
        normalized_text = cls._normalize_text(value)
        if not normalized_text:
            return None
        for spec in cls.IMPORT_OPERATION_SPECS:
            for alias in spec['aliases']:
                if cls._normalize_text(alias) in normalized_text:
                    return spec['canonical_name']
        return None

    @classmethod
    def _default_operation_no(cls, operation_name: str) -> str:
        aliases = cls._collect_operation_aliases(operation_name)
        for spec in cls.IMPORT_OPERATION_SPECS:
            if spec['canonical_name'] in aliases:
                return spec['default_no']
        compact_name = cls._normalize_text(operation_name).upper()[:24]
        return f'AUTO-OP-{compact_name}'[:50]

    @classmethod
    def _collect_operation_aliases(cls, operation_name: str) -> list[str]:
        aliases = [operation_name]
        for spec in cls.IMPORT_OPERATION_SPECS:
            if operation_name == spec['canonical_name'] or operation_name in spec['aliases']:
                aliases.extend(spec['aliases'])
                aliases.append(spec['canonical_name'])
                break
        return list(dict.fromkeys(filter(None, aliases)))

    @classmethod
    def _extract_price_from_row(cls, values: list, matched_index: int) -> Decimal | None:
        for value in values[matched_index + 1 :]:
            amount = cls._parse_decimal(value)
            if amount is not None and amount > 0:
                return amount
        numeric_candidates = [cls._parse_decimal(value) for value in values]
        numeric_candidates = [item for item in numeric_candidates if item is not None and item > 0]
        if not numeric_candidates:
            return None
        return numeric_candidates[-1]

    @classmethod
    def _merge_import_records(cls, records: list[dict]) -> list[dict]:
        merged: dict[str, dict] = {}
        for record in records:
            merged[record['operation_name']] = record
        return list(merged.values())

    @classmethod
    def _normalize_import_price(cls, operation_name: str, price_per_hour: Decimal) -> Decimal:
        if operation_name == '大磨床':
            return cls._quantize(Decimal('60'))
        return price_per_hour

    @staticmethod
    def _clean(value) -> str | None:
        if value is None:
            return None
        text = str(value).strip()
        if not text or text.lower() == 'nan':
            return None
        return text

    @classmethod
    def _normalize_text(cls, value) -> str:
        text = cls._clean(value) or ''
        return (
            text.replace('（', '(')
            .replace('）', ')')
            .replace('／', '/')
            .replace(' ', '')
            .replace('\n', '')
            .lower()
        )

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

    @classmethod
    def _quantize(cls, value: Decimal) -> Decimal:
        return value.quantize(cls.DECIMAL_2, rounding=ROUND_HALF_UP)

    @classmethod
    def _read_excel_workbook(cls, file_obj, filename: str | None, **kwargs):
        suffix = (filename or '').lower()
        try:
            if suffix.endswith('.xlsx'):
                return pd.read_excel(file_obj, sheet_name=None, engine='openpyxl', **kwargs)
            if suffix.endswith('.xls'):
                return pd.read_excel(file_obj, sheet_name=None, engine='xlrd', **kwargs)
            return pd.read_excel(file_obj, sheet_name=None, **kwargs)
        except ImportError as exc:
            if suffix.endswith('.xls'):
                raise ServiceException('当前导入的是 .xls 文件，服务端需要安装 xlrd>=2.0.1；也可以先另存为 .xlsx 后再导入') from exc
            raise
