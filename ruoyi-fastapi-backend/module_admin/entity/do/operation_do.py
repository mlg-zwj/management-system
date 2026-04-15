from datetime import datetime

from sqlalchemy import BigInteger, Column, DateTime, Numeric, SmallInteger, String, Text

from config.database import Base


class Operation(Base):
    """
    工序主数据表
    """

    __tablename__ = 'operation'

    id = Column(BigInteger, primary_key=True, autoincrement=True, comment='主键')
    operation_no = Column(String(50), nullable=False, comment='工序编号')
    operation_name = Column(String(200), nullable=False, comment='工序名称')
    process_id = Column(String(50), nullable=True, comment='工艺编号')
    hours = Column(Numeric(10, 2), nullable=True, comment='默认工时(小时)')
    is_outsourceable = Column(SmallInteger, nullable=True, default=0, comment='是否可外协（0否 1是）')
    workstation = Column(String(50), nullable=True, comment='工位/工作站')
    equipment_code = Column(String(50), nullable=True, comment='主资源编号')
    requires_program_sheet = Column(
        SmallInteger, nullable=True, default=0, comment='是否要求程序单（0否 1是）'
    )
    supports_face_detail = Column(
        SmallInteger, nullable=True, default=0, comment='是否支持按面配置（0否 1是）'
    )
    requires_face_detail = Column(
        SmallInteger, nullable=True, default=0, comment='是否必须按面配置（0否 1是）'
    )
    program_sheet_type = Column(
        String(30), nullable=True, comment='程序单类型（nc_program / edm_program / wire_program / operation_sheet）'
    )
    program_check_mode = Column(
        String(30), nullable=True, comment='程序单校验模式（by_requirement / by_operation_type）'
    )
    quality_std = Column(Text, nullable=True, comment='质量标准')
    description = Column(Text, nullable=True, comment='工序描述')
    created_at = Column(DateTime, nullable=True, default=datetime.now, comment='创建时间')
    updated_at = Column(DateTime, nullable=True, onupdate=datetime.now, comment='更新时间')
    is_deleted = Column(SmallInteger, nullable=True, default=0, comment='软删除标记')
    price_per_hour = Column(Numeric(10, 2), nullable=True, comment='价格/小时')
