from datetime import datetime

from sqlalchemy import JSON, BigInteger, Boolean, Column, DateTime, Float, Integer, String, Text

from config.database import Base
from config.env import DataBaseConfig
from utils.common_util import SqlalchemyUtil


class AiChatSession(Base):
    """
    LangGraph-based chat session metadata.
    """

    __tablename__ = 'ai_chat_session'
    __table_args__ = {'comment': 'AI对话会话表'}

    session_id = Column(String(64), primary_key=True, nullable=False, comment='会话ID')
    user_id = Column(BigInteger, nullable=False, index=True, comment='用户ID')
    session_title = Column(
        String(255),
        nullable=True,
        server_default=SqlalchemyUtil.get_server_default_null(DataBaseConfig.db_type),
        comment='会话标题',
    )
    agent_id = Column(String(64), nullable=False, default='langgraph-chat', comment='智能体ID')
    model_id = Column(BigInteger, nullable=True, comment='模型ID')
    model_code = Column(
        String(100),
        nullable=True,
        server_default=SqlalchemyUtil.get_server_default_null(DataBaseConfig.db_type),
        comment='模型编码',
    )
    model_name = Column(
        String(100),
        nullable=True,
        server_default=SqlalchemyUtil.get_server_default_null(DataBaseConfig.db_type),
        comment='模型名称',
    )
    provider = Column(
        String(50),
        nullable=True,
        server_default=SqlalchemyUtil.get_server_default_null(DataBaseConfig.db_type),
        comment='模型提供商',
    )
    temperature = Column(Float, nullable=True, comment='温度')
    session_state = Column(JSON, nullable=True, comment='会话状态')
    session_metrics = Column(JSON, nullable=True, comment='会话指标')
    last_run_id = Column(
        String(64),
        nullable=True,
        server_default=SqlalchemyUtil.get_server_default_null(DataBaseConfig.db_type),
        comment='最近一次运行ID',
    )
    created_at = Column(DateTime, nullable=True, default=datetime.now, comment='创建时间')
    updated_at = Column(DateTime, nullable=True, default=datetime.now, comment='更新时间')


class AiChatMessage(Base):
    """
    Persisted chat messages for LangGraph chat sessions.
    """

    __tablename__ = 'ai_chat_message'
    __table_args__ = {'comment': 'AI对话消息表'}

    message_pk = Column(BigInteger, primary_key=True, nullable=False, autoincrement=True, comment='消息主键')
    message_id = Column(String(64), nullable=False, unique=True, comment='消息ID')
    session_id = Column(String(64), nullable=False, index=True, comment='会话ID')
    user_id = Column(BigInteger, nullable=False, index=True, comment='用户ID')
    run_id = Column(
        String(64),
        nullable=True,
        server_default=SqlalchemyUtil.get_server_default_null(DataBaseConfig.db_type),
        comment='运行ID',
    )
    role = Column(String(20), nullable=False, comment='角色')
    content = Column(Text, nullable=True, comment='消息内容')
    images = Column(JSON, nullable=True, comment='图片列表')
    metrics = Column(JSON, nullable=True, comment='消息指标')
    created_at = Column(DateTime, nullable=True, default=datetime.now, comment='创建时间')
    from_history = Column(Boolean, nullable=False, default=False, comment='是否来自历史上下文')
    reasoning_content = Column(Text, nullable=True, comment='推理内容')
    stop_after_tool_call = Column(Boolean, nullable=False, default=False, comment='是否在工具调用后停止')
    model_id = Column(BigInteger, nullable=True, comment='模型ID')
    model_code = Column(
        String(100),
        nullable=True,
        server_default=SqlalchemyUtil.get_server_default_null(DataBaseConfig.db_type),
        comment='模型编码',
    )
    provider = Column(
        String(50),
        nullable=True,
        server_default=SqlalchemyUtil.get_server_default_null(DataBaseConfig.db_type),
        comment='模型提供商',
    )
    sequence_no = Column(Integer, nullable=False, default=0, comment='消息顺序号')
