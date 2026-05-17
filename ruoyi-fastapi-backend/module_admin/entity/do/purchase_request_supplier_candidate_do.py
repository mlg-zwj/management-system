from datetime import datetime

from sqlalchemy import BigInteger, Column, Date, DateTime, Integer, Numeric, SmallInteger, String, Text
from sqlalchemy.dialects.postgresql import JSONB

from config.database import Base


class PurchaseRequestSupplierMatchRule(Base):
    __tablename__ = 'purchase_request_supplier_match_rule'
    __table_args__ = {'comment': 'Purchase request supplier match rule'}

    id = Column(BigInteger, primary_key=True, autoincrement=True, nullable=False, comment='Primary key')
    material_category = Column(String(50), nullable=True, comment='Material category')
    material_id = Column(BigInteger, nullable=True, comment='Material ID')
    supplier_id = Column(BigInteger, nullable=True, comment='Supplier ID')
    supplier_code = Column(String(50), nullable=True, comment='Supplier code')
    supplier_name = Column(String(200), nullable=True, comment='Supplier name')
    priority = Column(BigInteger, nullable=True, default=100, comment='Priority')
    keyword_text = Column(Text, nullable=True, comment='Keyword text')
    is_exact = Column(SmallInteger, nullable=True, default=0, comment='Is exact keyword match')
    start_date = Column(Date, nullable=True, comment='Rule start date')
    end_date = Column(Date, nullable=True, comment='Rule end date')
    force_split = Column(SmallInteger, nullable=True, default=0, comment='Force split flag')
    category_name = Column(String(200), nullable=True, comment='Formal category name')
    match_scope = Column(String(50), nullable=True, comment='Keyword match scope')
    group_prefix = Column(String(50), nullable=True, comment='Split group prefix')
    legacy_category_name = Column(String(200), nullable=True, comment='Legacy category name')
    source_system = Column(String(50), nullable=True, comment='Source system')
    source_rule_id = Column(BigInteger, nullable=True, comment='Source rule ID')
    status = Column(String(20), nullable=True, default='active', comment='Status')
    remark = Column(String(500), nullable=True, comment='Remark')
    created_by = Column(BigInteger, nullable=True, comment='Created by')
    created_at = Column(DateTime, nullable=True, default=datetime.now, comment='Created at')
    updated_by = Column(BigInteger, nullable=True, comment='Updated by')
    updated_at = Column(DateTime, nullable=True, onupdate=datetime.now, comment='Updated at')


class PurchaseRequestGroupSupplierCandidate(Base):
    __tablename__ = 'purchase_request_group_supplier_candidate'
    __table_args__ = {'comment': 'Purchase request group supplier candidate'}

    id = Column(BigInteger, primary_key=True, autoincrement=True, nullable=False, comment='Primary key')
    request_id = Column(BigInteger, nullable=False, comment='Purchase request ID')
    split_group_id = Column(BigInteger, nullable=False, comment='Split group ID')
    group_uid = Column(String(100), nullable=True, comment='Stable split group uid')
    biz_type = Column(String(50), nullable=True, comment='Business type')
    category_name = Column(String(200), nullable=True, comment='Rule category name')
    partner_id = Column(BigInteger, nullable=False, comment='Supplier ID')
    partner_name = Column(String(255), nullable=True, comment='Supplier name')
    rank_no = Column(Integer, nullable=True, default=0, comment='Rank number')
    match_score = Column(Numeric(12, 4), nullable=True, default=0, comment='Match score')
    price_score = Column(Numeric(12, 4), nullable=True, default=0, comment='Price score')
    delivery_score = Column(Numeric(12, 4), nullable=True, default=0, comment='Delivery score')
    quality_score = Column(Numeric(12, 4), nullable=True, default=0, comment='Quality score')
    cooperation_score = Column(Numeric(12, 4), nullable=True, default=0, comment='Cooperation score')
    total_score = Column(Numeric(12, 4), nullable=True, default=0, comment='Total score')
    price = Column(Numeric(18, 4), nullable=True, comment='Candidate price')
    status = Column(String(50), nullable=True, default='pending', comment='Candidate status')
    source_type = Column(String(50), nullable=True, comment='Source type')
    match_rule_id = Column(BigInteger, nullable=True, comment='Matched rule ID')
    match_reason = Column(Text, nullable=True, comment='Match reason')
    site_priority_level = Column(Integer, nullable=True, comment='Receive site priority level')
    site_priority_type = Column(String(50), nullable=True, comment='Receive site priority type')
    ranking_reason = Column(String(50), nullable=True, comment='Ranking reason')
    metadata_json = Column('metadata', JSONB, nullable=True, default=dict, comment='Metadata')
    created_by = Column(BigInteger, nullable=True, comment='Created by')
    updated_by = Column(BigInteger, nullable=True, comment='Updated by')
    created_at = Column(DateTime, nullable=True, default=datetime.now, comment='Created at')
    updated_at = Column(DateTime, nullable=True, default=datetime.now, onupdate=datetime.now, comment='Updated at')


class PurchaseRequestSupplierCandidate(Base):
    __tablename__ = 'purchase_request_supplier_candidate'
    __table_args__ = {'comment': 'Purchase request supplier candidate'}

    id = Column(BigInteger, primary_key=True, autoincrement=True, nullable=False, comment='Primary key')
    request_id = Column(BigInteger, nullable=True, comment='Purchase request ID')
    request_detail_id = Column(BigInteger, nullable=False, comment='Purchase request detail ID')
    material_id = Column(BigInteger, nullable=True, comment='Material ID')
    material_category = Column(String(50), nullable=True, comment='Material category')
    partner_id = Column(BigInteger, nullable=False, comment='Supplier ID')
    partner_name = Column(String(200), nullable=True, comment='Supplier name')
    match_score = Column(Numeric(10, 2), nullable=True, default=0, comment='Match score')
    price_score = Column(Numeric(10, 2), nullable=True, default=0, comment='Price score')
    delivery_score = Column(Numeric(10, 2), nullable=True, default=0, comment='Delivery score')
    quality_score = Column(Numeric(10, 2), nullable=True, default=0, comment='Quality score')
    cooperation_score = Column(Numeric(10, 2), nullable=True, default=0, comment='Cooperation score')
    manual_adjust_score = Column(Numeric(10, 2), nullable=True, default=0, comment='Manual adjust score')
    rank_score = Column(Numeric(10, 2), nullable=True, default=0, comment='Rank score')
    total_score = Column(Numeric(10, 2), nullable=True, default=0, comment='Total score')
    match_reason = Column(String(500), nullable=True, comment='Match reason')
    source_type = Column(String(50), nullable=True, comment='Source type')
    rank_no = Column(BigInteger, nullable=True, comment='Rank number')
    is_final = Column(SmallInteger, nullable=True, default=0, comment='Is final supplier')
    rule_version = Column(String(50), nullable=True, comment='Rule version')
    created_by = Column(BigInteger, nullable=True, comment='Created by')
    created_at = Column(DateTime, nullable=True, default=datetime.now, comment='Created at')
    updated_by = Column(BigInteger, nullable=True, comment='Updated by')
    updated_at = Column(DateTime, nullable=True, onupdate=datetime.now, comment='Updated at')
