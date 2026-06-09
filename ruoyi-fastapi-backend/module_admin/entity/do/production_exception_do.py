from datetime import datetime

from sqlalchemy import BigInteger, Column, DateTime, Integer, Numeric, String, Text

from config.database import Base


class ProductionException(Base):
    """Production exception snapshot."""

    __tablename__ = 'production_exception'
    __table_args__ = {'comment': 'production exception'}

    id = Column(Integer, primary_key=True, autoincrement=True, nullable=False, comment='primary key')
    type = Column(String(64), nullable=True, comment='exception type')
    level = Column(String(32), nullable=True, comment='severity level')
    work_order_id = Column(BigInteger, nullable=True, comment='work order id')
    work_id = Column(String(50), nullable=True, comment='work order no')
    part_id = Column(String(100), nullable=True, comment='part no')
    part_no = Column(String(100), nullable=True, comment='part no')
    project_no = Column(String(50), nullable=True, comment='project no')
    mold_no = Column(String(50), nullable=True, comment='mold no')
    drawing_no = Column(String(100), nullable=True, comment='drawing no')
    drawing_version = Column(String(50), nullable=True, comment='drawing version')
    source_type = Column(String(50), nullable=True, comment='unified exception source type')
    source_module = Column(String(50), nullable=True, comment='source module')
    related_doc_type = Column(String(50), nullable=True, comment='related document type')
    related_doc_no = Column(String(100), nullable=True, comment='related document no')
    related_doc_id = Column(BigInteger, nullable=True, comment='related document id')
    related_doc_line_id = Column(BigInteger, nullable=True, comment='related document line id')
    affected_qty = Column(Numeric(12, 3), nullable=True, comment='affected quantity')
    unit = Column(String(20), nullable=True, comment='unit')
    batch_no = Column(String(100), nullable=True, comment='batch no')
    object_type = Column(String(50), nullable=True, comment='object type')
    object_no = Column(String(100), nullable=True, comment='object no')
    owner_dept = Column(String(100), nullable=True, comment='owner department')
    owner_user = Column(String(100), nullable=True, comment='owner user')
    sub_status = Column(String(50), nullable=True, comment='business sub status')
    need_repair = Column(Integer, nullable=True, comment='need repair order')
    need_remold = Column(Integer, nullable=True, comment='need remold')
    need_plan = Column(Integer, nullable=True, comment='need scheduling')
    repair_order_id = Column(BigInteger, nullable=True, comment='repair order id')
    affected_resource = Column(String(300), nullable=True, comment='affected resource')
    description = Column(Text, nullable=True, comment='description')
    est_hours = Column(Numeric, nullable=True, comment='estimated hours')
    handle_type = Column(String(32), nullable=True, comment='handle type')
    status = Column(String(32), nullable=True, comment='status')
    handler = Column(String(100), nullable=True, comment='handler')
    resolution = Column(Text, nullable=True, comment='resolution')
    attachments = Column(Text, nullable=True, comment='exception attachments')
    created_at = Column(DateTime, nullable=True, default=datetime.now, comment='created at')
    closed_at = Column(DateTime, nullable=True, comment='closed at')
    source = Column(String(20), nullable=True, comment='source')
    created_by = Column(BigInteger, nullable=True, comment='reporter user id')
    lastmodified = Column(DateTime, nullable=True, default=datetime.now, onupdate=datetime.now, comment='last modified')
