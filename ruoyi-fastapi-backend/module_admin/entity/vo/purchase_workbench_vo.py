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
