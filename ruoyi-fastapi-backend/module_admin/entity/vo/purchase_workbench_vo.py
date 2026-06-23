from datetime import datetime

from pydantic import BaseModel, Field


class PurchaseWorkbenchMetricModel(BaseModel):
    code: str = Field(description='Metric code')
    title: str = Field(description='Metric title')
    count: int = Field(default=0, description='Metric count')
    description: str | None = Field(default=None, description='Metric description')
    path: str | None = Field(default=None, description='Target path')
    query: dict[str, str] | None = Field(default=None, description='Target query')


class PurchaseWorkbenchTodoItemModel(BaseModel):
    id: str = Field(description='Todo item id')
    title: str = Field(description='Todo item title')
    subtitle: str | None = Field(default=None, description='Todo item subtitle')
    badge: str | None = Field(default=None, description='Badge text')
    path: str | None = Field(default=None, description='Target path')
    query: dict[str, str] | None = Field(default=None, description='Target query')
    action_label: str | None = Field(default='去处理', description='Action label')


class PurchaseWorkbenchSummaryModel(BaseModel):
    generatedAt: datetime = Field(description='Generated at')
    metrics: list[PurchaseWorkbenchMetricModel] = Field(default_factory=list, description='Summary metrics')
    decisionItems: list[PurchaseWorkbenchTodoItemModel] = Field(default_factory=list, description='Pending decision items')
    splitItems: list[PurchaseWorkbenchTodoItemModel] = Field(default_factory=list, description='Pending split items')
    pricingItems: list[PurchaseWorkbenchTodoItemModel] = Field(default_factory=list, description='Pending pricing items')
    arrivalItems: list[PurchaseWorkbenchTodoItemModel] = Field(default_factory=list, description='Pending arrival items')
    exceptionItems: list[PurchaseWorkbenchTodoItemModel] = Field(default_factory=list, description='Open exception items')
    enhancementItems: list[PurchaseWorkbenchTodoItemModel] = Field(default_factory=list, description='Open phase4 enhancement items')


class PurchaseWorkbenchSplitDetailItemModel(BaseModel):
    requestDetailId: int = Field(description='Purchase request detail id')
    requestId: int = Field(description='Purchase request id')
    requestNo: str | None = Field(default=None, description='Purchase request no')
    materialNo: str | None = Field(default=None, description='Material no')
    materialName: str | None = Field(default=None, description='Material name')
    specification: str | None = Field(default=None, description='Specification')
    supplierId: int | None = Field(default=None, description='Final supplier id')
    supplierName: str | None = Field(default=None, description='Final supplier name')
    candidateSupplierSummary: str | None = Field(default=None, description='Candidate supplier summary')
    moldId: int | None = Field(default=None, description='Mold id')
    moldNo: str | None = Field(default=None, description='Mold no')
    bizType: str | None = Field(default=None, description='Business type')
    priceStatus: str | None = Field(default=None, description='Price status')
    priceStatusLabel: str | None = Field(default=None, description='Price status label')
    processType: str | None = Field(default=None, description='Process type')
    processTypeLabel: str | None = Field(default=None, description='Process type label')
    receiveMode: str = Field(default='company_warehouse', description='Receive mode')
    quantity: float = Field(default=0, description='Requested quantity')
    orderedQuantity: float = Field(default=0, description='Ordered quantity')
    remainingQuantity: float = Field(default=0, description='Remaining quantity')
    weight: float = Field(default=0, description='Weight')
    unitPrice: float | None = Field(default=None, description='Unit price')
    totalAmount: float = Field(default=0, description='Total amount')
    drawingStatus: str | None = Field(default=None, description='Drawing status')
    drawingStatusLabel: str | None = Field(default=None, description='Drawing status label')
    drawingSource: str | None = Field(default=None, description='Drawing source')
    drawingPreviewUrl: str | None = Field(default=None, description='Drawing preview url')
    drawingDownloadUrl: str | None = Field(default=None, description='Drawing download url')
    drawingFileName: str | None = Field(default=None, description='Drawing file name')


class PurchaseWorkbenchCandidateSupplierModel(BaseModel):
    supplierId: int | None = Field(default=None, description='Supplier id')
    supplierName: str | None = Field(default=None, description='Supplier name')
    rankNo: int | None = Field(default=None, description='Rank number')
    sourceType: str | None = Field(default=None, description='Candidate source type')
    matchRuleId: int | None = Field(default=None, description='Matched rule id')
    matchReason: str | None = Field(default=None, description='Match reason')
    supplierPriorityNo: int | None = Field(default=None, description='Supplier priority number')
    rankingReason: str | None = Field(default=None, description='Ranking reason')


