import json
from datetime import datetime
from decimal import Decimal
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_admin.dao.contract_dao import ContractDao
from module_admin.dao.mold_dao import MoldDao
from module_admin.dao.part_dao import PartDao
from module_admin.dao.project_dao import ProjectDao
from module_admin.entity.do.contract_do import Contract
from module_admin.entity.vo.contract_vo import (
    ContractChangeModel,
    ContractExportModel,
    ContractModel,
    ContractPageQueryModel,
    ContractPaymentPlanModel,
    DeleteContractModel,
    PaymentRecordModel,
)
from utils.common_util import CamelCaseUtil
from utils.excel_util import ExcelUtil


class ContractService:
    @classmethod
    async def get_contract_list_services(
        cls, db: AsyncSession, query_object: ContractPageQueryModel, is_page: bool = False
    ) -> PageModel | list[ContractModel]:
        contract_list_result = await ContractDao.get_contract_list(db, query_object, is_page)
        return cls._sanitize_contract_result(contract_list_result)

    @classmethod
    async def add_contract_services(cls, db: AsyncSession, contract: ContractModel) -> None:
        await ContractDao.add_contract_dao(db, contract)
        await db.commit()

    @classmethod
    async def edit_contract_services(cls, db: AsyncSession, contract: ContractModel) -> None:
        contract_dict = contract.model_dump(exclude_unset=True, exclude={'created_at', 'updated_at', 'created_by_name'})
        contract_dict.pop('created_by_name', None)
        await ContractDao.edit_contract_dao(db, contract_dict)
        await db.commit()

    @classmethod
    async def delete_contract_services(cls, db: AsyncSession, delete_contract: DeleteContractModel) -> None:
        contract_id_list = delete_contract.ids.split(',') if delete_contract.ids else []
        if contract_id_list:
            contract_ids = [int(contract_id) for contract_id in contract_id_list]
            contracts = await ContractDao.get_contract_list_by_ids(db, contract_ids)
            contract_nos = [contract.contract_no for contract in contracts if getattr(contract, 'contract_no', None)]

            projects = await ProjectDao.get_projects_by_contracts(
                db,
                contract_ids=contract_ids,
                contract_nos=contract_nos,
            )
            project_ids = [int(project.id) for project in projects if getattr(project, 'id', None) is not None]

            molds = await MoldDao.get_molds_by_project_ids(db, project_ids)
            mold_ids = [int(mold.id) for mold in molds if getattr(mold, 'id', None) is not None]

            await PartDao.delete_parts_by_mold_ids_hard(db, mold_ids)
            await MoldDao.delete_mold_amounts_by_relation_ids(
                db,
                contract_ids=contract_ids,
                project_ids=project_ids,
                mold_ids=mold_ids,
            )

            if mold_ids:
                await MoldDao.delete_mold_dao(db, mold_ids)
            if project_ids:
                await ProjectDao.delete_project_dao(db, project_ids)

            await ContractDao.delete_contract_relations_by_contract_ids(db, contract_ids)
            await ContractDao.delete_contract_dao(db, contract_ids)
            await db.commit()

    @classmethod
    async def get_contract_detail_services(cls, db: AsyncSession, contract_id: int) -> Contract | None:
        contract = await ContractDao.get_contract_by_id(db, contract_id)
        return cls._sanitize_contract_item(contract)

    @classmethod
    async def get_contract_detail_by_no_services(cls, db: AsyncSession, contract_no: str) -> Contract | None:
        contract = await ContractDao.get_contract_by_no(db, contract_no)
        return cls._sanitize_contract_item(contract)

    @classmethod
    async def get_contract_change_list_services(
        cls, db: AsyncSession, contract_id: int
    ) -> list[ContractChangeModel]:
        change_list = await ContractDao.get_contract_change_list(db, contract_id)
        return [ContractChangeModel.model_validate(item) for item in change_list]

    @classmethod
    async def get_contract_change_detail_services(
        cls, db: AsyncSession, change_id: int
    ) -> ContractChangeModel | None:
        change = await ContractDao.get_contract_change_by_id(db, change_id)
        return ContractChangeModel.model_validate(change) if change else None

    @classmethod
    async def add_contract_change_services(cls, db: AsyncSession, change: ContractChangeModel) -> None:
        await ContractDao.add_contract_change_dao(db, change)
        await db.commit()

    @classmethod
    async def edit_contract_change_services(cls, db: AsyncSession, change: ContractChangeModel) -> None:
        change_dict = change.model_dump(exclude_unset=True, exclude={'created_at', 'created_by_name'})
        change_dict.pop('created_by_name', None)
        await ContractDao.edit_contract_change_dao(db, change_dict)
        await db.commit()

    @classmethod
    async def delete_contract_change_services(cls, db: AsyncSession, change_id: int) -> None:
        await ContractDao.delete_contract_change_dao(db, change_id)
        await db.commit()

    @classmethod
    async def get_payment_plan_list_services(
        cls, db: AsyncSession, contract_id: int
    ) -> list[ContractPaymentPlanModel]:
        plan_list = await ContractDao.get_payment_plan_list(db, contract_id)
        return [ContractPaymentPlanModel.model_validate(item) for item in plan_list]

    @classmethod
    async def add_payment_plan_services(cls, db: AsyncSession, plan: ContractPaymentPlanModel) -> None:
        await ContractDao.add_payment_plan_dao(db, plan)
        await db.commit()

    @classmethod
    async def edit_payment_plan_services(cls, db: AsyncSession, plan: ContractPaymentPlanModel) -> None:
        plan_dict = plan.model_dump(exclude_unset=True, exclude={'created_at', 'updated_at'})
        await ContractDao.edit_payment_plan_dao(db, plan_dict)
        await db.commit()

    @classmethod
    async def delete_payment_plan_services(cls, db: AsyncSession, plan_id: int) -> None:
        await ContractDao.delete_payment_plan_dao(db, plan_id)
        await db.commit()

    @classmethod
    async def get_payment_record_list_services(
        cls, db: AsyncSession, contract_id: int
    ) -> list[PaymentRecordModel]:
        record_list = await ContractDao.get_payment_record_list(db, contract_id)
        return [PaymentRecordModel.model_validate(item) for item in record_list]

    @classmethod
    async def add_payment_record_services(cls, db: AsyncSession, record: PaymentRecordModel) -> None:
        await ContractDao.add_payment_record_dao(db, record)
        await db.commit()

    @classmethod
    async def edit_payment_record_services(cls, db: AsyncSession, record: PaymentRecordModel) -> None:
        record_dict = record.model_dump(exclude_unset=True, exclude={'created_at', 'updated_at'})
        await ContractDao.edit_payment_record_dao(db, record_dict)
        await db.commit()

    @classmethod
    async def delete_payment_record_services(cls, db: AsyncSession, record_id: int) -> None:
        await ContractDao.delete_payment_record_dao(db, record_id)
        await db.commit()

    @classmethod
    async def get_contract_export_data_services(
        cls, db: AsyncSession, query_object: ContractExportModel
    ) -> list[dict]:
        export_scope = query_object.export_scope or 'all'
        if export_scope == 'page':
            page_result = await ContractDao.get_contract_list(db, query_object, is_page=True)
            return [cls._normalize_contract_item(item) for item in page_result.rows]

        if export_scope == 'selected':
            return [
                cls._normalize_contract_item(item)
                for item in await ContractDao.get_contract_list(db, query_object, is_page=False)
            ]

        query_object.ids = None
        return [
            cls._normalize_contract_item(item)
            for item in await ContractDao.get_contract_list(db, query_object, is_page=False)
        ]

    @classmethod
    async def export_contract_list_services(cls, contract_list: list[dict]) -> bytes:
        mapping_dict = {
            'contractNo': '合同编号',
            'contractName': '合同名称',
            'supplierName': '供应商',
            'contractTypeText': '合同类型',
            'contractAmount': '合同金额',
            'signDateText': '签约日期',
            'statusText': '状态',
            'fileUrl': '附件地址',
            'remark': '备注',
        }
        export_rows = []
        for item in contract_list:
            export_rows.append(
                {
                    'contractNo': item.get('contractNo'),
                    'contractName': item.get('contractName'),
                    'supplierName': item.get('supplierName'),
                    'contractTypeText': cls._contract_type_text(item.get('contractType')),
                    'contractAmount': cls._decimal_text(item.get('contractAmount')),
                    'signDateText': cls._date_text(item.get('signDate')),
                    'statusText': cls._status_text(item.get('status')),
                    'fileUrl': item.get('fileUrl'),
                    'remark': item.get('remark'),
                }
            )
        return ExcelUtil.export_list2excel(export_rows, mapping_dict)

    @staticmethod
    def _normalize_contract_item(item: dict | Contract) -> dict:
        result = CamelCaseUtil.transform_result(item)
        result['remark'] = ContractService._sanitize_remark(result.get('remark'))
        return result

    @classmethod
    def _sanitize_contract_result(cls, result: PageModel | list[ContractModel]) -> PageModel | list[ContractModel]:
        if isinstance(result, PageModel):
            result.rows = [cls._sanitize_contract_item(item) for item in result.rows]
            return result
        return [cls._sanitize_contract_item(item) for item in result]

    @classmethod
    def _sanitize_contract_item(cls, item: Contract | dict | None) -> Contract | dict | None:
        if item is None:
            return None
        if isinstance(item, dict):
            next_item = dict(item)
            next_item['remark'] = cls._sanitize_remark(next_item.get('remark'))
            return next_item
        item.remark = cls._sanitize_remark(getattr(item, 'remark', None))
        return item

    @staticmethod
    def _sanitize_remark(remark: Any) -> str | None:
        if remark in (None, ''):
            return remark
        if not isinstance(remark, str):
            return str(remark)
        try:
            data = json.loads(remark)
        except Exception:
            return remark
        if not isinstance(data, dict):
            return remark
        analysis_keys = {'客户类型', '业务类型', '甲方名称', '增值税税率', '质保期', '模具产权归属', '付款计划'}
        if '付款计划' in data and len(set(data.keys()) & analysis_keys) >= 2:
            return ''
        return remark

    @staticmethod
    def _contract_type_text(value: int | str | None) -> str:
        mapping = {1: '采购合同', 2: '销售合同', 3: '外协承揽合同', 4: '其他合同'}
        return mapping.get(int(value), '-') if value not in (None, '') else '-'

    @staticmethod
    def _status_text(value: int | str | None) -> str:
        mapping = {1: '草稿', 2: '审批中', 3: '已生效', 4: '已完成', 5: '已终止'}
        return mapping.get(int(value), '-') if value not in (None, '') else '-'

    @staticmethod
    def _date_text(value) -> str:
        if not value:
            return ''
        if isinstance(value, str):
            return value[:10]
        if isinstance(value, datetime):
            return value.strftime('%Y-%m-%d')
        return str(value)

    @staticmethod
    def _decimal_text(value) -> str:
        if value in (None, ''):
            return ''
        if isinstance(value, Decimal):
            return format(value, 'f')
        return str(value)
