from datetime import datetime

from sqlalchemy import BigInteger, Column, DateTime, Numeric, String, Text

from config.database import Base


class PurchaseRequestSupplierDecision(Base):
    __tablename__ = 'purchase_request_supplier_decision'
    __table_args__ = {'comment': 'Purchase request supplier decision'}

    id = Column(BigInteger, primary_key=True, autoincrement=True, nullable=False, comment='Primary key')
    request_id = Column(BigInteger, nullable=True, comment='Purchase request ID')
    request_detail_id = Column(BigInteger, nullable=False, comment='Purchase request detail ID')
    candidate_id = Column(BigInteger, nullable=True, comment='Supplier candidate ID')
    partner_id = Column(BigInteger, nullable=False, comment='Supplier ID')
    partner_name = Column(String(200), nullable=True, comment='Supplier name')
    decision_type = Column(String(50), nullable=True, comment='Decision type')
    supplier_source = Column(String(50), nullable=True, comment='Supplier source')
    source_type = Column(String(100), nullable=True, comment='Candidate source type')
    rank_no = Column(BigInteger, nullable=True, comment='Rank number at decision time')
    match_score = Column(Numeric(10, 2), nullable=True, default=0, comment='Match score')
    rank_score = Column(Numeric(10, 2), nullable=True, default=0, comment='Rank score')
    total_score = Column(Numeric(10, 2), nullable=True, default=0, comment='Total score')
    decision_remark = Column(Text, nullable=True, comment='Decision remark')
    confirmed_by = Column(BigInteger, nullable=True, comment='Confirmed by')
    confirmed_at = Column(DateTime, nullable=True, comment='Confirmed at')
    created_at = Column(DateTime, nullable=True, default=datetime.now, comment='Created at')
