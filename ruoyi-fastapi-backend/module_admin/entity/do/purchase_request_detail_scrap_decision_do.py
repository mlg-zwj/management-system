from datetime import datetime

from sqlalchemy import BigInteger, Column, DateTime, Numeric, String

from config.database import Base


class PurchaseRequestDetailScrapDecision(Base):
    """Idle material decision for a purchase request detail."""

    __tablename__ = 'purchase_request_detail_scrap_decision'
    __table_args__ = {'comment': 'idle material decision for purchase request detail'}

    id = Column(BigInteger, primary_key=True, autoincrement=True, nullable=False, comment='primary key')
    request_detail_id = Column(BigInteger, nullable=False, comment='purchase request detail id')
    scrap_inventory_id = Column(BigInteger, nullable=True, comment='idle inventory id')
    decision = Column(String(30), nullable=False, comment='use/partial/skip')
    matched_quantity = Column(Numeric(10, 3), nullable=False, default=0, comment='matched quantity')
    used_quantity = Column(Numeric(10, 3), nullable=False, default=0, comment='reserved idle quantity')
    purchase_quantity_after_deduction = Column(
        Numeric(10, 3), nullable=False, default=0, comment='purchase quantity after idle deduction'
    )
    match_score = Column(Numeric(10, 3), nullable=True, comment='match score')
    match_note = Column(String(500), nullable=True, comment='match note')
    status = Column(String(30), nullable=False, default='active', comment='active/released/skipped/used')
    created_by = Column(BigInteger, nullable=True, comment='created by')
    created_at = Column(DateTime, nullable=True, default=datetime.now, comment='created at')
    updated_by = Column(BigInteger, nullable=True, comment='updated by')
    updated_at = Column(DateTime, nullable=True, onupdate=datetime.now, comment='updated at')
