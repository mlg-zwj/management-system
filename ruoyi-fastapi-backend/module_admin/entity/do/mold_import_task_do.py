from datetime import datetime

from sqlalchemy import BigInteger, Column, DateTime, Integer, SmallInteger, String, Text

from config.database import Base


class MoldImportTask(Base):
    """模具导入任务表。"""

    __tablename__ = 'mold_import_task'
    __table_args__ = {'comment': '模具导入任务表'}

    id = Column(BigInteger, primary_key=True, autoincrement=True, nullable=False, comment='主键ID')
    task_id = Column(String(64), nullable=False, unique=True, comment='任务ID')
    mold_id = Column(BigInteger, nullable=False, comment='模具ID')
    mold_no = Column(String(50), nullable=False, comment='模具编号')
    status = Column(String(32), nullable=False, default='pending', comment='任务状态')
    zip_file_name = Column(String(255), nullable=True, comment='ZIP文件名')
    workspace_root = Column(Text, nullable=True, comment='工作区路径')
    total_json_files = Column(Integer, nullable=False, default=0, comment='JSON总数')
    skeleton_created_count = Column(Integer, nullable=False, default=0, comment='骨架已落库数量')
    processed_part_count = Column(Integer, nullable=False, default=0, comment='已处理零件数量')
    success_part_count = Column(Integer, nullable=False, default=0, comment='成功零件数量')
    failed_part_count = Column(Integer, nullable=False, default=0, comment='失败零件数量')
    generated_work_order_count = Column(Integer, nullable=False, default=0, comment='已生成工单数量')
    current_part_no = Column(String(100), nullable=True, comment='当前处理零件编号')
    current_stage = Column(String(32), nullable=True, comment='当前阶段')
    error_summary = Column(Text, nullable=True, comment='错误摘要')
    part_failures_json = Column(Text, nullable=True, comment='失败零件明细JSON')
    started_at = Column(DateTime, nullable=True, comment='开始时间')
    finished_at = Column(DateTime, nullable=True, comment='完成时间')
    created_at = Column(DateTime, nullable=True, default=datetime.now, comment='创建时间')
    updated_at = Column(DateTime, nullable=True, default=datetime.now, onupdate=datetime.now, comment='更新时间')
    is_deleted = Column(SmallInteger, nullable=True, default=0, comment='删除标记')
    created_by = Column(BigInteger, nullable=True, comment='创建人ID')
    updated_by = Column(BigInteger, nullable=True, comment='更新人ID')
