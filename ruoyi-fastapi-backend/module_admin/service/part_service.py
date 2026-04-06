import io
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

import pandas as pd
from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from exceptions.exception import ServiceException
from module_admin.dao.mold_dao import MoldDao
from module_admin.dao.operation_dao import OperationDao
from module_admin.dao.part_dao import PartDao
from module_admin.dao.process_dao import ProcessDao
from module_admin.entity.do.part_do import Part
from module_admin.entity.vo.part_vo import DeletePartModel, PartModel, PartPageQueryModel
from module_admin.entity.vo.process_operation_vo import ProcessOperationModel
from module_admin.entity.vo.process_vo import ProcessModel


class PartService:
    """
    零件管理模块服务层
    """

    AUTO_PROCESS_PREFIX = 'IMP-'
    DECIMAL_2 = Decimal('0.01')
    DECIMAL_4 = Decimal('0.0001')
    QUOTE_OPERATION_SPECS = (
        {
            'field': 'slow_wire_fee',
            'canonical_name': '慢丝',
            'aliases': ('慢丝', '慢走丝', '慢丝线切割'),
            'column_aliases': ('慢丝（元）', '慢丝(元)'),
            'description': '报价单导入自动换算：慢丝金额 ÷ 工序价格/小时',
        },
        {
            'field': 'mid_wire_fee',
            'canonical_name': '中丝',
            'aliases': ('中丝', '中走丝', '中丝线切割'),
            'column_aliases': ('中丝（元）', '中丝(元)'),
            'description': '报价单导入自动换算：中丝金额 ÷ 工序价格/小时',
        },
        {
            'field': 'fast_wire_fee',
            'canonical_name': '快丝',
            'aliases': ('快丝', '快走丝', '快丝线切割'),
            'column_aliases': ('快丝（元）', '快丝(元)'),
            'description': '报价单导入自动换算：快丝金额 ÷ 工序价格/小时',
        },
        {
            'field': 'grinding_fee',
            'canonical_name': '大磨床',
            'aliases': ('大磨床', '大水磨', '磨床', '磨削'),
            'column_aliases': ('大磨床（元）', '大磨床(元)', '大水磨（元）', '大水磨(元)'),
            'description': '报价单导入自动换算：磨床金额 ÷ 工序价格/小时',
        },
    )

    @classmethod
    async def get_part_list_services(
        cls, db: AsyncSession, query_object: PartPageQueryModel, is_page: bool = False
    ) -> PageModel | list[PartModel]:
        """
        获取零件列表信息
        """
        return await PartDao.get_part_list(db, query_object, is_page)

    @classmethod
    async def add_part_services(cls, db: AsyncSession, part: PartModel) -> None:
        """
        新增零件信息
        """
        await cls.sync_relation_fields(db, part)
        await PartDao.add_part_dao(db, part)
        await db.commit()

    @classmethod
    async def edit_part_services(cls, db: AsyncSession, part: PartModel) -> None:
        """
        编辑零件信息
        """
        await cls.sync_relation_fields(db, part)
        part_dict = part.model_dump(exclude_unset=True, exclude={'created_at', 'updated_at'})
        await PartDao.edit_part_dao(db, part_dict)
        await db.commit()

    @classmethod
    async def delete_part_services(cls, db: AsyncSession, delete_part: DeletePartModel) -> None:
        """
        删除零件信息
        """
        part_id_list = delete_part.ids.split(',') if delete_part.ids else []
        if part_id_list:
            await PartDao.delete_part_dao(db, [int(part_id) for part_id in part_id_list])
            await db.commit()

    @classmethod
    async def get_part_detail_services(cls, db: AsyncSession, part_id: int) -> Part | None:
        """
        获取零件详细信息
        """
        return await PartDao.get_part_by_id(db, part_id)

    @classmethod
    async def import_part_excel_services(
        cls,
        db: AsyncSession,
        file,
        mold_id: int,
        current_user_id: int,
    ) -> dict:
        """
        导入零件Excel
        """
        mold = await MoldDao.get_mold_by_id(db, mold_id)
        if not mold:
            raise ServiceException('关联模具不存在')

        contents = await file.read()
        await file.close()
        dataframe = cls._read_excel_dataframe(io.BytesIO(contents), file.filename, header=None, dtype=object)
        dataframe = dataframe.where(pd.notnull(dataframe), None)
        if dataframe.empty:
            return {'totalCount': 0, 'createCount': 0, 'updateCount': 0, 'processSyncCount': 0}

        header_row_index = cls._find_import_header_row(dataframe)
        if header_row_index is None:
            raise ServiceException('未识别到报价单表头，请确认文件包含“零件名称、编号、材质、长/mm、宽/mm、厚/mm、数量、重量/kg”等列')

        header_row = [cls._clean(cell) for cell in dataframe.iloc[header_row_index].tolist()]
        detail_df = dataframe.iloc[header_row_index + 1 :].copy()
        detail_df.columns = header_row
        detail_df.rename(columns=cls._import_header_mapping(), inplace=True)
        detail_df = detail_df.where(pd.notnull(detail_df), None)
        detail_df = detail_df[detail_df['part_no'].map(cls._clean).notna()] if 'part_no' in detail_df.columns else detail_df.iloc[0:0]
        if detail_df.empty:
            return {'totalCount': 0, 'createCount': 0, 'updateCount': 0, 'processSyncCount': 0}

        operation_rate_map = await cls._load_quote_operation_rate_map(db)
        create_count = 0
        update_count = 0
        process_sync_count = 0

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

            if not part_no:
                raise ServiceException(f'第 {excel_index + 1} 行缺少编号')
            if not part_name:
                raise ServiceException(f'第 {excel_index + 1} 行缺少零件名称')

            dimension = cls._build_dimension(length, width, height)
            exists_part = await PartDao.get_part_by_part_no(db, part_no)
            if not exists_part:
                exists_part = await PartDao.get_part_by_part_no_any(db, part_no)

            if exists_part and int(getattr(exists_part, 'is_deleted', 0) or 0) == 0 and exists_part.mold_id not in (None, mold_id):
                raise ServiceException(
                    f'零件编号[{part_no}]已绑定其他模具[{exists_part.mold_no or exists_part.mold_id}]，请先确认数据后再导入'
                )

            quote_hours = cls._calculate_quote_operation_hours(row_dict, operation_rate_map)
            process_id: str | None = None
            process_name: str | None = None
            if quote_hours['total_hours'] > 0:
                if exists_part:
                    await cls._validate_existing_process_binding_for_import(db, exists_part, part_no)
                process_id, process_name = await cls._sync_quote_process(
                    db=db,
                    part_no=part_no,
                    part_name=part_name,
                    quote_hours=quote_hours,
                )
                if process_id:
                    process_sync_count += 1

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
                    'process_id': process_id if process_id is not None else exists_part.process_id,
                    'process_name': process_name if process_name is not None else exists_part.process_name,
                    'is_deleted': 0,
                    'status': 'pending' if restoring_deleted_part else (exists_part.status or 'pending'),
                    'updated_by': current_user_id,
                }
                await PartDao.edit_part_dao(db, payload)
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
                processId=process_id,
                processName=process_name,
                status='pending',
                createdBy=current_user_id,
            )
            part_model.created_at = None
            await cls.sync_relation_fields(db, part_model)
            await PartDao.add_part_dao(db, part_model)
            create_count += 1

        await db.commit()
        return {
            'totalCount': int(len(detail_df.index)),
            'createCount': create_count,
            'updateCount': update_count,
            'processSyncCount': process_sync_count,
        }

    @classmethod
    async def sync_relation_fields(cls, db: AsyncSession, part: PartModel) -> None:
        """
        根据关联模具同步冗余编号字段
        """
        if part.mold_id is None:
            part.mold_no = None
            return

        mold = await MoldDao.get_mold_by_id(db, part.mold_id)
        if not mold:
            raise ServiceException('关联模具不存在')

        part.mold_no = mold.mold_no

    @classmethod
    async def _load_quote_operation_rate_map(cls, db: AsyncSession) -> dict[str, dict]:
        operation_rate_map: dict[str, dict] = {}
        for spec in cls.QUOTE_OPERATION_SPECS:
            operation = await cls._find_operation_by_aliases(db, spec['aliases'])
            operation_rate_map[spec['field']] = {
                'spec': spec,
                'operation': operation,
                'price_per_hour': cls._resolve_operation_price_per_hour(operation, spec['canonical_name']),
            }
        return operation_rate_map

    @classmethod
    async def _find_operation_by_aliases(cls, db: AsyncSession, aliases: tuple[str, ...]):
        for alias in aliases:
            operation = await OperationDao.get_operation_by_name(db, alias)
            if operation:
                return operation
        return None

    @classmethod
    async def _validate_existing_process_binding_for_import(cls, db: AsyncSession, part: Part, part_no: str) -> None:
        if getattr(part, 'process_id', None) in (None, ''):
            return
        auto_process_no = cls._build_import_process_no(part_no)
        try:
            process_id = int(part.process_id)
        except (TypeError, ValueError):
            raise ServiceException(f'零件[{part.part_name or part_no}]已有异常工艺标识，无法自动回写报价导入工时')

        process = await ProcessDao.get_process_by_id(db, process_id)
        if not process:
            return
        if process.process_no == auto_process_no:
            return
        raise ServiceException(
            f'零件[{part.part_name or part_no}]已绑定工艺[{process.process_name}]，为避免覆盖人工工艺，暂不自动改写'
        )

    @classmethod
    async def _sync_quote_process(
        cls,
        db: AsyncSession,
        part_no: str,
        part_name: str,
        quote_hours: dict,
    ) -> tuple[str | None, str | None]:
        if quote_hours['total_hours'] <= 0:
            return None, None

        process_no = cls._build_import_process_no(part_no)
        process_name = cls._build_import_process_name(part_name, quote_hours['source_process_code'])
        process_description = cls._build_import_process_description(part_no, quote_hours)
        total_hours = cls._quantize(quote_hours['total_hours'], cls.DECIMAL_2)

        process = await ProcessDao.get_process_by_process_no(db, process_no)
        if process:
            await ProcessDao.edit_process_dao(
                db,
                {
                    'id': process.id,
                    'process_no': process_no,
                    'process_name': process_name,
                    'version': '报价导入',
                    'is_standard': 0,
                    'total_hours': total_hours,
                    'description': process_description,
                },
            )
            process_id = int(process.id)
        else:
            created_process = await ProcessDao.add_process_dao(
                db,
                ProcessModel(
                    processNo=process_no,
                    processName=process_name,
                    version='报价导入',
                    isStandard=0,
                    totalHours=total_hours,
                    description=process_description,
                ),
            )
            process_id = int(created_process.id)

        operations = cls._build_quote_process_operations(process_id, quote_hours)
        await ProcessDao.update_process_operations_dao(db, process_id, operations)
        return str(process_id), process_name

    @classmethod
    def _build_quote_process_operations(
        cls, process_id: int, quote_hours: dict
    ) -> list[ProcessOperationModel]:
        operations: list[ProcessOperationModel] = []
        sequence = 1

        for item in quote_hours['operation_items']:
            if item['hours'] <= 0:
                continue
            operation = item['operation']
            spec = item['spec']
            operations.append(
                ProcessOperationModel(
                    processId=process_id,
                    operationId=int(operation.id),
                    sequence=sequence,
                    hours=cls._quantize(item['hours'], cls.DECIMAL_2),
                    description=spec['description'],
                )
            )
            sequence += 1

        if not operations:
            raise ServiceException('未能从报价单识别到可写入的工序工时')

        return operations

    @classmethod
    def _calculate_quote_operation_hours(cls, row_dict: dict, operation_rate_map: dict[str, dict]) -> dict:
        operation_items: list[dict] = []
        total_hours = Decimal('0')
        process_fee_total = cls._parse_decimal(row_dict.get('process_fee_total')) or Decimal('0')

        for spec in cls.QUOTE_OPERATION_SPECS:
            fee = cls._parse_decimal(row_dict.get(spec['field'])) or Decimal('0')
            mapping = operation_rate_map.get(spec['field']) or {}
            operation = mapping.get('operation')
            price_per_hour = mapping.get('price_per_hour')

            if fee > 0:
                if not operation:
                    raise ServiceException(f'工序[{spec["canonical_name"]}]未维护，请先导入工序价格基准')
                if price_per_hour in (None, Decimal('0')):
                    raise ServiceException(f'工序[{operation.operation_name}]缺少价格/小时，无法换算报价单工时')
                hours = cls._divide_decimal(fee, price_per_hour)
                total_hours += hours
                operation_items.append(
                    {
                        'spec': spec,
                        'operation': operation,
                        'fee': fee,
                        'price_per_hour': price_per_hour,
                        'hours': cls._quantize(hours, cls.DECIMAL_4),
                    }
                )

        return {
            'source_process_code': cls._clean(row_dict.get('source_process_code')),
            'process_fee_total': process_fee_total,
            'operation_items': operation_items,
            'total_hours': cls._quantize(total_hours, cls.DECIMAL_4),
        }

    @classmethod
    def _build_import_process_no(cls, part_no: str) -> str:
        return f'{cls.AUTO_PROCESS_PREFIX}{part_no}'[:50]

    @classmethod
    def _build_import_process_name(cls, part_name: str, source_process_code: str | None) -> str:
        suffix = f'-{source_process_code}' if source_process_code else ''
        return f'{part_name}{suffix}'[:200]

    @classmethod
    def _build_import_process_description(cls, part_no: str, quote_hours: dict) -> str:
        detail_parts = [f'part={part_no}', f'route={quote_hours["source_process_code"] or "-"}']
        for item in quote_hours['operation_items']:
            operation_name = item['operation'].operation_name
            detail_parts.append(
                f'{operation_name}={item["fee"]}/{item["price_per_hour"]}={cls._quantize(item["hours"], cls.DECIMAL_4)}h'
            )
        detail_parts.append(f'total={quote_hours["total_hours"]}h')
        return ' | '.join(detail_parts)

    @staticmethod
    def _find_import_header_row(dataframe: pd.DataFrame) -> int | None:
        for index in range(min(len(dataframe.index), 10)):
            row_values = {PartService._clean(value) for value in dataframe.iloc[index].tolist()}
            if {'零件名称', '编号', '材质'}.issubset(row_values):
                return index
        return None

    @classmethod
    def _import_header_mapping(cls) -> dict[str, str]:
        mapping = {
            '零件名称': 'part_name',
            '编号': 'part_no',
            '材质': 'material',
            '长/mm': 'length',
            '宽/mm': 'width',
            '厚/mm': 'height',
            '数量': 'quantity',
            '重量/kg': 'weight',
            '工艺': 'source_process_code',
            '加工费合计（元）': 'process_fee_total',
            '加工费合计(元)': 'process_fee_total',
        }
        for spec in cls.QUOTE_OPERATION_SPECS:
            for alias in spec['column_aliases']:
                mapping[alias] = spec['field']
        return mapping

    @classmethod
    def _resolve_operation_price_per_hour(cls, operation, canonical_name: str) -> Decimal | None:
        if canonical_name == '大磨床':
            return Decimal('60')
        if not operation:
            return None
        return cls._parse_decimal(getattr(operation, 'price_per_hour', None))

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
    def _quantize(cls, value: Decimal, scale: Decimal) -> Decimal:
        return value.quantize(scale, rounding=ROUND_HALF_UP)

    @classmethod
    def _divide_decimal(cls, numerator: Decimal, denominator: Decimal) -> Decimal:
        if denominator in (None, Decimal('0')):
            raise ServiceException('工序价格/小时不能为 0')
        return numerator / denominator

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
                raise ServiceException('当前导入的是 .xls 文件，服务端需要安装 xlrd>=2.0.1；也可以先另存为 .xlsx 后再导入') from exc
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
