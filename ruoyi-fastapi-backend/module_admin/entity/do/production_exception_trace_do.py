from datetime import datetime

from sqlalchemy import BigInteger, Column, DateTime, Integer, Numeric, String, Text

from config.database import Base


class ProductionExceptionTrace(Base):
    """Production exception trace log."""

    __tablename__ = 'production_exception_trace'
    __table_args__ = {'comment': 'production exception trace log'}

    id = Column(BigInteger, primary_key=True, autoincrement=True, nullable=False, comment='primary key')
    exception_id = Column(Integer, nullable=True, comment='production exception id')
    event_type = Column(String(50), nullable=False, comment='event type')
    event_name = Column(String(100), nullable=True, comment='event name')
    source_type = Column(String(50), nullable=True, comment='exception source type')
    source_module = Column(String(50), nullable=True, comment='source module')
    project_no = Column(String(50), nullable=True, comment='project no')
    mold_no = Column(String(50), nullable=True, comment='mold no')
    part_no = Column(String(100), nullable=True, comment='part no')
    related_doc_type = Column(String(50), nullable=True, comment='related document type')
    related_doc_no = Column(String(100), nullable=True, comment='related document no')
    related_doc_id = Column(BigInteger, nullable=True, comment='related document id')
    related_doc_line_id = Column(BigInteger, nullable=True, comment='related document line id')
    affected_qty = Column(Numeric(12, 3), nullable=True, comment='affected quantity')
    unit = Column(String(20), nullable=True, comment='unit')
    batch_no = Column(String(100), nullable=True, comment='batch no')
    object_type = Column(String(50), nullable=True, comment='object type')
    object_no = Column(String(100), nullable=True, comment='object no')
    before_status = Column(String(50), nullable=True, comment='before status')
    after_status = Column(String(50), nullable=True, comment='after status')
    before_sub_status = Column(String(50), nullable=True, comment='before sub status')
    after_sub_status = Column(String(50), nullable=True, comment='after sub status')
    owner_dept = Column(String(100), nullable=True, comment='owner department')
    owner_user = Column(String(100), nullable=True, comment='owner user')
    operator = Column(String(100), nullable=True, comment='operator')
    content = Column(Text, nullable=True, comment='trace content')
    evidence = Column(Text, nullable=True, comment='evidence json')
    created_at = Column(DateTime, nullable=True, default=datetime.now, comment='created at')
