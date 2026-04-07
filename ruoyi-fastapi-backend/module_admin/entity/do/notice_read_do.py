from datetime import datetime

from sqlalchemy import BigInteger, Column, DateTime, UniqueConstraint

from config.database import Base


class SysNoticeRead(Base):
    """
    用户消息已读记录表
    """

    __tablename__ = 'sys_notice_read'
    __table_args__ = (UniqueConstraint('notice_id', 'user_id', name='uk_sys_notice_read_notice_user'), {'comment': '用户消息已读记录表'})

    id = Column(BigInteger, primary_key=True, autoincrement=True, nullable=False, comment='主键')
    notice_id = Column(BigInteger, nullable=False, comment='消息ID')
    user_id = Column(BigInteger, nullable=False, comment='用户ID')
    read_time = Column(DateTime, nullable=False, default=datetime.now, comment='已读时间')
