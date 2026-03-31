import json
import hashlib
from datetime import datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

import pandas as pd
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from exceptions.exception import ServiceException
from module_admin.entity.do.contract_do import Contract
from module_admin.entity.do.mold_do import Mold
from module_admin.entity.do.part_do import Part
from module_admin.entity.do.partner_do import Partner
from module_admin.entity.do.project_do import Project


class ContractExcelImportService:
    """
    合同Excel导入服务
    """

    @classmethod
    async def import_excel(
        cls,
        db: AsyncSession,
        excel_path: Path,
        current_user_id: int,
        current_user_name: str,
        attachment_resources: list[str] | None = None,
    ) -> dict[str, Any]:
        if not excel_path.exists():
            raise ServiceException(message='Excel文件不存在')

        workbook = pd.read_excel(excel_path, sheet_name=None, dtype=str)
        contract_df = cls._normalize_df(workbook.get('合同信息汇总'))
        payment_df = cls._normalize_df(workbook.get('付款计划'))
        mold_df = cls._normalize_df(workbook.get('模具明细'))

        if contract_df.empty:
            raise ServiceException(message='Excel中未找到合同信息汇总数据')

        contract_row = contract_df.iloc[0].to_dict()
        payment_rows = payment_df.to_dict(orient='records') if not payment_df.empty else []
        mold_rows = mold_df.to_dict(orient='records') if not mold_df.empty else []

        contract = await cls._upsert_contract(
            db,
            contract_row,
            payment_rows,
            current_user_id,
            current_user_name,
            attachment_resources=attachment_resources,
        )

        project_map: dict[str, Project] = {}
        if mold_rows:
            project_col = '项目编码' if '项目编码' in mold_df.columns else (mold_df.columns[2] if len(mold_df.columns) > 2 else None)
            if not project_col:
                raise ServiceException(message='模具明细缺少项目编码列')

            for project_no, group in mold_df.groupby(project_col, dropna=False, sort=False):
                project_no_text = cls._clean(project_no) or cls._clean(contract.contract_no)
                project = await cls._upsert_project(
                    db=db,
                    project_no=project_no_text,
                    contract=contract,
                    first_row=group.iloc[0].to_dict(),
                    current_user_id=current_user_id,
                )
                project_map[project_no_text] = project

        part_no_strategy = cls._get_part_no_strategy(mold_df) if not mold_df.empty else None

        mold_count = 0
        part_count = 0
        row_index = 0
        for row in mold_rows:
            row_index += 1
            project_no = cls._clean(row.get('项目编码')) or cls._clean(contract.contract_no)
            project = project_map.get(project_no)
            if not project:
                continue

            mold = await cls._upsert_mold(
                db=db,
                row=row,
                project=project,
                current_user_id=current_user_id,
            )
            mold_count += 1

            part = await cls._upsert_part(
                db=db,
                row=row,
                mold=mold,
                current_user_id=current_user_id,
                row_index=row_index,
                part_no_strategy=part_no_strategy,
            )
            if part:
                part_count += 1

        contract_no_value = cls._clean(contract.contract_no)
        await db.commit()
        return {
            'contractNo': contract_no_value,
            'projectCount': len(project_map),
            'moldCount': mold_count,
            'partCount': part_count,
        }

    @classmethod
    def _normalize_df(cls, df: pd.DataFrame | None) -> pd.DataFrame:
        if df is None:
            return pd.DataFrame()
        return df.fillna('')

    @classmethod
    def _clean(cls, value: Any) -> str:
        if value is None:
            return ''
        text = str(value).strip()
        return '' if text.lower() == 'nan' else text

    @classmethod
    def _parse_int(cls, value: Any) -> int | None:
        text = cls._clean(value)
        if not text:
            return None
        digits = ''.join(ch for ch in text if ch.isdigit())
        return int(digits) if digits else None

    @classmethod
    def _parse_decimal(cls, value: Any) -> Decimal | None:
        text = cls._clean(value)
        if not text:
            return None
        multiplier = Decimal('10000') if '万' in text else Decimal('1')
        normalized = ''.join(ch for ch in text if ch.isdigit() or ch == '.')
        if not normalized:
            return None
        try:
            return Decimal(normalized) * multiplier
        except InvalidOperation:
            return None

    @classmethod
    def _parse_date(cls, value: Any) -> datetime | None:
        text = cls._clean(value)
        if not text:
            return None
        parsed = pd.to_datetime(text, errors='coerce')
        if pd.isna(parsed):
            return None
        return parsed.to_pydatetime()

    @classmethod
    async def _lookup_supplier_id(cls, db: AsyncSession, supplier_name: str) -> int:
        if supplier_name:
            partner = (
                await db.execute(
                    select(Partner)
                    .where(Partner.partner_name == supplier_name, Partner.is_deleted == 0)
                    .order_by(Partner.id.desc())
                )
            ).scalars().first()
            if partner:
                return int(partner.id)
        return 0

    @classmethod
    def _map_business_type(cls, business_type: str) -> int:
        business_type = cls._clean(business_type)
        mapping = {
            '新模开发': 1,
            '备模制作': 1,
            '模具改模': 2,
            '设变': 2,
            '内部修改': 3,
        }
        return mapping.get(business_type, 1)

    @classmethod
    async def _upsert_contract(
        cls,
        db: AsyncSession,
        contract_row: dict[str, Any],
        payment_rows: list[dict[str, Any]],
        current_user_id: int,
        current_user_name: str,
        attachment_resources: list[str] | None = None,
    ) -> Contract:
        contract_no = cls._clean(contract_row.get('合同编号'))
        if not contract_no:
            raise ServiceException(message='合同编号不能为空')

        supplier_name = cls._clean(contract_row.get('乙方名称'))
        supplier_id = await cls._lookup_supplier_id(db, supplier_name)
        now = datetime.now()

        contract = (
            await db.execute(
                select(Contract).where(Contract.contract_no == contract_no).order_by(Contract.id.desc())
            )
        ).scalars().first()

        if not contract:
            contract = Contract(
                contract_no=contract_no,
                contract_type=cls._map_business_type(contract_row.get('业务类型')),
                supplier_id=supplier_id,
                supplier_name=supplier_name or '未匹配供应商',
                contract_name=contract_no,
                contract_amount=cls._parse_decimal(contract_row.get('合同总金额')),
                sign_date=cls._parse_date(contract_row.get('签约日期')) or now,
                status=1,
                created_by=current_user_id,
                created_by_name=current_user_name,
                created_at=now,
                file_url=cls._merge_attachment_resources(None, attachment_resources),
            )
            db.add(contract)
            await db.flush()
            return contract

        contract.contract_type = cls._map_business_type(contract_row.get('业务类型'))
        contract.supplier_id = supplier_id
        contract.supplier_name = supplier_name or contract.supplier_name
        contract.contract_name = contract_no
        contract.contract_amount = cls._parse_decimal(contract_row.get('合同总金额'))
        contract.sign_date = cls._parse_date(contract_row.get('签约日期')) or contract.sign_date
        contract.file_url = cls._merge_attachment_resources(contract.file_url, attachment_resources)
        contract.updated_at = now
        await db.flush()
        return contract

    @classmethod
    def _merge_attachment_resources(
        cls, existing_value: str | None, attachment_resources: list[str] | None
    ) -> str | None:
        merged: list[str] = []
        seen: set[str] = set()
        max_attachments = 10
        
        new_attachments = cls._split_attachment_resources(','.join(attachment_resources or []))
        
        for item in new_attachments:
            if item and item not in seen:
                seen.add(item)
                merged.append(item)
        
        existing_attachments = cls._split_attachment_resources(existing_value)
        for item in existing_attachments:
            if item and item not in seen:
                seen.add(item)
                merged.append(item)
        
        if len(merged) > max_attachments:
            merged = merged[:max_attachments]
        
        return ','.join(merged) if merged else None

    @classmethod
    def _split_attachment_resources(cls, value: Any) -> list[str]:
        if not value:
            return []
        return [item.strip() for item in str(value).split(',') if item and str(item).strip()]

    @classmethod
    async def _upsert_project(
        cls,
        db: AsyncSession,
        project_no: str,
        contract: Contract,
        first_row: dict[str, Any],
        current_user_id: int,
    ) -> Project:
        now = datetime.now()
        project = (
            await db.execute(
                select(Project).where(Project.project_no == project_no).order_by(Project.id.desc())
            )
        ).scalars().first()

        product_model = cls._clean(first_row.get('产品型号'))
        drawing_no = cls._clean(first_row.get('零件图号'))
        project_name = '-'.join([value for value in [product_model, drawing_no] if value]) or project_no

        remark_payload = {
            '产品型号': product_model,
            '零件图号': drawing_no,
            '合同编号': contract.contract_no,
        }

        business_type = cls._clean(first_row.get('业务类型'))

        if not project:
            project = Project(
                project_no=project_no,
                project_name=project_name,
                project_type=cls._map_business_type(business_type),
                contract_no=contract.contract_no,
                status=1,
                created_by=current_user_id,
                created_at=now,
                remark=json.dumps(remark_payload, ensure_ascii=False),
            )
            db.add(project)
            await db.flush()
            return project

        project.project_name = project_name
        project.project_type = cls._map_business_type(business_type)
        project.contract_no = contract.contract_no
        project.remark = json.dumps(remark_payload, ensure_ascii=False)
        project.updated_by = current_user_id
        project.updated_at = now
        await db.flush()
        return project

    @classmethod
    async def _upsert_mold(
        cls,
        db: AsyncSession,
        row: dict[str, Any],
        project: Project,
        current_user_id: int,
    ) -> Mold:
        mold_no = cls._clean(row.get('客户模具编号'))
        if not mold_no:
            raise ServiceException(message='模具明细中存在缺少客户模具编号的数据')

        now = datetime.now()
        mold = (
            await db.execute(
                select(Mold).where(Mold.mold_no == mold_no).order_by(Mold.id.desc())
            )
        ).scalars().first()

        description_payload = {
            '项目编码': cls._clean(row.get('项目编码')),
            '产品型号': cls._clean(row.get('产品型号')),
            '设备吨位': cls._clean(row.get('设备吨位')),
            '模具寿命': cls._clean(row.get('模具寿命')),
            '免费样件数量': cls._clean(row.get('免费样件数量')),
            '单价': cls._clean(row.get('单价')),
        }

        if not mold:
            mold = Mold(
                mold_no=mold_no,
                mold_name=cls._clean(row.get('零件名称')) or mold_no,
                project_id=project.id,
                project_no=project.project_no,
                cavity_num=cls._parse_int(row.get('型腔数')),
                material=cls._clean(row.get('模具材料')) or None,
                drawing_no=cls._clean(row.get('零件图号')) or None,
                created_by=current_user_id,
                created_at=now,
                description=json.dumps(description_payload, ensure_ascii=False),
            )
            db.add(mold)
            await db.flush()
            return mold

        mold.mold_name = cls._clean(row.get('零件名称')) or mold.mold_name
        mold.project_id = project.id
        mold.project_no = project.project_no
        mold.cavity_num = cls._parse_int(row.get('型腔数'))
        mold.material = cls._clean(row.get('模具材料')) or mold.material
        mold.drawing_no = cls._clean(row.get('零件图号')) or mold.drawing_no
        mold.description = json.dumps(description_payload, ensure_ascii=False)
        mold.is_deleted = 0
        mold.updated_by = current_user_id
        mold.updated_at = now
        await db.flush()
        return mold

    @classmethod
    def _get_part_no_strategy(cls, mold_df: pd.DataFrame) -> str:
        candidate_columns = ['客户模具编号', '物料号', '零件图号']
        for column in candidate_columns:
            if column not in mold_df.columns:
                continue
            values = mold_df[column].map(cls._clean)
            values = values[values != '']
            if not values.empty and values.nunique() == len(values):
                return column
        for column in candidate_columns:
            if column in mold_df.columns:
                return column
        return '客户模具编号'

    @classmethod
    def _normalize_part_no(cls, value: str) -> str:
        text = cls._clean(value)
        if not text:
            return ''
        if len(text) <= 50:
            return text
        digest = hashlib.md5(text.encode('utf-8')).hexdigest()[:8]
        return f'{text[:41]}-{digest}'

    @classmethod
    def _build_part_no(
        cls,
        row: dict[str, Any],
        mold: Mold,
        row_index: int,
        part_no_strategy: str | None,
    ) -> str:
        candidate_columns: list[str] = []
        if part_no_strategy:
            candidate_columns.append(part_no_strategy)
        candidate_columns.extend(['客户模具编号', '物料号', '零件图号'])

        seen_columns: set[str] = set()
        for column in candidate_columns:
            if column in seen_columns:
                continue
            seen_columns.add(column)
            value = cls._clean(row.get(column))
            if value:
                return cls._normalize_part_no(value)

        fallback_seed = cls._clean(row.get('零件名称')) or str(row_index)
        mold_no = cls._clean(getattr(mold, 'mold_no', None)) or 'part'
        return cls._normalize_part_no(f'{mold_no}-{fallback_seed}-{row_index}')

    @classmethod
    async def _find_existing_part_for_mold(
        cls,
        db: AsyncSession,
        row: dict[str, Any],
        mold: Mold,
    ) -> Part | None:
        drawing_no = cls._clean(row.get('零件图号'))
        if drawing_no:
            part = (
                await db.execute(
                    select(Part)
                    .where(Part.mold_id == mold.id, Part.drawing_no == drawing_no, Part.is_deleted == 0)
                    .order_by(Part.id.desc())
                )
            ).scalars().first()
            if part:
                return part

        part_name = cls._clean(row.get('零件名称'))
        if part_name:
            part = (
                await db.execute(
                    select(Part)
                    .where(Part.mold_id == mold.id, Part.part_name == part_name, Part.is_deleted == 0)
                    .order_by(Part.id.desc())
                )
            ).scalars().first()
            if part:
                return part

        mold_parts = (
            await db.execute(
                select(Part).where(Part.mold_id == mold.id, Part.is_deleted == 0).order_by(Part.id.desc())
            )
        ).scalars().all()
        if len(mold_parts) == 1:
            return mold_parts[0]
        return None

    @classmethod
    async def _upsert_part(
        cls,
        db: AsyncSession,
        row: dict[str, Any],
        mold: Mold,
        current_user_id: int,
        row_index: int,
        part_no_strategy: str | None = None,
    ) -> Part | None:
        part_no = cls._build_part_no(
            row=row,
            mold=mold,
            row_index=row_index,
            part_no_strategy=part_no_strategy,
        )
        now = datetime.now()

        part = (
            await db.execute(select(Part).where(Part.part_no == part_no).order_by(Part.id.desc()))
        ).scalars().first()
        if not part:
            part = await cls._find_existing_part_for_mold(db=db, row=row, mold=mold)

        if part:
            part.part_no = part_no
            part.part_name = cls._clean(row.get('零件名称')) or part.part_name
            part.mold_id = mold.id
            part.mold_no = mold.mold_no
            part.drawing_no = cls._clean(row.get('零件图号')) or part.drawing_no
            part.is_deleted = 0
            part.updated_by = current_user_id
            part.updated_at = now
            await db.flush()
            return part

        part = Part(
            part_no=part_no,
            part_name=cls._clean(row.get('零件名称')) or part_no,
            mold_id=mold.id,
            mold_no=mold.mold_no,
            drawing_no=cls._clean(row.get('零件图号')) or None,
            created_by=current_user_id,
            created_at=now,
        )
        db.add(part)
        await db.flush()
        return part
