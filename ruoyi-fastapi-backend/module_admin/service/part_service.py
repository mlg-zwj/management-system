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
    Part management service.
    """

    AUTO_PROCESS_PREFIX = 'IMP-'
    AUTO_PROCESS_NAME_PREFIX = '报价导入工艺'
    DECIMAL_2 = Decimal('0.01')
    DECIMAL_4 = Decimal('0.0001')

    # 工艺时间2.xls uses the following conversion baselines.
    HOUR_RATE_CONFIG = {
        'slow_wire': Decimal('80'),
        'mid_wire': Decimal('40'),
        'fast_wire': Decimal('20'),
        'grinding': Decimal('60'),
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
    async def get_part_detail_services(cls, db: AsyncSession, part_id: int) -> Part | None:
        return await PartDao.get_part_by_id(db, part_id)

    @classmethod
    async def import_part_excel_services(
        cls,
        db: AsyncSession,
        file,
        mold_id: int,
        current_user_id: int,
    ) -> dict:
        mold = await MoldDao.get_mold_by_id(db, mold_id)
        if not mold:
            raise ServiceException('模具不存在')

        contents = await file.read()
        await file.close()
        dataframe = pd.read_excel(io.BytesIO(contents), header=None, dtype=object)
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

            if exists_part and exists_part.mold_id not in (None, mold_id):
                raise ServiceException(
                    f'零件编号[{part_no}]已归属于模具[{exists_part.mold_no or exists_part.mold_id}]，不能导入到当前模具'
                )

            quote_hours = cls._calculate_quote_operation_hours(row_dict)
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
        if part.mold_id is None:
            part.mold_no = None
            return

        mold = await MoldDao.get_mold_by_id(db, part.mold_id)
        if not mold:
            raise ServiceException('模具不存在')

        part.mold_no = mold.mold_no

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

        operations = await cls._build_quote_process_operations(db, process_id, quote_hours)
        await ProcessDao.update_process_operations_dao(db, process_id, operations)
        return str(process_id), process_name

    @classmethod
    async def _build_quote_process_operations(
        cls, db: AsyncSession, process_id: int, quote_hours: dict
    ) -> list[ProcessOperationModel]:
        line_cut_operation = await OperationDao.get_operation_by_name(db, '线切割')
        grinding_operation = await OperationDao.get_operation_by_name(db, '磨削')

        if not line_cut_operation:
            raise ServiceException('未找到工序[线切割]，请先维护基础工序数据')
        if not grinding_operation:
            raise ServiceException('未找到工序[磨削]，请先维护基础工序数据')

        operations: list[ProcessOperationModel] = []
        sequence = 1

        if quote_hours['line_cut_hours'] > 0:
            operations.append(
                ProcessOperationModel(
                    processId=process_id,
                    operationId=int(line_cut_operation.id),
                    sequence=sequence,
                    hours=cls._quantize(quote_hours['line_cut_hours'], cls.DECIMAL_2),
                    description='报价单导入自动换算：慢丝/中丝/快丝汇总',
                )
            )
            sequence += 1

        if quote_hours['grinding_hours'] > 0:
            operations.append(
                ProcessOperationModel(
                    processId=process_id,
                    operationId=int(grinding_operation.id),
                    sequence=sequence,
                    hours=cls._quantize(quote_hours['grinding_hours'], cls.DECIMAL_2),
                    description='报价单导入自动换算：大磨床工时',
                )
            )

        if not operations:
            raise ServiceException('未能从报价单识别到可写入的工序工时')

        return operations

    @classmethod
    def _calculate_quote_operation_hours(cls, row_dict: dict) -> dict:
        slow_wire_fee = cls._parse_decimal(row_dict.get('slow_wire_fee')) or Decimal('0')
        mid_wire_fee = cls._parse_decimal(row_dict.get('mid_wire_fee')) or Decimal('0')
        fast_wire_fee = cls._parse_decimal(row_dict.get('fast_wire_fee')) or Decimal('0')
        grinding_fee = cls._parse_decimal(row_dict.get('grinding_fee')) or Decimal('0')
        process_fee_total = cls._parse_decimal(row_dict.get('process_fee_total')) or Decimal('0')

        slow_wire_hours = cls._divide_decimal(slow_wire_fee, cls.HOUR_RATE_CONFIG['slow_wire'])
        mid_wire_hours = cls._divide_decimal(mid_wire_fee, cls.HOUR_RATE_CONFIG['mid_wire'])
        fast_wire_hours = cls._divide_decimal(fast_wire_fee, cls.HOUR_RATE_CONFIG['fast_wire'])
        grinding_hours = cls._divide_decimal(grinding_fee, cls.HOUR_RATE_CONFIG['grinding'])
        line_cut_hours = slow_wire_hours + mid_wire_hours + fast_wire_hours
        total_hours = line_cut_hours + grinding_hours

        return {
            'source_process_code': cls._clean(row_dict.get('source_process_code')),
            'process_fee_total': process_fee_total,
            'slow_wire_fee': slow_wire_fee,
            'mid_wire_fee': mid_wire_fee,
            'fast_wire_fee': fast_wire_fee,
            'grinding_fee': grinding_fee,
            'slow_wire_hours': cls._quantize(slow_wire_hours, cls.DECIMAL_4),
            'mid_wire_hours': cls._quantize(mid_wire_hours, cls.DECIMAL_4),
            'fast_wire_hours': cls._quantize(fast_wire_hours, cls.DECIMAL_4),
            'grinding_hours': cls._quantize(grinding_hours, cls.DECIMAL_4),
            'line_cut_hours': cls._quantize(line_cut_hours, cls.DECIMAL_4),
            'total_hours': cls._quantize(total_hours, cls.DECIMAL_4),
        }

    @classmethod
    def _build_import_process_no(cls, part_no: str) -> str:
        return f'{cls.AUTO_PROCESS_PREFIX}{part_no}'[:50]

    @classmethod
    def _build_import_process_name(cls, part_name: str, source_process_code: str | None) -> str:
        suffix = f'-{source_process_code}' if source_process_code else ''
        return f'{cls.AUTO_PROCESS_NAME_PREFIX}-{part_name}{suffix}'[:200]

    @classmethod
    def _build_import_process_description(cls, part_no: str, quote_hours: dict) -> str:
        details = [
            f'part={part_no}',
            f'route={quote_hours["source_process_code"] or "-"}',
            f'slow={quote_hours["slow_wire_fee"]}/{cls.HOUR_RATE_CONFIG["slow_wire"]}={quote_hours["slow_wire_hours"]}h',
            f'mid={quote_hours["mid_wire_fee"]}/{cls.HOUR_RATE_CONFIG["mid_wire"]}={quote_hours["mid_wire_hours"]}h',
            f'fast={quote_hours["fast_wire_fee"]}/{cls.HOUR_RATE_CONFIG["fast_wire"]}={quote_hours["fast_wire_hours"]}h',
            f'grinding={quote_hours["grinding_fee"]}/{cls.HOUR_RATE_CONFIG["grinding"]}={quote_hours["grinding_hours"]}h',
            f'total={quote_hours["total_hours"]}h',
        ]
        return ' | '.join(details)

    @staticmethod
    def _find_import_header_row(dataframe: pd.DataFrame) -> int | None:
        for index in range(min(len(dataframe.index), 10)):
            row_values = {PartService._clean(value) for value in dataframe.iloc[index].tolist()}
            if {'零件名称', '编号', '材质'}.issubset(row_values):
                return index
        return None

    @staticmethod
    def _import_header_mapping() -> dict[str, str]:
        return {
            '零件名称': 'part_name',
            '编号': 'part_no',
            '材质': 'material',
            '长/mm': 'length',
            '宽/mm': 'width',
            '厚/mm': 'height',
            '数量': 'quantity',
            '重量/kg': 'weight',
            '工艺': 'source_process_code',
            '慢丝（元）': 'slow_wire_fee',
            '慢丝(元)': 'slow_wire_fee',
            '中丝（元）': 'mid_wire_fee',
            '中丝(元)': 'mid_wire_fee',
            '快丝（元）': 'fast_wire_fee',
            '快丝(元)': 'fast_wire_fee',
            '大磨床（元）': 'grinding_fee',
            '大磨床(元)': 'grinding_fee',
            '大水磨（元）': 'grinding_fee',
            '大水磨(元)': 'grinding_fee',
            '加工费合计（元）': 'process_fee_total',
            '加工费合计(元)': 'process_fee_total',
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
        try:
            return Decimal(str(value)).quantize(cls.DECIMAL_2, rounding=ROUND_HALF_UP)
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
    def _divide_decimal(cls, value: Decimal, divisor: Decimal) -> Decimal:
        if value <= 0 or divisor <= 0:
            return Decimal('0')
        return (value / divisor).quantize(cls.DECIMAL_4, rounding=ROUND_HALF_UP)

    @staticmethod
    def _quantize(value: Decimal, pattern: Decimal) -> Decimal:
        return value.quantize(pattern, rounding=ROUND_HALF_UP)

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
