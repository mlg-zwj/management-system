from datetime import datetime

from sqlalchemy import BigInteger, Column, DateTime, Numeric, SmallInteger, String

from config.database import Base


class PurchaseRequestDetail(Base):
    """
    Purchase request detail table.
    """

    __tablename__ = "purchase_request_detail"
    __table_args__ = {"comment": "Purchase request detail"}

    id = Column(BigInteger, primary_key=True, autoincrement=True, nullable=False, comment="Primary key")
    request_id = Column(BigInteger, nullable=False, comment="Purchase request ID")
    request_no = Column(String(50), nullable=True, comment="Purchase request no")
    material_requirement_id = Column(BigInteger, nullable=True, comment="Material requirement ID")
    scope_type = Column(String(30), nullable=True, comment="Requirement scope type")
    shared_group_code = Column(String(50), nullable=True, comment="Shared group code")
    board_part_code = Column(String(100), nullable=True, comment="Board part code")
    board_part_name = Column(String(200), nullable=True, comment="Board part name")
    length = Column(Numeric(10, 3), nullable=True, comment="Length mm")
    width = Column(Numeric(10, 3), nullable=True, comment="Width mm")
    height = Column(Numeric(10, 3), nullable=True, comment="Height mm")
    weight = Column(Numeric(10, 3), nullable=True, comment="Weight kg")
    bom_id = Column(BigInteger, nullable=True, comment="BOM ID")
    material_id = Column(BigInteger, nullable=True, comment="Material ID")
    material_no = Column(String(50), nullable=True, comment="Material no")
    material_name = Column(String(200), nullable=True, comment="Material name")
    specification = Column(String(200), nullable=True, comment="Specification")
    material_mark = Column(String(100), nullable=True, comment="Material mark")
    material_type = Column(String(50), nullable=True, comment="Material type")
    brand = Column(String(128), nullable=True, comment="Brand")
    post_treatment = Column(String(20), nullable=True, comment="Post treatment")
    milling_surface = Column(String(50), nullable=True, comment="Steel milling surface")
    grinding = Column(String(50), nullable=True, comment="Steel grinding")
    chamfer_c = Column(String(50), nullable=True, comment="Steel chamfer C")
    angle_degree = Column(String(50), nullable=True, comment="Steel angle degree")
    deep_cooling = Column(String(50), nullable=True, comment="Steel deep cooling")
    unit = Column(String(20), nullable=True, comment="Unit")
    quantity = Column(Numeric(10, 3), nullable=True, comment="Quantity")
    unit_price = Column(Numeric(10, 2), nullable=True, comment="Unit price")
    total_price = Column(Numeric(12, 2), nullable=True, comment="Total price")
    material_category = Column(String(50), nullable=True, comment="Material category")
    procurement_strategy = Column(String(50), nullable=True, comment="Procurement strategy")
    supplier_id = Column(BigInteger, nullable=True, comment="Supplier ID")
    supplier_name = Column(String(200), nullable=True, comment="Supplier name")
    supplier_source = Column(String(50), nullable=True, comment="Supplier source")
    supplier_confirmed_flag = Column(SmallInteger, nullable=True, default=0, comment="Supplier confirmed flag")
    need_supplier_ranking = Column(SmallInteger, nullable=True, default=1, comment="Need supplier ranking")
    selection_rule_version = Column(String(50), nullable=True, comment="Selection rule version")
    final_price_source = Column(String(50), nullable=True, comment="Final price source")
    mold_id = Column(BigInteger, nullable=True, comment="Mold ID")
    mold_no = Column(String(50), nullable=True, comment="Mold no")
    part_id = Column(BigInteger, nullable=True, comment="Part ID")
    part_name = Column(String(100), nullable=True, comment="Part name")
    ordered_quantity = Column(Numeric(10, 3), nullable=True, default=0, comment="Ordered quantity")
    inbound_quantity = Column(Numeric(10, 3), nullable=True, default=0, comment="Inbound quantity")
    status = Column(SmallInteger, nullable=True, default=0, comment="Status")
    design_change_impact_flag = Column(SmallInteger, nullable=True, default=0, comment="Design change impact flag")
    design_change_impact_note = Column(String(500), nullable=True, comment="Design change impact note")
    remark = Column(String(500), nullable=True, comment="Remark")
    created_at = Column(DateTime, nullable=True, default=datetime.now, comment="Created at")
    updated_at = Column(DateTime, nullable=True, onupdate=datetime.now, comment="Updated at")
    created_by = Column(BigInteger, nullable=True, comment="Created by")
    updated_by = Column(BigInteger, nullable=True, comment="Updated by")
