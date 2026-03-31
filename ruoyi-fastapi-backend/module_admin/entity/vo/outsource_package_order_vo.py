from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


class OutsourcePackageOrderModel(BaseModel):
    """
    外部整套承接记录模型。
    """

    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True, populate_by_name=True)

    id: int | None = Field(default=None, description='主键')
    package_no: str | None = Field(default=None, description='承接单号')
    package_name: str | None = Field(default=None, description='承接名称')
    project_id: int | None = Field(default=None, description='项目ID')
    project_no: str | None = Field(default=None, description='项目编号')
    project_name: str | None = Field(default=None, description='项目名称')
    is_outsource_snapshot: int | None = Field(default=None, description='项目是否委外快照')
    outsource_type_snapshot: Literal['normal', 'package'] | None = Field(default=None, description='项目委外类型快照')
    contract_id: int | None = Field(default=None, description='采购合同ID')
    contract_no: str | None = Field(default=None, description='采购合同编号')
    supplier_id: int | None = Field(default=None, description='供应商ID')
    supplier_name: str | None = Field(default=None, description='供应商名称')
    responsible_user_id: int | None = Field(default=None, description='责任人ID')
    responsible_user_name: str | None = Field(default=None, description='责任人姓名')
    status: int | None = Field(default=1, description='状态')
    current_node: str | None = Field(default='init', description='当前节点')
    remark: str | None = Field(default=None, description='备注')
    created_by: int | None = Field(default=None, description='创建人')
    created_at: datetime | None = Field(default=None, description='创建时间')
    updated_by: int | None = Field(default=None, description='更新人')
    updated_at: datetime | None = Field(default=None, description='更新时间')
