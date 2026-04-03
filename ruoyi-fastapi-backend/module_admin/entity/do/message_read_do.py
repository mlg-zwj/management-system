from datetime import datetime

from sqlalchemy import BigInteger, Column, DateTime, String, UniqueConstraint

from config.database import Base


class SysMessageRead(Base):
    """
    业务消息已读记录表
    """

    __tablename__ = 'sys_message_read'
    __table_args__ = (
        UniqueConstraint('message_source', 'message_id', 'user_id', name='uk_sys_message_read_source_message_user'),
        {'comment': '业务消息已读记录表'},
    )

    id = Column(BigInteger, primary_key=True, autoincrement=True, nullable=False, comment='主键')
    message_source = Column(String(50), nullable=False, comment='消息来源')
    message_id = Column(BigInteger, nullable=False, comment='消息ID')
    user_id = Column(BigInteger, nullable=False, comment='用户ID')
    read_time = Column(DateTime, nullable=False, default=datetime.now, comment='已读时间')
