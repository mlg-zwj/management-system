from datetime import datetime

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from common.vo import PageModel
from module_admin.dao.bom_dao import BomDao
from module_admin.dao.contract_dao import ContractDao
from module_admin.dao.material_dao import MaterialDao
from module_admin.dao.mold_dao import MoldDao
from module_admin.dao.partner_dao import PartnerDao
from module_admin.dao.project_dao import ProjectDao
from module_admin.dao.purchase_order_dao import PurchaseOrderDao
from module_admin.dao.purchase_order_detail_dao import PurchaseOrderDetailDao
from module_admin.dao.purchase_request_dao import PurchaseRequestDao
from module_admin.dao.purchase_request_detail_dao import PurchaseRequestDetailDao
from module_admin.entity.do.material_inbound_detail_do import MaterialInboundDetail
from module_admin.entity.do.purchase_order_detail_do import PurchaseOrderDetail
from module_admin.entity.do.purchase_order_do import PurchaseOrder
from module_admin.entity.do.purchase_request_detail_do import PurchaseRequestDetail
from module_admin.entity.do.purchase_request_do import PurchaseRequest
from module_admin.entity.vo.purchase_order_vo import DeletePurchaseOrderModel, PurchaseOrderModel, PurchaseOrderPageQueryModel
from module_admin.service.purchase_request_detail_service import PurchaseRequestDetailService
from module_admin.service.purchase_request_service import PurchaseRequestService


