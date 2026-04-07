from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


class MobileMaterialOptionQueryModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    q: str | None = Field(default=None, description='搜索关键字')
    limit: int = Field(default=20, description='返回条数')


class MobileBatchOptionQueryModel(MobileMaterialOptionQueryModel):
    warehouse: str | None = Field(default=None, description='仓库名称')
    material_id: int | None = Field(default=None, description='物料ID')


class MobileRecentRecordQueryModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    limit: int = Field(default=10, description='最近单据条数')


class MobileMaterialInboundDetailSaveModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    material_id: int = Field(description='物料ID')
    inbound_quantity: float = Field(description='入库数量')
    unit_price: float | None = Field(default=None, description='单价')
    remark: str | None = Field(default=None, description='备注')


class MobileMaterialInboundSaveModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    warehouse: str = Field(description='入库仓库')
    inbound_date: str | None = Field(default=None, description='入库日期')
    partner_name: str | None = Field(default=None, description='供应商名称')
    remark: str | None = Field(default=None, description='备注')
    detail_list: list[MobileMaterialInboundDetailSaveModel] = Field(default_factory=list, description='入库明细')


class MobileMaterialOutboundDetailSaveModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    batch_id: int = Field(description='批次ID')
    outbound_quantity: float = Field(description='出库数量')
    remark: str | None = Field(default=None, description='备注')


class MobileMaterialOutboundSaveModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    warehouse: str = Field(description='出库仓库')
    outbound_date: str | None = Field(default=None, description='出库日期')
    purpose: str | None = Field(default=None, description='出库用途')
    remark: str | None = Field(default=None, description='备注')
    detail_list: list[MobileMaterialOutboundDetailSaveModel] = Field(default_factory=list, description='出库明细')
