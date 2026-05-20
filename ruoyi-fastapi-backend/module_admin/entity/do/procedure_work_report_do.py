from datetime import datetime

from sqlalchemy import BigInteger, Column, DateTime, Integer, Numeric, String, Text

from config.database import Base


class ProcedureWorkReport(Base):
    """
    工序报工记录表
    """

    __tablename__ = 'procedure_work_report'
    __table_args__ = {'comment': '工序报工记录表'}

    id = Column(BigInteger, primary_key=True, autoincrement=True, nullable=False, comment='主键')
    report_type = Column(String(32), nullable=False, default='progress', comment='报工类型：start/progress/complete/pause')
    order_ref = Column(String(64), nullable=False, comment='生产订单引用号')
    resource = Column(String(100), nullable=True, comment='机台/资源')
    operator = Column(String(100), nullable=True, comment='操作人员')
    report_time = Column(DateTime, nullable=False, default=datetime.now, comment='报工时间')
    plan_hours = Column(Numeric(10, 2), nullable=True, comment='计划工时')
    actual_hours = Column(Numeric(10, 2), nullable=True, comment='实际工时')
    setup_hours = Column(Numeric(10, 2), nullable=True, comment='准备工时')
    actual_quantity = Column(Numeric(10, 3), nullable=True, comment='本次完成数量')
    qualified_quantity = Column(Numeric(10, 3), nullable=True, comment='本次合格数量')
    rework_quantity = Column(Numeric(10, 3), nullable=True, comment='本次返修数量')
    scrap_quantity = Column(Numeric(10, 3), nullable=True, comment='本次报废数量')
    progress = Column(Integer, nullable=True, comment='完成进度')
    deviation = Column(Numeric(10, 2), nullable=True, comment='工时偏差百分比')
    delay_start_time = Column(DateTime, nullable=True, comment='误工开始时间')
    delay_end_time = Column(DateTime, nullable=True, comment='误工结束时间')
    quality_result = Column(String(32), nullable=True, comment='质量结果')
    part_margin_actual = Column(Numeric(10, 3), nullable=True, comment='实际余量')
    material_hardness_actual = Column(Numeric(10, 3), nullable=True, comment='实际硬度')
    image_urls = Column(Text, nullable=True, comment='现场图片')
    estimated_completion = Column(DateTime, nullable=True, comment='预计完成时间')
    remark = Column(Text, nullable=True, comment='备注')
    created_at = Column(DateTime, nullable=False, default=datetime.now, comment='创建时间')
    updated_at = Column(DateTime, nullable=True, onupdate=datetime.now, comment='更新时间')
    created_by = Column(BigInteger, nullable=True, comment='创建人')
