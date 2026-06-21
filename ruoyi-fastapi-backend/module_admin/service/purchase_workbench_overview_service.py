from sqlalchemy.ext.asyncio import AsyncSession

from module_admin.entity.vo.purchase_workbench_vo import (
    PurchaseWorkbenchHistoryItemModel,
    PurchaseWorkbenchNodeHistoryModel,
    PurchaseWorkbenchOverviewNodeModel,
    PurchaseWorkbenchOverviewRowModel,
)
from module_admin.service.purchase_status_registry import PurchaseStatusRegistry
from module_admin.service.purchase_workbench_overview_display_service import PurchaseWorkbenchOverviewDisplayService


class PurchaseWorkbenchOverviewService:
    """工作台模具维度概览和节点历史聚合。"""

    OVERVIEW_NODE_TITLES = PurchaseWorkbenchOverviewDisplayService.OVERVIEW_NODE_TITLES

    @staticmethod
    def _clean_text(value) -> str | None:
        return PurchaseWorkbenchOverviewDisplayService._clean_text(value)

    @staticmethod
    def _workbench_service(workbench_service=None):
        if workbench_service is not None:
            return workbench_service
        from module_admin.service.purchase_workbench_service import PurchaseWorkbenchService

        return PurchaseWorkbenchService

    @classmethod
    def _build_overview_node(
        cls, code: str, status_label: str, status_type: str, history_count: int
    ) -> PurchaseWorkbenchOverviewNodeModel:
        return PurchaseWorkbenchOverviewDisplayService._build_overview_node(code, status_label, status_type, history_count)

    @staticmethod
    def _request_status_label(status: int | None) -> tuple[str, str]:
        return PurchaseWorkbenchOverviewDisplayService._request_status_label(status)

    @staticmethod
    def _order_status_label(status: int | None) -> tuple[str, str]:
        return PurchaseWorkbenchOverviewDisplayService._order_status_label(status)

    @staticmethod
    def _delivery_status_label(status: str | None) -> tuple[str, str]:
        return PurchaseWorkbenchOverviewDisplayService._delivery_status_label(status)

    @staticmethod
    def _inbound_status_label(status: int | None) -> tuple[str, str]:
        return PurchaseWorkbenchOverviewDisplayService._inbound_status_label(status)

    @classmethod
    def _build_request_node(cls, rows: list[dict]) -> PurchaseWorkbenchOverviewNodeModel:
        return PurchaseWorkbenchOverviewDisplayService._build_request_node(rows)

    @classmethod
    def _build_split_node(
        cls,
        request_rows: list[dict],
        order_rows: list[dict],
        *,
        workbench_service=None,
    ) -> PurchaseWorkbenchOverviewNodeModel:
        return PurchaseWorkbenchOverviewDisplayService._build_split_node(
            request_rows,
            order_rows,
            workbench_service=workbench_service,
        )

    @classmethod
    def _build_decision_node(cls, request_rows: list[dict]) -> PurchaseWorkbenchOverviewNodeModel:
        return PurchaseWorkbenchOverviewDisplayService._build_decision_node(request_rows)

    @classmethod
    def _build_pricing_node(cls, request_rows: list[dict]) -> PurchaseWorkbenchOverviewNodeModel:
        return PurchaseWorkbenchOverviewDisplayService._build_pricing_node(request_rows)

    @classmethod
    def _build_order_node(cls, order_rows: list[dict]) -> PurchaseWorkbenchOverviewNodeModel:
        return PurchaseWorkbenchOverviewDisplayService._build_order_node(order_rows)

    @classmethod
    def _build_delivery_node(
        cls, delivery_rows: list[dict], order_rows: list[dict]
    ) -> PurchaseWorkbenchOverviewNodeModel:
        return PurchaseWorkbenchOverviewDisplayService._build_delivery_node(delivery_rows, order_rows)

    @classmethod
    def _build_arrival_node(cls, delivery_rows: list[dict]) -> PurchaseWorkbenchOverviewNodeModel:
        return PurchaseWorkbenchOverviewDisplayService._build_arrival_node(delivery_rows)

    @classmethod
    def _build_inbound_node(
        cls, inbound_rows: list[dict], delivery_rows: list[dict]
    ) -> PurchaseWorkbenchOverviewNodeModel:
        return PurchaseWorkbenchOverviewDisplayService._build_inbound_node(inbound_rows, delivery_rows)

    @classmethod
    def _build_exception_node(cls, exception_rows: list[dict]) -> PurchaseWorkbenchOverviewNodeModel:
        return PurchaseWorkbenchOverviewDisplayService._build_exception_node(exception_rows)

    @classmethod
    def _build_overview_history_item(
        cls,
        *,
        item_id: str,
        record_no: str,
        status_label: str,
        event_time,
        summary: str | None,
        path: str,
        query: dict[str, str] | None = None,
    ) -> PurchaseWorkbenchHistoryItemModel:
        return PurchaseWorkbenchOverviewDisplayService._build_overview_history_item(
            item_id=item_id,
            record_no=record_no,
            status_label=status_label,
            event_time=event_time,
            summary=summary,
            path=path,
            query=query,
        )

    @classmethod
    async def list_mold_overview_rows_services(
        cls, db: AsyncSession, *, workbench_service=None
    ) -> list[PurchaseWorkbenchOverviewRowModel]:
        service = cls._workbench_service(workbench_service)
        detail_rows = await service._load_request_detail_rows(db)
        ordered_quantity_map = await service._load_ordered_quantity_map(
            db,
            [int(row.get('detail_id')) for row in detail_rows if row.get('detail_id') is not None],
        )
        request_rows = service._decorate_request_rows(detail_rows, ordered_quantity_map)
        order_rows = await service._load_order_overview_rows(db)
        delivery_rows = await service._load_delivery_overview_rows(db)
        inbound_rows = await service._load_inbound_overview_rows(db)
        exception_rows = await service._load_exception_overview_rows(db)

        mold_ids = sorted(
            {
                int(item)
                for item in [
                    *[row.get('mold_id') for row in request_rows],
                    *[row.get('mold_id') for row in order_rows],
                    *[row.get('mold_id') for row in delivery_rows],
                    *[row.get('mold_id') for row in inbound_rows],
                    *[row.get('mold_id') for row in exception_rows],
                ]
                if item is not None
            }
        )
        mold_meta_rows = await service._load_mold_overview_rows(db, mold_ids)
        mold_meta_map = {int(row['mold_id']): row for row in mold_meta_rows if row.get('mold_id') is not None}

        result: list[PurchaseWorkbenchOverviewRowModel] = []
        for mold_id in mold_ids:
            mold_request_rows = [row for row in request_rows if int(row.get('mold_id') or 0) == mold_id]
            mold_order_rows = [row for row in order_rows if int(row.get('mold_id') or 0) == mold_id]
            mold_delivery_rows = [row for row in delivery_rows if int(row.get('mold_id') or 0) == mold_id]
            mold_inbound_rows = [row for row in inbound_rows if int(row.get('mold_id') or 0) == mold_id]
            mold_exception_rows = [row for row in exception_rows if int(row.get('mold_id') or 0) == mold_id]
            mold_meta = mold_meta_map.get(mold_id, {})
            mold_no = (
                cls._clean_text(mold_meta.get('mold_no'))
                or next((cls._clean_text(row.get('mold_no')) for row in mold_request_rows if cls._clean_text(row.get('mold_no'))), None)
                or next((cls._clean_text(row.get('mold_no')) for row in mold_order_rows if cls._clean_text(row.get('mold_no'))), None)
                or f'模具#{mold_id}'
            )
            project_no = cls._clean_text(mold_meta.get('project_no')) or next(
                (cls._clean_text(row.get('project_no')) for row in mold_order_rows if cls._clean_text(row.get('project_no'))),
                None,
            )
            contract_no = next(
                (cls._clean_text(row.get('contract_no')) for row in mold_order_rows if cls._clean_text(row.get('contract_no'))),
                None,
            )
            nodes = [
                cls._build_request_node(mold_request_rows),
                cls._build_split_node(mold_request_rows, mold_order_rows, workbench_service=service),
                cls._build_decision_node(mold_request_rows),
                cls._build_pricing_node(mold_request_rows),
                cls._build_order_node(mold_order_rows),
                cls._build_delivery_node(mold_delivery_rows, mold_order_rows),
                cls._build_arrival_node(mold_delivery_rows),
                cls._build_inbound_node(mold_inbound_rows, mold_delivery_rows),
                cls._build_exception_node(mold_exception_rows),
            ]
            result.append(
                PurchaseWorkbenchOverviewRowModel(
                    moldId=mold_id,
                    moldNo=mold_no,
                    projectNo=project_no,
                    contractNo=contract_no,
                    nodes=nodes,
                )
            )
        return result

    @classmethod
    async def get_mold_node_history_services(
        cls, db: AsyncSession, *, mold_id: int, node_code: str, workbench_service=None
    ) -> PurchaseWorkbenchNodeHistoryModel:
        service = cls._workbench_service(workbench_service)
        if node_code not in cls.OVERVIEW_NODE_TITLES:
            raise ValueError(f'不支持的节点: {node_code}')

        if node_code == 'order':
            order_rows = [row for row in await service._load_order_overview_rows(db) if int(row.get('mold_id') or 0) == mold_id]
            node = cls._build_order_node(order_rows)
            mold_no = next((row.get('mold_no') for row in order_rows if row.get('mold_no')), None)
            items = [
                cls._build_overview_history_item(
                    item_id=f"order-{row.get('order_id')}",
                    record_no=row.get('order_no') or f"采购单#{row.get('order_id')}",
                    status_label=cls._order_status_label(row.get('status'))[0],
                    event_time=row.get('created_at') or row.get('expected_date'),
                    summary='采购订单历史',
                    path='/purchase/order',
                    query={'orderNo': str(row.get('order_no') or '')},
                )
                for row in order_rows
            ]
            return PurchaseWorkbenchNodeHistoryModel(
                moldId=mold_id,
                moldNo=mold_no,
                nodeCode=node_code,
                nodeTitle=cls.OVERVIEW_NODE_TITLES[node_code],
                currentStatusLabel=node.statusLabel,
                historyCount=len(items),
                items=items,
            )

        detail_rows = await service._load_request_detail_rows(db)
        ordered_quantity_map = await service._load_ordered_quantity_map(
            db,
            [int(row.get('detail_id')) for row in detail_rows if row.get('detail_id') is not None],
        )
        request_rows = [
            row for row in service._decorate_request_rows(detail_rows, ordered_quantity_map) if int(row.get('mold_id') or 0) == mold_id
        ]
        mold_no = next((row.get('mold_no') for row in request_rows if row.get('mold_no')), None)

        if node_code == 'request':
            request_map = {}
            for row in request_rows:
                request_map.setdefault(int(row['request_id']), []).append(row)
            items = []
            for request_id, rows in request_map.items():
                status_label = cls._request_status_label(rows[0].get('request_status'))[0]
                items.append(
                    cls._build_overview_history_item(
                        item_id=f"request-{request_id}",
                        record_no=rows[0].get('request_no') or f"申请#{request_id}",
                        status_label=status_label,
                        event_time=rows[0].get('approval_time') or rows[0].get('expected_date'),
                        summary=f"明细 {len(rows)} 条",
                        path='/purchase/request',
                        query={'autoOpen': '1', 'requestId': str(request_id)},
                    )
                )
            node = cls._build_request_node(request_rows)
        elif node_code == 'split':
            order_rows = [row for row in await service._load_order_overview_rows(db) if int(row.get('mold_id') or 0) == mold_id]
            request_map = {}
            for row in request_rows:
                if service._is_split_candidate(row):
                    request_map.setdefault(int(row['request_id']), []).append(row)
            items = []
            for request_id, rows in request_map.items():
                items.append(
                    cls._build_overview_history_item(
                        item_id=f"split-{request_id}",
                        record_no=rows[0].get('request_no') or f"申请#{request_id}",
                        status_label='待拆单',
                        event_time=rows[0].get('expected_date'),
                        summary=f"待拆明细 {len(rows)} 条",
                        path='/purchase/split-workbench/index',
                        query={'requestId': str(request_id)},
                    )
                )
            node = cls._build_split_node(request_rows, order_rows, workbench_service=service)
        elif node_code == 'decision':
            items = [
                cls._build_overview_history_item(
                    item_id=f"decision-{row.get('detail_id')}",
                    record_no=row.get('request_no') or f"明细#{row.get('detail_id')}",
                    status_label=(
                        '已确认'
                        if int(row.get('supplier_confirmed_flag') or 0) == PurchaseStatusRegistry.SUPPLIER_CONFIRM_STATUS_ACCEPTED
                        else '待决策'
                    ),
                    event_time=row.get('approval_time') or row.get('expected_date'),
                    summary=row.get('material_name') or row.get('material_no'),
                    path='/purchase/request',
                    query={'autoOpenDecision': '1', 'requestId': str(row.get('request_id') or '')},
                )
                for row in request_rows
            ]
            node = cls._build_decision_node(request_rows)
        elif node_code == 'pricing':
            items = [
                cls._build_overview_history_item(
                    item_id=f"pricing-{row.get('detail_id')}",
                    record_no=row.get('request_no') or f"明细#{row.get('detail_id')}",
                    status_label='已确认' if cls._clean_text(row.get('final_price_source')) else '待定价',
                    event_time=row.get('approval_time') or row.get('expected_date'),
                    summary=row.get('material_name') or row.get('material_no'),
                    path='/purchase/request',
                    query={'focus': 'pricing', 'requestId': str(row.get('request_id') or '')},
                )
                for row in request_rows
                if int(row.get('supplier_confirmed_flag') or 0) == PurchaseStatusRegistry.SUPPLIER_CONFIRM_STATUS_ACCEPTED
            ]
            node = cls._build_pricing_node(request_rows)
        elif node_code == 'delivery':
            order_rows = [row for row in await service._load_order_overview_rows(db) if int(row.get('mold_id') or 0) == mold_id]
            delivery_rows = [row for row in await service._load_delivery_overview_rows(db) if int(row.get('mold_id') or 0) == mold_id]
            items = [
                cls._build_overview_history_item(
                    item_id=f"delivery-{row.get('delivery_id')}",
                    record_no=row.get('delivery_no') or f"发货#{row.get('delivery_id')}",
                    status_label=cls._delivery_status_label(str(row.get('status') or ''))[0],
                    event_time=row.get('delivery_time') or row.get('created_at'),
                    summary=row.get('purchase_order_no'),
                    path='/purchase/arrival-confirm',
                    query={'focus': 'arrival', 'deliveryNo': str(row.get('delivery_no') or '')},
                )
                for row in delivery_rows
            ]
            node = cls._build_delivery_node(delivery_rows, order_rows)
            mold_no = mold_no or next((row.get('mold_no') for row in delivery_rows if row.get('mold_no')), None)
        elif node_code == 'arrival':
            delivery_rows = [row for row in await service._load_delivery_overview_rows(db) if int(row.get('mold_id') or 0) == mold_id]
            items = [
                cls._build_overview_history_item(
                    item_id=f"arrival-{row.get('delivery_id')}",
                    record_no=row.get('delivery_no') or f"到货#{row.get('delivery_id')}",
                    status_label=cls._delivery_status_label(row.get('status'))[0],
                    event_time=row.get('expected_arrival_time') or row.get('delivery_time') or row.get('created_at'),
                    summary=row.get('purchase_order_no'),
                    path='/purchase/arrival-confirm',
                    query={'focus': 'arrival', 'deliveryNo': str(row.get('delivery_no') or '')},
                )
                for row in delivery_rows
            ]
            node = cls._build_arrival_node(delivery_rows)
            mold_no = mold_no or next((row.get('mold_no') for row in delivery_rows if row.get('mold_no')), None)
        elif node_code == 'inbound':
            delivery_rows = [row for row in await service._load_delivery_overview_rows(db) if int(row.get('mold_id') or 0) == mold_id]
            inbound_rows = [row for row in await service._load_inbound_overview_rows(db) if int(row.get('mold_id') or 0) == mold_id]
            items = [
                cls._build_overview_history_item(
                    item_id=f"inbound-{row.get('inbound_id')}",
                    record_no=row.get('inbound_no') or f"入库#{row.get('inbound_id')}",
                    status_label=cls._inbound_status_label(row.get('status'))[0],
                    event_time=row.get('inbound_date') or row.get('created_at'),
                    summary=row.get('order_no'),
                    path='/warehouse/inbound',
                    query={'autoOpen': '1', 'inboundId': str(row.get('inbound_id') or '')},
                )
                for row in inbound_rows
            ]
            node = cls._build_inbound_node(inbound_rows, delivery_rows)
            mold_no = mold_no or next((row.get('mold_no') for row in inbound_rows if row.get('mold_no')), None)
        elif node_code == 'exception':
            exception_rows = [row for row in await service._load_exception_overview_rows(db) if int(row.get('mold_id') or 0) == mold_id]
            items = [
                cls._build_overview_history_item(
                    item_id=f"exception-{row.get('exception_id')}",
                    record_no=row.get('purchase_order_no') or f"异常#{row.get('exception_id')}",
                    status_label='已关闭' if str(row.get('process_status') or '') == 'closed' else '异常处理中',
                    event_time=row.get('created_at'),
                    summary=row.get('material_name'),
                    path='/purchase/supplierDeliveryException',
                    query={'focus': 'exception', 'purchaseOrderNo': str(row.get('purchase_order_no') or '')},
                )
                for row in exception_rows
            ]
            node = cls._build_exception_node(exception_rows)
            mold_no = mold_no or next((row.get('mold_no') for row in exception_rows if row.get('mold_no')), None)
        else:
            items = []
            node = cls._build_overview_node(node_code, '未开始', 'info', 0)

        return PurchaseWorkbenchNodeHistoryModel(
            moldId=mold_id,
            moldNo=mold_no,
            nodeCode=node_code,
            nodeTitle=cls.OVERVIEW_NODE_TITLES[node_code],
            currentStatusLabel=node.statusLabel,
            historyCount=len(items),
            items=items,
        )
