from datetime import datetime

from sqlalchemy import CHAR, Column, DateTime, Integer, String, Text

from config.database import Base


class AppVersionRelease(Base):
    """
    app 版本发布表
    """

    __tablename__ = 'app_version_release'
    __table_args__ = {'comment': 'app 版本发布表'}

    id = Column(Integer, primary_key=True, nullable=False, autoincrement=True, comment='主键')
    app_code = Column(String(64), nullable=False, comment='应用标识')
    platform = Column(String(16), nullable=False, comment='平台 android / ios')
    version_name = Column(String(64), nullable=False, comment='版本名称')
    version_code = Column(Integer, nullable=False, comment='版本整数码')
    release_notes = Column(Text, nullable=True, comment='更新说明')
    download_url = Column(String(500), nullable=True, comment='下载地址')
    install_url = Column(String(500), nullable=True, comment='安装地址')
    is_published = Column(CHAR(1), nullable=False, server_default='N', comment='是否已发布（Y是 N否）')
    published_at = Column(DateTime, nullable=True, comment='发布时间')
    create_time = Column(DateTime, nullable=True, default=datetime.now, comment='创建时间')
    update_time = Column(DateTime, nullable=True, default=datetime.now, comment='更新时间')
    remark = Column(String(500), nullable=True, comment='备注')
