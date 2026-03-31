from datetime import datetime

from sqlalchemy import CHAR, BigInteger, Column, DateTime, Integer, String, Text

from config.database import Base
from config.env import DataBaseConfig
from utils.common_util import SqlalchemyUtil


class AiSkills(Base):
    """
    AI skill metadata table.
    """

    __tablename__ = 'ai_skills'
    __table_args__ = {'comment': 'AI技能表'}

    skill_id = Column(BigInteger, primary_key=True, nullable=False, autoincrement=True, comment='技能主键')
    skill_name = Column(String(100), nullable=False, comment='技能名称')
    skill_code = Column(String(100), nullable=False, comment='技能编码')
    skill_type = Column(String(50), nullable=False, comment='技能类型')
    skill_sort = Column(Integer, nullable=False, default=0, comment='显示顺序')
    description = Column(
        Text,
        nullable=True,
        server_default=SqlalchemyUtil.get_server_default_null(DataBaseConfig.db_type),
        comment='技能描述',
    )
    trigger_hint = Column(
        String(255),
        nullable=True,
        server_default=SqlalchemyUtil.get_server_default_null(DataBaseConfig.db_type),
        comment='触发提示',
    )
    confirm_required = Column(CHAR(1), nullable=False, server_default='Y', comment='写操作是否需要确认')
    builtin_flag = Column(CHAR(1), nullable=False, server_default='N', comment='是否内置技能')
    allowed_tables = Column(
        Text,
        nullable=True,
        server_default=SqlalchemyUtil.get_server_default_null(DataBaseConfig.db_type),
        comment='允许访问的数据表',
    )
    status = Column(CHAR(1), nullable=False, server_default='0', comment='技能状态')
    user_id = Column(BigInteger, nullable=True, comment='用户ID')
    dept_id = Column(BigInteger, nullable=True, comment='部门ID')
    create_by = Column(String(64), nullable=True, server_default="''", comment='创建者')
    create_time = Column(DateTime, nullable=True, default=datetime.now(), comment='创建时间')
    update_by = Column(String(64), nullable=True, server_default="''", comment='更新者')
    update_time = Column(DateTime, nullable=True, default=datetime.now(), comment='更新时间')
    remark = Column(
        String(500),
        nullable=True,
        server_default=SqlalchemyUtil.get_server_default_null(DataBaseConfig.db_type),
        comment='备注',
    )
