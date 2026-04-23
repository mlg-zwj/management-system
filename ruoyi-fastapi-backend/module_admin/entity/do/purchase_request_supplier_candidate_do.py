from datetime import datetime

from sqlalchemy import BigInteger, Column, Date, DateTime, Numeric, SmallInteger, String, Text

from config.database import Base


class PurchaseRequestSupplierMatchRule(Base):
    __tablename__ = 'purchase_request_supplier_match_rule'
    __table_args__ = {'comment': 'Purchase request supplier match rule'}

    id = Column(BigInteger, primary_key=True, autoincrement=True, nullable=False, comment='Primary key')
    material_category = Column(String(50), nullable=True, comment='Material category')
    material_id = Column(BigInteger, nullable=True, comment='Material ID')
    supplier_id = Column(BigInteger, nullable=False, comment='Supplier ID')
    supplier_name = Column(String(200), nullable=True, comment='Supplier name')
    priority = Column(BigInteger, nullable=True, default=100, comment='Priority')
    keyword_text = Column(Text, nullable=True, comment='Keyword text')
    is_exact = Column(SmallInteger, nullable=True, default=0, comment='Is exact keyword match')
    start_date = Column(Date, nullable=True, comment='Rule start date')
    end_date = Column(Date, nullable=True, comment='Rule end date')
    force_split = Column(SmallInteger, nullable=True, default=0, comment='Force split flag')
    legacy_category_name = Column(String(200), nullable=True, comment='Legacy category name')
    source_system = Column(String(50), nullable=True, comment='Source system')
    source_rule_id = Column(BigInteger, nullable=True, comment='Source rule ID')
    status = Column(String(20), nullable=True, default='active', comment='Status')
    remark = Column(String(500), nullable=True, comment='Remark')
    created_by = Column(BigInteger, nullable=True, comment='Created by')
    created_at = Column(DateTime, nullable=True, default=datetime.now, comment='Created at')
    updated_by = Column(BigInteger, nullable=True, comment='Updated by')
    updated_at = Column(DateTime, nullable=True, onupdate=datetime.now, comment='Updated at')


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
