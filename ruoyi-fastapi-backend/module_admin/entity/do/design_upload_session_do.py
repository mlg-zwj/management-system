from datetime import datetime

from sqlalchemy import BigInteger, Column, DateTime, String, Text

from config.database import Base


class DesignUploadSession(Base):
    __tablename__ = "design_upload_session"
    __table_args__ = {"comment": "设计上传临时会话表"}

    id = Column(BigInteger, primary_key=True, autoincrement=True, nullable=False, comment="主键")
    file_name = Column(String(255), nullable=False, comment="文件名")
    sheet_type = Column(String(50), nullable=False, comment="清单类型")
    mold_code = Column(String(100), nullable=True, comment="模具号")
    parsed_payload_json = Column(Text, nullable=False, comment="解析结果JSON")
    warnings_json = Column(Text, nullable=True, comment="告警JSON")
    errors_json = Column(Text, nullable=True, comment="错误JSON")
    status = Column(String(32), nullable=False, default="parsed", comment="状态")
    created_by = Column(BigInteger, nullable=True, comment="创建人")
    created_at = Column(DateTime, nullable=True, default=datetime.now, comment="创建时间")
    updated_at = Column(DateTime, nullable=True, default=datetime.now, onupdate=datetime.now, comment="更新时间")
