from datetime import datetime

from sqlalchemy import BigInteger, Boolean, Column, DateTime, Numeric, SmallInteger, String, Text
from sqlalchemy.dialects.postgresql import JSONB

from config.database import Base


class PurchaseRequestSplitGroup(Base):
    __tablename__ = 'purchase_request_split_group'
    __table_args__ = {'comment': '采购申请拆单分组表'}

    id = Column(BigInteger, primary_key=True, autoincrement=True, nullable=False, comment='Primary key')
    group_no = Column(String(40), nullable=False, comment='Split group no')
    request_id = Column(BigInteger, nullable=False, comment='Purchase request ID')
    request_no = Column(String(100), nullable=True, comment='Purchase request no')
    group_status = Column(String(30), nullable=False, default='pending_supplier_confirm', comment='Group status')
    group_uid = Column(String(100), nullable=True, comment='Stable split group uid')
    group_name = Column(String(200), nullable=True, comment='Split group name')
    biz_type = Column(String(50), nullable=True, comment='Business type')
    category_name = Column(String(200), nullable=True, comment='Rule category name')
    match_rule_ids = Column(JSONB, nullable=True, default=list, comment='Matched rule IDs')
    split_status = Column(String(50), nullable=True, default='grouped', comment='ProcureCrab split status')
    current_stage_code = Column(String(32), nullable=True, comment='Unified current stage code')
    stage_snapshot = Column(JSONB, nullable=True, comment='Unified stage snapshot')
    abnormal_flag = Column(Boolean, nullable=True, default=False, comment='Whether abnormal')
    abnormal_reason = Column(String(100), nullable=True, comment='Abnormal reason')
    abnormal_note = Column(Text, nullable=True, comment='Abnormal note')
    frozen_flag = Column(Boolean, nullable=True, default=False, comment='Frozen after execution starts')
    supplier_id = Column(BigInteger, nullable=True, comment='Supplier ID')
    supplier_name = Column(String(200), nullable=True, comment='Supplier name')
    mold_id = Column(BigInteger, nullable=True, comment='Mold ID')
    mold_no = Column(String(100), nullable=True, comment='Mold no')
    receive_mode = Column(String(50), nullable=True, default='company_warehouse', comment='Receive mode')
    receive_site_id = Column(BigInteger, nullable=True, comment='Receive site ID')
    receive_site_name = Column(String(200), nullable=True, comment='Receive site name snapshot')
    receive_site_type = Column(String(50), nullable=True, comment='Receive site type snapshot')
    receive_address_snapshot = Column(String(500), nullable=True, comment='Receive address snapshot')
    detail_count = Column(BigInteger, nullable=True, default=0, comment='Detail count')
    total_quantity = Column(Numeric(18, 3), nullable=True, default=0, comment='Total quantity')
    total_amount = Column(Numeric(18, 2), nullable=True, default=0, comment='Total amount')
    delivery_region = Column(String(100), nullable=True, comment='Delivery region')
    delivery_date = Column(DateTime, nullable=True, comment='Delivery date')
    pricing_mode = Column(String(50), nullable=True, comment='Pricing mode')
    suggested_price = Column(Numeric(18, 2), nullable=True, comment='Suggested price')
    final_confirmed_price = Column(Numeric(18, 2), nullable=True, comment='Final confirmed price')
    pricing_remark = Column(String(500), nullable=True, comment='Pricing remark')
    decision_confirmed_by = Column(BigInteger, nullable=True, comment='Decision confirmed by')
    decision_confirmed_at = Column(DateTime, nullable=True, comment='Decision confirmed at')
    decision_version = Column(String(50), nullable=True, default='phase4_v1', comment='Decision version')
    source_group_id = Column(BigInteger, nullable=True, comment='Source split group ID for transfer')
    source_order_id = Column(BigInteger, nullable=True, comment='Source purchase order ID for transfer')
    source_order_no = Column(String(100), nullable=True, comment='Source purchase order no for transfer')
    transfer_from_supplier_id = Column(BigInteger, nullable=True, comment='Rejected supplier ID')
    transfer_from_supplier_name = Column(String(200), nullable=True, comment='Rejected supplier name')
    transfer_reason = Column(String(500), nullable=True, comment='Transfer reason')
    order_id = Column(BigInteger, nullable=True, comment='Generated purchase order ID')
    order_no = Column(String(100), nullable=True, comment='Generated purchase order no')
    created_by = Column(BigInteger, nullable=True, comment='Created by')
    created_at = Column(DateTime, nullable=True, default=datetime.now, comment='Created at')
    updated_by = Column(BigInteger, nullable=True, comment='Updated by')
    updated_at = Column(DateTime, nullable=True, default=datetime.now, onupdate=datetime.now, comment='Updated at')
    is_deleted = Column(SmallInteger, nullable=True, default=0, comment='Is deleted')


class PurchaseRequestSplitGroupDetail(Base):
    __tablename__ = 'purchase_request_split_group_detail'
    __table_args__ = {'comment': '采购申请拆单分组明细表'}

    id = Column(BigInteger, primary_key=True, autoincrement=True, nullable=False, comment='Primary key')
    group_id = Column(BigInteger, nullable=False, comment='Split group ID')
    request_detail_id = Column(BigInteger, nullable=False, comment='Purchase request detail ID')
    group_quantity = Column(Numeric(18, 3), nullable=True, default=0, comment='Grouped quantity')
    sorted_no = Column(BigInteger, nullable=True, default=0, comment='Sorted no')
    snapshot_supplier_id = Column(BigInteger, nullable=True, comment='Snapshot supplier ID')
    snapshot_supplier_name = Column(String(200), nullable=True, comment='Snapshot supplier name')
    snapshot_receive_mode = Column(String(50), nullable=True, comment='Snapshot receive mode')
    material_no = Column(String(100), nullable=True, comment='Material no')
    material_name = Column(String(200), nullable=True, comment='Material name')
    specification = Column(String(500), nullable=True, comment='Specification')
    material_mark = Column(String(200), nullable=True, comment='Material mark snapshot')
    match_keyword = Column(String(200), nullable=True, comment='Matched keyword snapshot')
    match_rule_id = Column(BigInteger, nullable=True, comment='Matched rule ID')
    match_reason = Column(Text, nullable=True, comment='Match reason snapshot')
    part_name = Column(String(200), nullable=True, comment='Part name')
    unit_price = Column(Numeric(18, 4), nullable=True, comment='Snapshot unit price')
    total_price = Column(Numeric(18, 2), nullable=True, comment='Snapshot total price')
    steel_base_unit_price = Column(Numeric(18, 4), nullable=True, comment='Steel base unit price snapshot')
    steel_long_fee_rule_id = Column(BigInteger, nullable=True, comment='Steel long fee rule id snapshot')
    steel_long_fee_price = Column(Numeric(18, 4), nullable=True, comment='Steel long fee price snapshot')
    created_at = Column(DateTime, nullable=True, default=datetime.now, comment='Created at')
