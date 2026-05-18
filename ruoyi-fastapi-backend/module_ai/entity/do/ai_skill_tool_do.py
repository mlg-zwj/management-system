from datetime import datetime

from sqlalchemy import BigInteger, CHAR, Column, DateTime, String, UniqueConstraint

from config.database import Base


class AiSkillTool(Base):
    """
    AI skill tool status override table.
    """

    __tablename__ = 'ai_skill_tool'
    __table_args__ = (
        UniqueConstraint('skill_code', 'tool_code', name='uk_ai_skill_tool_code'),
        {'comment': 'AI技能工具启停配置表'},
    )

    id = Column(BigInteger, primary_key=True, nullable=False, autoincrement=True, comment='主键')
    skill_code = Column(String(100), nullable=False, comment='技能编码')
    tool_code = Column(String(100), nullable=False, comment='工具编码')
    status = Column(CHAR(1), nullable=False, server_default='0', comment='状态（0启用 1停用）')
    create_by = Column(String(64), nullable=True, server_default='', comment='创建者')
    create_time = Column(DateTime, nullable=True, default=datetime.now, comment='创建时间')
    update_by = Column(String(64), nullable=True, server_default='', comment='更新者')
    update_time = Column(DateTime, nullable=True, default=datetime.now, comment='更新时间')
