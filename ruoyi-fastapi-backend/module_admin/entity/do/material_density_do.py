from datetime import datetime

from sqlalchemy import BigInteger, Column, DateTime, Numeric, String

from config.database import Base


class MaterialDensity(Base):
    __tablename__ = 'material_density'
    __table_args__ = {'comment': 'Steel density authority table'}

    id = Column(BigInteger, primary_key=True, autoincrement=True, nullable=False)
    material_mark = Column(String(100), nullable=False, unique=True)
    density = Column(Numeric(10, 4), nullable=False)
    created_at = Column(DateTime, nullable=False, default=datetime.now)
    updated_at = Column(DateTime, nullable=False, default=datetime.now, onupdate=datetime.now)
