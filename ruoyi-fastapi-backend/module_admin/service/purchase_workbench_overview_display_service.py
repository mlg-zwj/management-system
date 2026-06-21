from module_admin.entity.vo.purchase_workbench_vo import (
    PurchaseWorkbenchHistoryItemModel,
    PurchaseWorkbenchOverviewNodeModel,
)
from module_admin.service.purchase_status_registry import PurchaseStatusRegistry


class PurchaseWorkbenchOverviewDisplayService:
    """采购工作台概览节点和历史项展示组装。"""

    OVERVIEW_NODE_TITLES = {
        'request': '采购申请',
        'split': '拆单分组',
        'decision': '采购决策',
        'pricing': '定价确认',
        'order': '采购订单',
        'delivery': '发货执行',
        'arrival': '到货确认',
        'inbound': '入库确认',
        'exception': '异常处理',
    }

    @staticmethod
    def _clean_text(value) -> str | None:
        text = str(value or '').strip()
        return text or None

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
        return PurchaseWorkbenchOverviewNodeModel(
            code=code,
            title=cls.OVERVIEW_NODE_TITLES[code],
            statusLabel=status_label,
            statusType=status_type,
            historyCount=int(history_count),
        )

    @staticmethod
    def _request_status_label(status: int | None) -> tuple[str, str]:
        normalized = int(status or 0)
        label = PurchaseStatusRegistry.label_request_status(normalized)
        mapping = {
            PurchaseStatusRegistry.REQUEST_STATUS_PENDING: 'warning',
            PurchaseStatusRegistry.REQUEST_STATUS_APPROVED: 'primary',
            PurchaseStatusRegistry.REQUEST_STATUS_PURCHASING: 'primary',
            PurchaseStatusRegistry.REQUEST_STATUS_FINISHED: 'success',
            PurchaseStatusRegistry.REQUEST_STATUS_CANCELLED: 'info',
        }
        return label, mapping.get(normalized, 'info')

    @staticmethod
    def _order_status_label(status: int | None) -> tuple[str, str]:
        normalized = int(status or 0)
        label = PurchaseStatusRegistry.label_order_status(normalized)
        mapping = {
            PurchaseStatusRegistry.ORDER_STATUS_PENDING: 'warning',
            PurchaseStatusRegistry.ORDER_STATUS_CONFIRMED: 'primary',
            PurchaseStatusRegistry.ORDER_STATUS_PARTIAL_INBOUND: 'primary',
            PurchaseStatusRegistry.ORDER_STATUS_FINISHED: 'success',
            PurchaseStatusRegistry.ORDER_STATUS_CANCELLED: 'info',
        }
        return label, mapping.get(normalized, 'info')

    @staticmethod
    def _delivery_status_label(status: str | None) -> tuple[str, str]:
        normalized = str(status or '').strip()
        label = PurchaseStatusRegistry.label_delivery_status(normalized)
        mapping = {
            PurchaseStatusRegistry.DELIVERY_STATUS_SHIPPING: 'warning',
            PurchaseStatusRegistry.DELIVERY_STATUS_PARTIAL_RECEIVED: 'primary',
            PurchaseStatusRegistry.DELIVERY_STATUS_RECEIVED: 'success',
            PurchaseStatusRegistry.DELIVERY_STATUS_CANCELLED: 'info',
        }
        return label, mapping.get(normalized, 'info')

    @staticmethod
    def _inbound_status_label(status: int | None) -> tuple[str, str]:
        normalized = int(status or 0)
        label = PurchaseStatusRegistry.label_inbound_status(normalized)
        mapping = {
            PurchaseStatusRegistry.INBOUND_STATUS_PENDING: 'warning',
            PurchaseStatusRegistry.INBOUND_STATUS_FINISHED: 'success',
            PurchaseStatusRegistry.INBOUND_STATUS_CANCELLED: 'info',
        }
        return label, mapping.get(normalized, 'info')

    @classmethod
    def _build_request_node(cls, rows: list[dict]) -> PurchaseWorkbenchOverviewNodeModel:
        request_rows = {int(row['request_id']): row for row in rows if row.get('request_id') is not None}
        if not request_rows:
            return cls._build_overview_node('request', '未开始', 'info', 0)
        statuses = [int(row.get('request_status') or 0) for row in request_rows.values()]
        if PurchaseStatusRegistry.REQUEST_STATUS_PENDING in statuses:
            label, type_ = ('待审批', 'warning')
        elif PurchaseStatusRegistry.REQUEST_STATUS_PURCHASING in statuses:
            label, type_ = ('采购中', 'primary')
        elif PurchaseStatusRegistry.REQUEST_STATUS_APPROVED in statuses:
            label, type_ = ('已审批', 'primary')
        elif all(status == PurchaseStatusRegistry.REQUEST_STATUS_FINISHED for status in statuses):
            label, type_ = ('已完成', 'success')
        else:
            label, type_ = (
                PurchaseStatusRegistry.label_request_status(PurchaseStatusRegistry.REQUEST_STATUS_CANCELLED),
                'info',
            )
        return cls._build_overview_node('request', label, type_, len(request_rows))

    @classmethod
    def _build_split_node(
        cls,
        request_rows: list[dict],
        order_rows: list[dict],
        *,
        workbench_service=None,
    ) -> PurchaseWorkbenchOverviewNodeModel:
        service = cls._workbench_service(workbench_service)
        request_count = len({int(row['request_id']) for row in request_rows if row.get('request_id') is not None})
        ready_rows = [
            row
            for row in request_rows
            if service._is_split_candidate(row)
        ]
        ready_request_count = len({int(row['request_id']) for row in ready_rows if row.get('request_id') is not None})
        order_count = len({int(row['order_id']) for row in order_rows if row.get('order_id') is not None})
        if request_count == 0:
            return cls._build_overview_node('split', '未开始', 'info', 0)
        if ready_request_count > 0 and order_count == 0:
            return cls._build_overview_node('split', '待拆单', 'warning', ready_request_count)
        if ready_request_count > 0 and order_count > 0:
            return cls._build_overview_node('split', '部分拆单', 'primary', max(order_count, ready_request_count))
        if order_count > 0:
            return cls._build_overview_node('split', '已拆单', 'success', order_count)
        return cls._build_overview_node('split', '未进入', 'info', request_count)

    @classmethod
    def _build_decision_node(cls, request_rows: list[dict]) -> PurchaseWorkbenchOverviewNodeModel:
        if not request_rows:
            return cls._build_overview_node('decision', '未开始', 'info', 0)
        total = len(request_rows)
        confirmed = len(
            [
                row
                for row in request_rows
                if int(row.get('supplier_confirmed_flag') or 0) == PurchaseStatusRegistry.SUPPLIER_CONFIRM_STATUS_ACCEPTED
            ]
        )
        if confirmed == 0:
            return cls._build_overview_node('decision', '待决策', 'warning', total)
        if confirmed < total:
            return cls._build_overview_node('decision', '部分确认', 'primary', total)
        return cls._build_overview_node('decision', '已确认', 'success', total)

    @classmethod
    def _build_pricing_node(cls, request_rows: list[dict]) -> PurchaseWorkbenchOverviewNodeModel:
        confirmed_rows = [
            row
            for row in request_rows
            if int(row.get('supplier_confirmed_flag') or 0) == PurchaseStatusRegistry.SUPPLIER_CONFIRM_STATUS_ACCEPTED
        ]
        if not confirmed_rows:
            return cls._build_overview_node('pricing', '未开始', 'info', 0)
        priced = len([row for row in confirmed_rows if cls._clean_text(row.get('final_price_source'))])
        if priced == 0:
            return cls._build_overview_node('pricing', '待定价', 'warning', len(confirmed_rows))
        if priced < len(confirmed_rows):
            return cls._build_overview_node('pricing', '部分确认', 'primary', len(confirmed_rows))
        return cls._build_overview_node('pricing', '已确认', 'success', len(confirmed_rows))

    @classmethod
    def _build_order_node(cls, order_rows: list[dict]) -> PurchaseWorkbenchOverviewNodeModel:
        if not order_rows:
            return cls._build_overview_node('order', '未生成', 'info', 0)
        statuses = {int(row.get('status') or 0) for row in order_rows}
        if statuses == {PurchaseStatusRegistry.ORDER_STATUS_FINISHED}:
            return cls._build_overview_node('order', '已完成', 'success', len(order_rows))
        if statuses == {PurchaseStatusRegistry.ORDER_STATUS_CANCELLED}:
            return cls._build_overview_node('order', '已取消', 'info', len(order_rows))
        if PurchaseStatusRegistry.ORDER_STATUS_PARTIAL_INBOUND in statuses:
            return cls._build_overview_node('order', '部分执行', 'primary', len(order_rows))
        return cls._build_overview_node('order', '已生成', 'primary', len(order_rows))

    @classmethod
    def _build_delivery_node(
        cls, delivery_rows: list[dict], order_rows: list[dict]
    ) -> PurchaseWorkbenchOverviewNodeModel:
        if not order_rows:
            return cls._build_overview_node('delivery', '未开始', 'info', 0)
        if not delivery_rows:
            return cls._build_overview_node('delivery', '未发货', 'warning', 0)
        order_count = len({int(row['order_id']) for row in order_rows if row.get('order_id') is not None})
        delivery_order_count = len({int(row['purchase_order_id']) for row in delivery_rows if row.get('purchase_order_id') is not None})
        if delivery_order_count < order_count:
            return cls._build_overview_node('delivery', '部分发货', 'primary', len(delivery_rows))
        return cls._build_overview_node('delivery', '已发货', 'success', len(delivery_rows))

    @classmethod
    def _build_arrival_node(cls, delivery_rows: list[dict]) -> PurchaseWorkbenchOverviewNodeModel:
        if not delivery_rows:
            return cls._build_overview_node('arrival', '未开始', 'info', 0)
        statuses = {str(row.get('status') or '') for row in delivery_rows}
        if statuses == {PurchaseStatusRegistry.DELIVERY_STATUS_RECEIVED}:
            return cls._build_overview_node('arrival', '已到货', 'success', len(delivery_rows))
        if PurchaseStatusRegistry.DELIVERY_STATUS_PARTIAL_RECEIVED in statuses:
            return cls._build_overview_node('arrival', '部分到货', 'primary', len(delivery_rows))
        return cls._build_overview_node('arrival', '待到货', 'warning', len(delivery_rows))

    @classmethod
    def _build_inbound_node(
        cls, inbound_rows: list[dict], delivery_rows: list[dict]
    ) -> PurchaseWorkbenchOverviewNodeModel:
        inbound_count = len({int(row['inbound_id']) for row in inbound_rows if row.get('inbound_id') is not None})
        if inbound_count == 0:
            if delivery_rows:
                return cls._build_overview_node('inbound', '未入库', 'warning', 0)
            return cls._build_overview_node('inbound', '未开始', 'info', 0)
        statuses = {int(row.get('status') or 0) for row in inbound_rows}
        if statuses == {PurchaseStatusRegistry.INBOUND_STATUS_FINISHED}:
            return cls._build_overview_node('inbound', '已入库', 'success', inbound_count)
        if 0 in statuses:
            return cls._build_overview_node('inbound', '待入库', 'warning', inbound_count)
        return cls._build_overview_node('inbound', '部分入库', 'primary', inbound_count)

    @classmethod
    def _build_exception_node(cls, exception_rows: list[dict]) -> PurchaseWorkbenchOverviewNodeModel:
        if not exception_rows:
            return cls._build_overview_node('exception', '正常', 'success', 0)
        open_count = len([row for row in exception_rows if str(row.get('process_status') or '') != 'closed'])
        if open_count > 0:
            return cls._build_overview_node('exception', '异常', 'danger', len(exception_rows))
        return cls._build_overview_node('exception', '已关闭', 'info', len(exception_rows))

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
        return PurchaseWorkbenchHistoryItemModel(
            id=item_id,
            recordNo=record_no,
            statusLabel=status_label,
            eventTime=event_time,
            summary=summary,
            path=path,
            query=query or {},
        )