class PurchaseWorkbenchSplitGroupModel(BaseModel):
    groupKey: str = Field(description='Existing group key')
    supplierId: int | None = Field(default=None, description='Supplier id')
    supplierName: str | None = Field(default=None, description='Supplier name')
    candidateSupplierSummary: str | None = Field(default=None, description='Candidate supplier summary')
    candidateSuppliers: list[PurchaseWorkbenchCandidateSupplierModel] = Field(
        default_factory=list,
        description='System generated candidate suppliers',
    )
    moldId: int | None = Field(default=None, description='Mold id')
    moldNo: str | None = Field(default=None, description='Mold no')
    bizType: str | None = Field(default=None, description='Business type')
    categoryName: str | None = Field(default=None, description='Rule category name')
    splitStatus: str | None = Field(default=None, description='Split status')
    splitStatusLabel: str | None = Field(default=None, description='Split status label')
    groupStatus: str | None = Field(default=None, description='Group status')
    priceStatus: str | None = Field(default=None, description='Price status')
    priceStatusLabel: str | None = Field(default=None, description='Price status label')
    processType: str | None = Field(default=None, description='Process type')
    processTypeLabel: str | None = Field(default=None, description='Process type label')
    actionType: str | None = Field(default=None, description='Primary action type')
    actionLabel: str | None = Field(default=None, description='Primary action label')
    receiveMode: str = Field(default='company_warehouse', description='Receive mode')
    receiveSiteId: int | None = Field(default=None, description='Receive site id')
    receiveSiteName: str | None = Field(default=None, description='Receive site name')
    receiveSiteType: str | None = Field(default=None, description='Receive site type')
    receiveAddressSnapshot: str | None = Field(default=None, description='Receive address snapshot')
    detailCount: int = Field(default=0, description='Detail count')
    totalQuantity: float = Field(default=0, description='Total quantity')
    totalAmount: float = Field(default=0, description='Total amount')
    detailIds: list[int] = Field(default_factory=list, description='Detail ids')


class PurchaseWorkbenchSplitDetailModel(BaseModel):
    requestId: int = Field(description='Purchase request id')
    requestNo: str | None = Field(default=None, description='Purchase request no')
    pendingDetails: list[PurchaseWorkbenchSplitDetailItemModel] = Field(default_factory=list)
    groups: list[PurchaseWorkbenchSplitGroupModel] = Field(default_factory=list)


class PurchaseWorkbenchGroupAssignmentModel(BaseModel):
    requestDetailId: int = Field(description='Moved purchase request detail id')
    targetGroupKey: str = Field(description='Existing target group key')
    receiveSiteId: int | None = Field(default=None, description='Receive site id')
    receiveSiteName: str | None = Field(default=None, description='Receive site name')
    receiveSiteType: str | None = Field(default=None, description='Receive site type')
    receiveAddressSnapshot: str | None = Field(default=None, description='Receive address snapshot')


class PurchaseWorkbenchSplitConfirmModel(BaseModel):
    requestId: int = Field(description='Purchase request id')
    assignments: list[PurchaseWorkbenchGroupAssignmentModel] = Field(default_factory=list)
    autoRoute: bool = Field(default=True, description='Whether to auto route groups after split confirmation')


class PurchaseWorkbenchSplitRowModel(BaseModel):
    requestId: int = Field(description='Purchase request id')
    requestNo: str | None = Field(default=None, description='Purchase request no')
    moldNo: str | None = Field(default=None, description='Primary mold no')
    expectedDate: datetime | None = Field(default=None, description='Expected arrival date')
    quantity: float = Field(default=0, description='Pending split quantity')
    pendingDetailCount: int = Field(default=0, description='Pending detail count')
    supplierSummary: str | None = Field(default=None, description='Supplier summary')
    splitStatusLabel: str = Field(default='待拆单', description='Split status label')
    priceSummary: str | None = Field(default=None, description='Price summary')
    processSummary: str | None = Field(default=None, description='Process summary')
    actionType: str | None = Field(default=None, description='Primary action type')
    actionLabel: str | None = Field(default=None, description='Primary action label')


class PurchaseWorkbenchOverviewNodeModel(BaseModel):
    code: str = Field(description='Node code')
    title: str = Field(description='Node title')
    statusLabel: str = Field(description='Current status label')
    statusType: str = Field(default='info', description='Element Plus tag/button type')
    historyCount: int = Field(default=0, description='History count')


class PurchaseWorkbenchOverviewRowModel(BaseModel):
    moldId: int = Field(description='Mold id')
    moldNo: str = Field(description='Mold no')
    projectNo: str | None = Field(default=None, description='Project no')
    contractNo: str | None = Field(default=None, description='Contract no')
    nodes: list[PurchaseWorkbenchOverviewNodeModel] = Field(default_factory=list)


class PurchaseWorkbenchHistoryItemModel(BaseModel):
    id: str = Field(description='History item id')
    recordNo: str = Field(description='Business record no')
    statusLabel: str = Field(description='Status label')
    eventTime: datetime | None = Field(default=None, description='Event time')
    summary: str | None = Field(default=None, description='Summary text')
    path: str | None = Field(default=None, description='Target path')
    query: dict[str, str] | None = Field(default=None, description='Target query')


class PurchaseWorkbenchNodeHistoryModel(BaseModel):
    moldId: int = Field(description='Mold id')
    moldNo: str | None = Field(default=None, description='Mold no')
    nodeCode: str = Field(description='Node code')
    nodeTitle: str = Field(description='Node title')
    currentStatusLabel: str = Field(description='Current status label')
    historyCount: int = Field(default=0, description='History count')
    items: list[PurchaseWorkbenchHistoryItemModel] = Field(default_factory=list)
