from __future__ import annotations

import sys

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from module_admin.dao.contract_dao import ContractDao
from module_admin.dao.material_dao import MaterialDao
from module_admin.dao.mold_dao import MoldDao
from module_admin.dao.partner_dao import PartnerDao
from module_admin.dao.project_dao import ProjectDao
from module_admin.dao.purchase_request_dao import PurchaseRequestDao
from module_admin.dao.purchase_request_detail_dao import PurchaseRequestDetailDao
from module_admin.entity.do.purchase_order_detail_do import PurchaseOrderDetail
from module_admin.entity.vo.purchase_order_vo import PurchaseOrderModel


class PurchaseOrderPrepareService:
    """采购订单创建/编辑前的快照补齐、关系校验和明细校验。"""

    @staticmethod
    def _order_service(order_service=None):
        if order_service is not None:
            return order_service
        from module_admin.service.purchase_order_service import PurchaseOrderService

        return PurchaseOrderService

    @staticmethod
    def _facade_module_attr(order_service, name: str, fallback):
        if order_service is None:
            return fallback
        module_name = getattr(order_service, '__module__', None)
        if not module_name:
            return fallback
        module = sys.modules.get(module_name)
        return getattr(module, name, fallback) if module is not None else fallback

    @classmethod
    def apply_material_snapshot(cls, detail, material) -> None:
        if not material:
            return
        detail.material_no = detail.material_no or material.material_no
        detail.material_name = detail.material_name or material.material_name
        detail.specification = detail.specification or material.specification
        detail.unit = detail.unit or material.unit

    @classmethod
    async def fill_partner_snapshot(
        cls,
        db: AsyncSession,
        purchase_order: PurchaseOrderModel,
        *,
        order_service=None,
    ) -> None:
        service = cls._order_service(order_service)
        partner_dao = cls._facade_module_attr(service, 'PartnerDao', PartnerDao)
        if not purchase_order.partner_id:
            return
        partner = await partner_dao.get_partner_by_id(db, purchase_order.partner_id)
        if not partner:
            return
        purchase_order.partner_name = partner.partner_name
        if not purchase_order.contact_person:
            purchase_order.contact_person = partner.contact_name
        if not purchase_order.contact_phone:
            purchase_order.contact_phone = partner.contact_phone

    @classmethod
    async def fill_receive_party_snapshot(
        cls,
        db: AsyncSession,
        purchase_order: PurchaseOrderModel,
        *,
        order_service=None,
    ) -> None:
        service = cls._order_service(order_service)
        partner_dao = cls._facade_module_attr(service, 'PartnerDao', PartnerDao)
        receive_mode = purchase_order.receive_mode or 'company_warehouse'
        purchase_order.receive_mode = receive_mode
        if receive_mode == 'direct_to_outsource':
            if purchase_order.receive_party_id is None:
                raise ValueError('Direct delivery purchase order must select an outsource processor')
            processor = await partner_dao.get_partner_by_id(db, int(purchase_order.receive_party_id))
            if not processor:
                raise ValueError('Outsource processor does not exist')
            if int(processor.partner_type or 0) != 3:
                raise ValueError('Receive party must be an outsource processor')
            purchase_order.receive_party_type = 'outsourcer'
            purchase_order.receive_party_name = processor.partner_name
            return

        purchase_order.receive_mode = 'company_warehouse'
        purchase_order.receive_party_type = 'company'
        purchase_order.receive_party_id = None
        purchase_order.receive_party_name = None

    @classmethod
    async def fill_request_snapshot(
        cls,
        db: AsyncSession,
        purchase_order: PurchaseOrderModel,
        *,
        order_service=None,
    ) -> None:
        service = cls._order_service(order_service)
        request_dao = cls._facade_module_attr(service, 'PurchaseRequestDao', PurchaseRequestDao)
        if not purchase_order.request_id:
            return
        purchase_request = await request_dao.get_purchase_request_by_id(db, purchase_order.request_id)
        if not purchase_request:
            raise ValueError('采购申请不存在')
        purchase_order.request_no = purchase_request.request_no

    @staticmethod
    def has_request_detail_binding(purchase_order: PurchaseOrderModel) -> bool:
        return any(getattr(detail, 'request_detail_id', None) for detail in purchase_order.detail_list or [])

    @staticmethod
    def project_matches_contract(project, contract) -> bool:
        if project is None or contract is None:
            return False
        if getattr(project, 'contract_id', None) is not None and getattr(contract, 'id', None) is not None:
            return int(project.contract_id) == int(contract.id)
        project_contract_no = getattr(project, 'contract_no', None)
        contract_no = getattr(contract, 'contract_no', None)
        return bool(project_contract_no and contract_no and project_contract_no == contract_no)

    @classmethod
    async def validate_direct_order_relation(
        cls,
        db: AsyncSession,
        purchase_order: PurchaseOrderModel,
        *,
        order_service=None,
    ) -> None:
        service = cls._order_service(order_service)
        contract_dao = cls._facade_module_attr(service, 'ContractDao', ContractDao)
        mold_dao = cls._facade_module_attr(service, 'MoldDao', MoldDao)
        project_dao = cls._facade_module_attr(service, 'ProjectDao', ProjectDao)
        if purchase_order.contract_id is None:
            raise ValueError('直接下单时必须选择合同')
        if purchase_order.mold_id is None:
            raise ValueError('直接下单时必须选择模具')

        contract = await contract_dao.get_contract_by_id(db, int(purchase_order.contract_id))
        if not contract:
            raise ValueError('关联合同不存在')

        mold = await mold_dao.get_mold_by_id(db, int(purchase_order.mold_id))
        if not mold:
            raise ValueError('关联模具不存在')

        project = None
        if purchase_order.project_id is not None:
            project = await project_dao.get_project_by_id(db, int(purchase_order.project_id))
            if not project:
                raise ValueError('关联项目不存在')
            if not service._project_matches_contract(project, contract):
                raise ValueError('所选项目不属于所选合同')

        if getattr(mold, 'project_id', None) is not None:
            mold_project = await project_dao.get_project_by_id(db, int(mold.project_id))
            if not mold_project:
                raise ValueError('所选模具关联的项目不存在')
            if project is not None and int(project.id) != int(mold_project.id):
                raise ValueError('所选模具不属于所选项目')
            project = mold_project
            if not service._project_matches_contract(project, contract):
                raise ValueError('所选模具所属项目不属于所选合同')
        elif purchase_order.project_id is not None:
            raise ValueError('当前模具未关联项目，项目必须留空')

        purchase_order.contract_id = int(contract.id)
        purchase_order.contract_no = contract.contract_no
        purchase_order.mold_id = int(mold.id)
        purchase_order.mold_no = mold.mold_no
        if project is not None:
            purchase_order.project_id = int(project.id)
            purchase_order.project_no = project.project_no
        else:
            purchase_order.project_id = None
            purchase_order.project_no = None

    @staticmethod
    def apply_direct_order_detail_context(purchase_order: PurchaseOrderModel) -> None:
        for detail in purchase_order.detail_list or []:
            if detail.request_detail_id:
                continue
            if detail.mold_id is not None and purchase_order.mold_id is not None:
                if int(detail.mold_id) != int(purchase_order.mold_id):
                    raise ValueError('直接下单的明细必须与订单头选择的模具一致')
            detail.mold_id = purchase_order.mold_id
            detail.mold_no = purchase_order.mold_no

    @staticmethod
    def normalize_mold_no_snapshot(value) -> str | None:
        normalized = str(value or '').strip()
        return normalized or None

    @classmethod
    def resolve_unique_text_mold_no_snapshot(
        cls,
        purchase_order: PurchaseOrderModel,
        *,
        order_service=None,
    ) -> str | None:
        service = cls._order_service(order_service)
        mold_nos: set[str] = set()
        order_mold_no = service._normalize_mold_no_snapshot(getattr(purchase_order, 'mold_no', None))
        if order_mold_no:
            mold_nos.add(order_mold_no)
        for detail in purchase_order.detail_list or []:
            detail_mold_no = service._normalize_mold_no_snapshot(getattr(detail, 'mold_no', None))
            if detail_mold_no:
                mold_nos.add(detail_mold_no)
        return next(iter(mold_nos)) if len(mold_nos) == 1 else None

    @classmethod
    async def sync_request_order_relation_snapshot(
        cls,
        db: AsyncSession,
        purchase_order: PurchaseOrderModel,
        *,
        order_service=None,
    ) -> None:
        service = cls._order_service(order_service)
        mold_dao = cls._facade_module_attr(service, 'MoldDao', MoldDao)
        project_dao = cls._facade_module_attr(service, 'ProjectDao', ProjectDao)
        contract_dao = cls._facade_module_attr(service, 'ContractDao', ContractDao)
        text_mold_no = service._resolve_unique_text_mold_no_snapshot(purchase_order)
        mold_ids = {
            int(detail.mold_id)
            for detail in purchase_order.detail_list or []
            if getattr(detail, 'mold_id', None) is not None
        }
        if purchase_order.mold_id is not None:
            mold_ids.add(int(purchase_order.mold_id))

        if len(mold_ids) != 1:
            purchase_order.contract_id = None
            purchase_order.contract_no = None
            purchase_order.project_id = None
            purchase_order.project_no = None
            purchase_order.mold_id = None
            purchase_order.mold_no = text_mold_no if not mold_ids else None
            return

        mold = await mold_dao.get_mold_by_id(db, next(iter(mold_ids)))
        if not mold:
            purchase_order.contract_id = None
            purchase_order.contract_no = None
            purchase_order.project_id = None
            purchase_order.project_no = None
            purchase_order.mold_id = None
            purchase_order.mold_no = text_mold_no
            return

        purchase_order.mold_id = int(mold.id)
        purchase_order.mold_no = mold.mold_no

        if getattr(mold, 'project_id', None) is None:
            purchase_order.project_id = None
            purchase_order.project_no = None
            purchase_order.contract_id = None
            purchase_order.contract_no = None
            return

        project = await project_dao.get_project_by_id(db, int(mold.project_id))
        if not project:
            purchase_order.project_id = None
            purchase_order.project_no = None
            purchase_order.contract_id = None
            purchase_order.contract_no = None
            return

        purchase_order.project_id = int(project.id)
        purchase_order.project_no = project.project_no

        contract = None
        if getattr(project, 'contract_id', None) is not None:
            contract = await contract_dao.get_contract_by_id(db, int(project.contract_id))
        elif getattr(project, 'contract_no', None):
            contract = await contract_dao.get_contract_by_no(db, project.contract_no)

        purchase_order.contract_id = int(contract.id) if contract and getattr(contract, 'id', None) is not None else None
        purchase_order.contract_no = (
            contract.contract_no if contract and getattr(contract, 'contract_no', None) else getattr(project, 'contract_no', None)
        )

    @classmethod
    async def prepare_order_details(
        cls,
        db: AsyncSession,
        purchase_order: PurchaseOrderModel,
        *,
        order_service=None,
    ) -> tuple[set[int], set[int]]:
        service = cls._order_service(order_service)
        request_detail_dao = cls._facade_module_attr(service, 'PurchaseRequestDetailDao', PurchaseRequestDetailDao)
        request_dao = cls._facade_module_attr(service, 'PurchaseRequestDao', PurchaseRequestDao)
        material_dao = cls._facade_module_attr(service, 'MaterialDao', MaterialDao)
        order_detail_model = cls._facade_module_attr(service, 'PurchaseOrderDetail', PurchaseOrderDetail)
        request_detail_ids: set[int] = set()
        bom_ids: set[int] = set()
        request_ids: set[int] = set()
        payload_request_quantities: dict[int, float] = {}
        request_detail_supplier_ids: set[int] = set()
        excluded_order_ids = {
            int(order_id)
            for order_id in (getattr(purchase_order, 'exclude_order_ids', None) or [])
            if order_id is not None
        }

        for detail in purchase_order.detail_list or []:
            if detail.request_detail_id:
                request_detail_id = int(detail.request_detail_id)
                request_detail = await request_detail_dao.get_purchase_request_detail_by_id(db, request_detail_id)
                if not request_detail:
                    raise ValueError('采购申请明细不存在')
                if int(getattr(request_detail, 'supplier_confirmed_flag', 0) or 0) != 1:
                    raise ValueError(f'采购申请明细 {request_detail_id} 尚未确认最终供应商，不能生成采购订单')
                if getattr(request_detail, 'supplier_id', None) is None:
                    raise ValueError(f'采购申请明细 {request_detail_id} 缺少最终供应商，不能生成采购订单')
                request_detail_ids.add(request_detail_id)
                request_detail_supplier_ids.add(int(request_detail.supplier_id))
                if request_detail.request_id is not None:
                    request_ids.add(int(request_detail.request_id))
                if detail.bom_id is None:
                    detail.bom_id = request_detail.bom_id
                if detail.material_id is None:
                    detail.material_id = request_detail.material_id
                if not detail.material_no:
                    detail.material_no = request_detail.material_no
                if not detail.material_name:
                    detail.material_name = request_detail.material_name
                if not detail.material_mark:
                    detail.material_mark = request_detail.material_mark
                if not detail.specification:
                    detail.specification = request_detail.specification
                if not detail.unit:
                    detail.unit = request_detail.unit
                if detail.mold_id is None:
                    detail.mold_id = request_detail.mold_id
                if not detail.mold_no:
                    detail.mold_no = request_detail.mold_no
                if detail.part_id is None:
                    detail.part_id = request_detail.part_id
                if not detail.part_name:
                    detail.part_name = request_detail.part_name
                if purchase_order.partner_id is None:
                    purchase_order.partner_id = int(request_detail.supplier_id)
                elif int(purchase_order.partner_id) != int(request_detail.supplier_id):
                    raise ValueError(f'采购申请明细 {request_detail_id} 的最终供应商与订单头供应商不一致')
                if not purchase_order.partner_name and getattr(request_detail, 'supplier_name', None):
                    purchase_order.partner_name = request_detail.supplier_name

                other_ordered_quantity = float(
                    await db.scalar(
                        select(func.coalesce(func.sum(order_detail_model.quantity), 0)).where(
                            order_detail_model.request_detail_id == request_detail_id,
                            order_detail_model.order_id != purchase_order.id if purchase_order.id is not None else True,
                            order_detail_model.order_id.not_in(excluded_order_ids) if excluded_order_ids else True,
                        )
                    )
                    or 0
                )
                request_quantity = float(request_detail.quantity or 0)
                remaining_quantity = max(request_quantity - other_ordered_quantity, 0)
                current_payload_quantity = float(payload_request_quantities.get(request_detail_id, 0) or 0)
                if detail.quantity is None:
                    detail.quantity = max(remaining_quantity - current_payload_quantity, 0)

                detail_quantity = float(detail.quantity or 0)
                if detail_quantity <= 0:
                    raise ValueError('采购订单明细数量必须大于 0')
                if detail_quantity + current_payload_quantity - remaining_quantity > 1e-6:
                    raise ValueError('采购订单明细数量不能超过申请明细的剩余可下单数量')
                payload_request_quantities[request_detail_id] = current_payload_quantity + detail_quantity

            if detail.bom_id is not None:
                bom_ids.add(int(detail.bom_id))
            if detail.material_id is not None and (
                not detail.material_no or not detail.material_name or not detail.specification or not detail.unit
            ):
                material = await material_dao.get_by_id(db, int(detail.material_id))
                service._apply_material_snapshot(detail, material)

        if purchase_order.request_id is not None:
            request_ids.add(int(purchase_order.request_id))
        if purchase_order.request_id is not None and len(request_ids) > 1:
            raise ValueError('订单头上的采购申请与明细来源申请不一致')
        if purchase_order.request_id is None and len(request_ids) == 1:
            purchase_order.request_id = next(iter(request_ids))
        if len(request_detail_supplier_ids) > 1:
            raise ValueError('同一张采购订单只能包含同一个最终供应商的采购申请明细')

        request_ids_to_validate = {int(purchase_order.request_id)} if purchase_order.request_id is not None else request_ids
        request_no_by_id: dict[int, str | None] = {}
        for request_id in request_ids_to_validate:
            purchase_request = await request_dao.get_purchase_request_by_id(db, int(request_id))
            if not purchase_request:
                raise ValueError('采购申请不存在')
            request_no_by_id[int(request_id)] = purchase_request.request_no
            if int(purchase_request.status or 0) not in (1, 2):
                raise ValueError('只有已审批或采购中的采购申请才能登记采购订单')

        if purchase_order.request_id is not None:
            purchase_order.request_no = request_no_by_id.get(int(purchase_order.request_id))
        else:
            purchase_order.request_no = None

        return request_detail_ids, bom_ids
