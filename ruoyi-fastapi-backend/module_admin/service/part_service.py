import io
from decimal import Decimal, InvalidOperation

import pandas as pd
from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from exceptions.exception import ServiceException
from module_admin.dao.mold_dao import MoldDao
from module_admin.dao.part_dao import PartDao
from module_admin.entity.do.part_do import Part
from module_admin.entity.vo.part_vo import DeletePartModel, PartModel, PartPageQueryModel


class PartService:
    """
    零件管理模块服务层
    """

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
        dataframe = pd.read_excel(io.BytesIO(contents), header=None, dtype=object)
        dataframe = dataframe.where(pd.notnull(dataframe), None)
        if dataframe.empty:
            return {'totalCount': 0, 'createCount': 0, 'updateCount': 0}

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

            if not part_no:
                raise ServiceException(f'第 {excel_index + 1} 行缺少编号')
            if not part_name:
                raise ServiceException(f'第 {excel_index + 1} 行缺少零件名称')

            dimension = cls._build_dimension(length, width, height)
            exists_part = await PartDao.get_part_by_part_no(db, part_no)

            if exists_part and exists_part.mold_id not in (None, mold_id):
                raise ServiceException(
                    f'零件编号[{part_no}]已绑定其他模具[{exists_part.mold_no or exists_part.mold_id}]，请先确认数据后再导入'
                )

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
        }

    @staticmethod
    def _clean(value) -> str | None:
        if value is None:
            return None
        text = str(value).strip()
        return text or None

    @staticmethod
    def _parse_decimal(value) -> Decimal | None:
        if value in (None, ''):
            return None
        try:
            return Decimal(str(value)).quantize(Decimal('0.01'))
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
