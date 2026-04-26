from datetime import datetime

from sqlalchemy import BigInteger, Column, DateTime, SmallInteger, String, Text

from config.database import Base


class Project(Base):
    """
    项目主表
    """
    __tablename__ = 'project'
    __table_args__ = {'comment': '项目主表'}

    id = Column(BigInteger, primary_key=True, autoincrement=True, nullable=False, comment='主键')
    project_no = Column(String(50), nullable=False, comment='项目编号')
    project_name = Column(String(200), nullable=False, comment='项目名称')
    project_type = Column(SmallInteger, nullable=False, comment='项目类型：1-新模开发，2-备模制作，3-模具改模，4-其他')
    contract_id = Column(BigInteger, nullable=True, comment='关联合同ID')
    contract_no = Column(String(50), nullable=True, comment='合同编号')
    is_outsourcing = Column(SmallInteger, nullable=True, default=0, comment='是否委外：0-否，1-是')
    outsource_type = Column(String(20), nullable=True, comment='委外类型：normal-普通委外，package-外部整套承接')
    status = Column(SmallInteger, nullable=False, comment='项目状态：1-待启动，2-进行中，3-暂停，4-终止，5-完成')
    start_date = Column(DateTime, nullable=True, comment='启动日期')
    end_date = Column(DateTime, nullable=True, comment='预计完成日期')
    actual_start_date = Column(DateTime, nullable=True, comment='实际开始日期')
    production_end_date = Column(DateTime, nullable=True, comment='排产预计完成日期')
    actual_end_date = Column(DateTime, nullable=True, comment='实际完成日期')
    created_by = Column(BigInteger, nullable=False, comment='创建人')
    created_at = Column(DateTime, nullable=False, default=datetime.now, comment='创建时间')
    updated_by = Column(BigInteger, nullable=True, comment='更新人')
    updated_at = Column(DateTime, nullable=True, onupdate=datetime.now, comment='更新时间')
    remark = Column(Text, nullable=True, comment='备注')
    is_deleted = Column(SmallInteger, nullable=True, default=0, comment='软删除标记')
