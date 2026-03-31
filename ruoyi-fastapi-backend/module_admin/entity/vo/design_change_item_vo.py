from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


class DesignChangeItemModel(BaseModel):
    """
    设变明细对应pydantic模型
    """
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True, populate_by_name=True)

    id: int | None = Field(default=None, description='主键')
    change_id: int | None = Field(default=None, description='设变申请ID')
    item_no: str | None = Field(default=None, description='明细编号')
    item_type: int | None = Field(default=None, description='变更类型：1-零件变更 2-工艺变更 3-材料变更 4-其他')
    part_id: int | None = Field(default=None, description='关联零件ID')
    part_no: str | None = Field(default=None, description='零件编号')
    part_name: str | None = Field(default=None, description='零件名称')
    process_id: int | None = Field(default=None, description='关联工艺ID')
    process_name: str | None = Field(default=None, description='工艺名称')
    operation_id: int | None = Field(default=None, description='关联工序ID')
    operation_no: str | None = Field(default=None, description='工序编号')
    operation_name: str | None = Field(default=None, description='工序名称')
    before_content: str | None = Field(default=None, description='变更前内容')
    after_content: str | None = Field(default=None, description='变更后内容')
    change_reason: str | None = Field(default=None, description='变更原因')
    estimated_cost: Decimal | None = Field(default=None, description='预估费用')
    estimated_hours: Decimal | None = Field(default=None, description='预估工时')
    actual_cost: Decimal | None = Field(default=None, description='实际费用')
    actual_hours: Decimal | None = Field(default=None, description='实际工时')
    status: int | None = Field(default=None, description='状态：1-待执行 2-执行中 3-已完成 4-已取消')
    executor_id: int | None = Field(default=None, description='执行人ID')
    executor_name: str | None = Field(default=None, description='执行人姓名')
    start_time: datetime | None = Field(default=None, description='开始时间')
    finish_time: datetime | None = Field(default=None, description='完成时间')
    remark: str | None = Field(default=None, description='备注')
    created_at: datetime | None = Field(default=None, description='创建时间')
    updated_at: datetime | None = Field(default=None, description='更新时间')
    created_by: int | None = Field(default=None, description='创建人ID')
    updated_by: int | None = Field(default=None, description='更新人ID')


class DesignChangeItemQueryModel(DesignChangeItemModel):
    """
    设变明细查询模型
    """
    pass


class DesignChangeItemPageQueryModel(DesignChangeItemQueryModel):
    """
    设变明细分页查询模型
    """
    page_num: int = Field(default=1, description='当前页码')
    page_size: int = Field(default=10, description='每页记录数')


class DeleteDesignChangeItemModel(BaseModel):
    """
    删除设变明细模型
    """
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)
    ids: str = Field(description='需要删除的设变明细ID列表')


class DesignChangeItemExecuteModel(BaseModel):
    """
    设变明细执行模型
    """
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)
    
    id: int = Field(description='设变明细ID')
    action: int = Field(description='操作类型：1-开始执行 2-完成执行')
    actual_cost: Decimal | None = Field(default=None, description='实际费用')
    actual_hours: Decimal | None = Field(default=None, description='实际工时')
    remark: str | None = Field(default=None, description='备注')


class DesignChangeItemBatchModel(BaseModel):
    """
    设变明细批量操作模型
    """
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)
    
    change_id: int = Field(description='设变申请ID')
    items: list[DesignChangeItemModel] = Field(default=[], description='设变明细列表')