class PurchaseOrderService:
    """Purchase order service."""

    @staticmethod
    def _apply_material_snapshot(detail, material) -> None:
        if not material:
            return
        detail.material_no = detail.material_no or material.material_no
        detail.material_name = detail.material_name or material.material_name
        detail.specification = detail.specification or material.specification
        detail.unit = detail.unit or material.unit

    @staticmethod
    async def _fill_partner_snapshot(db: AsyncSession, purchase_order: PurchaseOrderModel) -> None:
        if not purchase_order.partner_id:
            return
        partner = await PartnerDao.get_partner_by_id(db, purchase_order.partner_id)
        if not partner:
            return
        purchase_order.partner_name = partner.partner_name
        if not purchase_order.contact_person:
            purchase_order.contact_person = partner.contact_name
        if not purchase_order.contact_phone:
            purchase_order.contact_phone = partner.contact_phone

    @staticmethod
    async def _fill_request_snapshot(db: AsyncSession, purchase_order: PurchaseOrderModel) -> None:
        if not purchase_order.request_id:
            return
        purchase_request = await PurchaseRequestDao.get_purchase_request_by_id(db, purchase_order.request_id)
        if not purchase_request:
            raise ValueError('采购申请不存在')
        purchase_order.request_no = purchase_request.request_no

    @staticmethod
    def _has_request_detail_binding(purchase_order: PurchaseOrderModel) -> bool:
        return any(getattr(detail, 'request_detail_id', None) for detail in purchase_order.detail_list or [])

    @staticmethod
    def _project_matches_contract(project, contract) -> bool:
        if project is None or contract is None:
            return False
        if getattr(project, 'contract_id', None) is not None and getattr(contract, 'id', None) is not None:
            return int(project.contract_id) == int(contract.id)
        project_contract_no = getattr(project, 'contract_no', None)
        contract_no = getattr(contract, 'contract_no', None)
        return bool(project_contract_no and contract_no and project_contract_no == contract_no)

    @classmethod
    async def _validate_direct_order_relation(
        cls, db: AsyncSession, purchase_order: PurchaseOrderModel
    ) -> None:
        if purchase_order.contract_id is None:
            raise ValueError('直接下单时必须选择合同')
        if purchase_order.mold_id is None:
            raise ValueError('直接下单时必须选择模具')

        contract = await ContractDao.get_contract_by_id(db, int(purchase_order.contract_id))
        if not contract:
            raise ValueError('关联合同不存在')

        mold = await MoldDao.get_mold_by_id(db, int(purchase_order.mold_id))
        if not mold:
            raise ValueError('关联模具不存在')

        project = None
        if purchase_order.project_id is not None:
            project = await ProjectDao.get_project_by_id(db, int(purchase_order.project_id))
            if not project:
                raise ValueError('关联项目不存在')
            if not cls._project_matches_contract(project, contract):
                raise ValueError('所选项目不属于所选合同')

        if getattr(mold, 'project_id', None) is not None:
            mold_project = await ProjectDao.get_project_by_id(db, int(mold.project_id))
            if not mold_project:
                raise ValueError('所选模具关联的项目不存在')
            if project is not None and int(project.id) != int(mold_project.id):
                raise ValueError('所选模具不属于所选项目')
            project = mold_project
            if not cls._project_matches_contract(project, contract):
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
    def _apply_direct_order_detail_context(purchase_order: PurchaseOrderModel) -> None:
        for detail in purchase_order.detail_list or []:
            if detail.request_detail_id:
                continue
            if detail.mold_id is not None and purchase_order.mold_id is not None:
                if int(detail.mold_id) != int(purchase_order.mold_id):
                    raise ValueError('直接下单的明细必须与订单头选择的模具一致')
            detail.mold_id = purchase_order.mold_id
            detail.mold_no = purchase_order.mold_no

    @classmethod
    async def _sync_request_order_relation_snapshot(
        cls, db: AsyncSession, purchase_order: PurchaseOrderModel
    ) -> None:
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
            purchase_order.mold_no = None
            return

        mold = await MoldDao.get_mold_by_id(db, next(iter(mold_ids)))
        if not mold:
            purchase_order.contract_id = None
            purchase_order.contract_no = None
            purchase_order.project_id = None
            purchase_order.project_no = None
            purchase_order.mold_id = None
            purchase_order.mold_no = None
            return

        purchase_order.mold_id = int(mold.id)
        purchase_order.mold_no = mold.mold_no

        if getattr(mold, 'project_id', None) is None:
            purchase_order.project_id = None
            purchase_order.project_no = None
            purchase_order.contract_id = None
            purchase_order.contract_no = None
            return

        project = await ProjectDao.get_project_by_id(db, int(mold.project_id))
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
            contract = await ContractDao.get_contract_by_id(db, int(project.contract_id))
        elif getattr(project, 'contract_no', None):
            contract = await ContractDao.get_contract_by_no(db, project.contract_no)

        purchase_order.contract_id = int(contract.id) if contract and getattr(contract, 'id', None) is not None else None
        purchase_order.contract_no = (
            contract.contract_no if contract and getattr(contract, 'contract_no', None) else getattr(project, 'contract_no', None)
        )

    @classmethod
    async def _prepare_order_details(
        cls, db: AsyncSession, purchase_order: PurchaseOrderModel
    ) -> tuple[set[int], set[int]]:
        request_detail_ids: set[int] = set()
        bom_ids: set[int] = set()
        request_ids: set[int] = set()
        payload_request_quantities: dict[int, float] = {}

        for detail in purchase_order.detail_list or []:
            if detail.request_detail_id:
                request_detail_id = int(detail.request_detail_id)
                request_detail = await PurchaseRequestDetailDao.get_purchase_request_detail_by_id(db, request_detail_id)
                if not request_detail:
                    raise ValueError('采购申请明细不存在')
                request_detail_ids.add(request_detail_id)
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

                other_ordered_quantity = float(
                    await db.scalar(
                        select(func.coalesce(func.sum(PurchaseOrderDetail.quantity), 0)).where(
                            PurchaseOrderDetail.request_detail_id == request_detail_id,
                            PurchaseOrderDetail.order_id != purchase_order.id if purchase_order.id is not None else True,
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
                material = await MaterialDao.get_by_id(db, int(detail.material_id))
                cls._apply_material_snapshot(detail, material)

        if purchase_order.request_id is not None:
            request_ids.add(int(purchase_order.request_id))
        if purchase_order.request_id is not None and len(request_ids) > 1:
            raise ValueError('订单头上的采购申请与明细来源申请不一致')
        if purchase_order.request_id is None and len(request_ids) == 1:
            purchase_order.request_id = next(iter(request_ids))

        request_ids_to_validate = {int(purchase_order.request_id)} if purchase_order.request_id is not None else request_ids
        request_no_by_id: dict[int, str | None] = {}
        for request_id in request_ids_to_validate:
            purchase_request = await PurchaseRequestDao.get_purchase_request_by_id(db, int(request_id))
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

    @classmethod
    async def _sync_bom_purchase_state(cls, db: AsyncSession, bom_ids: set[int]) -> None:
        for bom_id in bom_ids:
            bom = await BomDao.get_bom_by_id(db, bom_id)
            if not bom:
                continue

            requested_quantity = float(
                await db.scalar(
                    select(func.coalesce(func.sum(PurchaseRequestDetail.quantity), 0))
                    .select_from(PurchaseRequestDetail)
                    .join(PurchaseRequest, PurchaseRequestDetail.request_id == PurchaseRequest.id)
                    .where(
                        PurchaseRequestDetail.bom_id == bom_id,
                        PurchaseRequest.status != 4,
                    )
                )
                or 0
            )
            ordered_quantity = float(
                await db.scalar(
                    select(func.coalesce(func.sum(PurchaseOrderDetail.quantity), 0)).where(PurchaseOrderDetail.bom_id == bom_id)
                )
                or 0
            )
            inbound_quantity = float(
                await db.scalar(
                    select(
                        func.coalesce(
                            func.sum(func.coalesce(MaterialInboundDetail.qualified_quantity, MaterialInboundDetail.inbound_quantity, 0)),
                            0,
                        )
                    ).where(MaterialInboundDetail.bom_id == bom_id)
                )
                or 0
            )
            latest_purchase_id = await db.scalar(
                select(func.max(PurchaseOrderDetail.order_id)).where(PurchaseOrderDetail.bom_id == bom_id)
            )
            if latest_purchase_id is None:
                latest_purchase_id = await db.scalar(
                    select(func.max(PurchaseRequestDetail.request_id))
                    .select_from(PurchaseRequestDetail)
                    .join(PurchaseRequest, PurchaseRequestDetail.request_id == PurchaseRequest.id)
                    .where(
                        PurchaseRequestDetail.bom_id == bom_id,
                        PurchaseRequest.status != 4,
                    )
                )

            bom.is_purchased = 1 if requested_quantity > 0 or ordered_quantity > 0 or inbound_quantity > 0 else 0
            bom.purchase_id = int(latest_purchase_id) if latest_purchase_id is not None else None

    @classmethod
    async def get_purchase_order_list_services(
        cls, db: AsyncSession, query_object: PurchaseOrderPageQueryModel, is_page: bool = False
    ) -> PageModel | list[PurchaseOrderModel]:
        return await PurchaseOrderDao.get_purchase_order_list(db, query_object, is_page)

    @classmethod
    async def add_purchase_order_services(cls, db: AsyncSession, purchase_order: PurchaseOrderModel) -> PurchaseOrder:
        if not purchase_order.order_no:
            purchase_order.order_no = await cls.generate_order_no(db)

        await cls._fill_partner_snapshot(db, purchase_order)
        is_direct_order = purchase_order.request_id is None and not cls._has_request_detail_binding(purchase_order)
        if is_direct_order:
            await cls._validate_direct_order_relation(db, purchase_order)
            cls._apply_direct_order_detail_context(purchase_order)

        await cls._fill_request_snapshot(db, purchase_order)
        request_detail_ids, bom_ids = await cls._prepare_order_details(db, purchase_order)
        if not is_direct_order:
            await cls._sync_request_order_relation_snapshot(db, purchase_order)

        purchase_order.status = 0
        db_purchase_order = await PurchaseOrderDao.add_purchase_order_dao(db, purchase_order)

        for detail in purchase_order.detail_list or []:
            detail.order_id = db_purchase_order.id
            detail.order_no = db_purchase_order.order_no
            await PurchaseOrderDetailDao.add_purchase_order_detail_dao(db, detail)

        await PurchaseRequestDetailService.sync_tracking_for_request_details(db, request_detail_ids)
        await cls._sync_bom_purchase_state(db, bom_ids)
        await db.commit()
        if purchase_order.request_id:
            await PurchaseRequestService.mark_as_ordered_services(db, purchase_order.request_id)
        return db_purchase_order

    @classmethod
    async def generate_order_no(cls, db: AsyncSession) -> str:
        today = datetime.now().strftime('%Y%m%d')
        prefix = f'PO{today}'
        result = await db.execute(
            select(PurchaseOrder.order_no)
            .where(PurchaseOrder.order_no.like(f'{prefix}%'))
            .order_by(PurchaseOrder.order_no.desc())
            .limit(1)
        )
        last_no = result.scalar()
        if last_no:
            suffix = last_no.replace(prefix, '', 1)
            seq = int(suffix) + 1 if suffix.isdigit() else 1
        else:
            seq = 1
        return f'{prefix}{seq:04d}'

    @classmethod
    async def edit_purchase_order_services(cls, db: AsyncSession, purchase_order: PurchaseOrderModel) -> None:
        await cls._fill_partner_snapshot(db, purchase_order)
        is_direct_order = purchase_order.request_id is None and not cls._has_request_detail_binding(purchase_order)
        if is_direct_order:
            await cls._validate_direct_order_relation(db, purchase_order)
            cls._apply_direct_order_detail_context(purchase_order)

        await cls._fill_request_snapshot(db, purchase_order)
        request_detail_ids, bom_ids = await cls._prepare_order_details(db, purchase_order)
        if not is_direct_order:
            await cls._sync_request_order_relation_snapshot(db, purchase_order)

        original_detail_list = await PurchaseOrderDetailDao.get_purchase_order_detail_list_by_order_id(db, purchase_order.id)
        if any(float(detail.inbound_quantity or 0) > 0 for detail in original_detail_list):
            raise ValueError('当前采购订单已发生入库，暂不支持直接修改明细')

        purchase_order_dict = purchase_order.model_dump(exclude_unset=True, exclude={'created_at', 'updated_at', 'detail_list'})
        await PurchaseOrderDao.edit_purchase_order_dao(db, purchase_order_dict)

        synced_request_detail_ids = set(request_detail_ids)
        synced_bom_ids = set(bom_ids)
        if purchase_order.detail_list is not None:
            await db.execute(delete(PurchaseOrderDetail).where(PurchaseOrderDetail.order_id == purchase_order.id))
            for detail in original_detail_list:
                if detail.request_detail_id is not None:
                    synced_request_detail_ids.add(int(detail.request_detail_id))
                if detail.bom_id is not None:
                    synced_bom_ids.add(int(detail.bom_id))
            for detail in purchase_order.detail_list:
                detail.order_id = purchase_order.id
                detail.order_no = purchase_order.order_no
                detail.id = None
                await PurchaseOrderDetailDao.add_purchase_order_detail_dao(db, detail)

        await PurchaseRequestDetailService.sync_tracking_for_request_details(db, synced_request_detail_ids)
        await cls._sync_bom_purchase_state(db, synced_bom_ids)
        await db.commit()

    @classmethod
    async def confirm_purchase_order_services(
        cls, db: AsyncSession, purchase_order_id: int, updated_by: int | None = None
    ) -> None:
        purchase_order = await PurchaseOrderDao.get_purchase_order_by_id(db, purchase_order_id)
        if not purchase_order:
            raise ValueError('采购订单不存在')
        current_status = int(purchase_order.get('status') or 0)
        if current_status != 0:
            raise ValueError('只有待确认状态的采购订单才能确认')

        detail_list = await PurchaseOrderDetailDao.get_purchase_order_detail_list_by_order_id(db, purchase_order_id)
        for detail in detail_list:
            if detail.material_id is None:
                continue
            if detail.material_no and detail.material_name and detail.specification and detail.unit:
                continue
            material = await MaterialDao.get_by_id(db, int(detail.material_id))
            cls._apply_material_snapshot(detail, material)
            detail.updated_at = datetime.now()

        update_dict = {
            'id': purchase_order_id,
            'status': 1,
            'updated_at': datetime.now(),
        }
        if purchase_order.get('order_date') is None:
            update_dict['order_date'] = datetime.now()
        if updated_by is not None:
            update_dict['updated_by'] = updated_by

        await PurchaseOrderDao.edit_purchase_order_dao(db, update_dict)
        await db.commit()

    @classmethod
    async def delete_purchase_order_services(cls, db: AsyncSession, delete_purchase_order: DeletePurchaseOrderModel) -> None:
        purchase_order_id_list = delete_purchase_order.ids.split(',') if delete_purchase_order.ids else []
        if not purchase_order_id_list:
            return

        order_ids = [int(purchase_order_id) for purchase_order_id in purchase_order_id_list]
        synced_request_detail_ids: set[int] = set()
        synced_bom_ids: set[int] = set()
        for order_id in order_ids:
            detail_list = await PurchaseOrderDetailDao.get_purchase_order_detail_list_by_order_id(db, order_id)
            if any(float(detail.inbound_quantity or 0) > 0 for detail in detail_list):
                raise ValueError('当前采购订单已发生入库，无法删除')
            for detail in detail_list:
                if detail.request_detail_id is not None:
                    synced_request_detail_ids.add(int(detail.request_detail_id))
                if detail.bom_id is not None:
                    synced_bom_ids.add(int(detail.bom_id))
            await db.execute(delete(PurchaseOrderDetail).where(PurchaseOrderDetail.order_id == order_id))

        await PurchaseOrderDao.delete_purchase_order_dao(db, order_ids)
        await PurchaseRequestDetailService.sync_tracking_for_request_details(db, synced_request_detail_ids)
        await cls._sync_bom_purchase_state(db, synced_bom_ids)
        await db.commit()

    @classmethod
    async def get_purchase_order_detail_services(cls, db: AsyncSession, purchase_order_id: int) -> dict | None:
        purchase_order = await PurchaseOrderDao.get_purchase_order_by_id(db, purchase_order_id)
        if purchase_order:
            detail_list = await PurchaseOrderDetailDao.get_purchase_order_detail_list_by_order_id(db, purchase_order_id)
            purchase_order['detail_list'] = detail_list
        return purchase_order
