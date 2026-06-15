from __future__ import annotations

from typing import Annotated, Any, Literal

from fastapi import Request, Response
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.ext.asyncio import AsyncSession

from common.aspect.db_seesion import DBSessionDependency
from common.aspect.pre_auth import CurrentUserDependency, PreAuthDependency
from common.router import APIRouterPro
from common.vo import DataResponseModel
from exceptions.exception import PermissionException
from module_admin.entity.vo.user_vo import CurrentUserModel
from module_admin.service.warehouse_ai_query_service import WarehouseAiQueryService
from utils.response_util import ResponseUtil


class WarehouseAiQueryRequest(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    intent: Literal["list_warehouses", "list_molds", "list_parts", "find_mold_warehouses"] = Field(
        default="list_warehouses",
        description="AI warehouse query intent",
    )
    warehouseName: str | None = Field(default=None, description="logical warehouse name")
    moldNo: str | None = Field(default=None, description="mold no")
    question: str | None = Field(default=None, description="original user question")
    readOnly: bool = Field(default=True, description="must be read-only")


warehouse_ai_query_controller = APIRouterPro(
    prefix="/api/ai/warehouse",
    order_num=24,
    tags=["AI Warehouse Query"],
    dependencies=[PreAuthDependency()],
)


@warehouse_ai_query_controller.post(
    "/query",
    summary="Read-only warehouse inventory query for AI conversations",
    response_model=DataResponseModel[dict],
)
async def query_warehouse_inventory(
    request: Request,
    data: WarehouseAiQueryRequest,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    del request
    _ensure_warehouse_query_auth(current_user)
    result = await WarehouseAiQueryService.query(query_db, data.model_dump())
    return ResponseUtil.success(data=result)


WAREHOUSE_ROLE_KEYS = {
    "entrust_warehouse_user",
    "warehouse_user",
    "warehouse",
    "warehouse_staff",
    "warehouse_manager",
    "purchase_manager",
    "purchase_approver",
    "purchase_supervisor",
    "procurement_manager",
    "entrust_purchase_manager",
    "design_manager",
    "design_approver",
    "design_supervisor",
    "design_director",
    "entrust_design_manager",
    "entrust_design_approver",
}
WAREHOUSE_QUERY_PERMISSIONS = {
    "ai:warehouse:query",
    "warehouse:partInventory:list",
    "warehouse:partInventory:query",
    "system:material:list",
    "system:material:query",
    "material:inbound:list",
    "material:inbound:query",
    "material:scrap:list",
    "material:scrap:query",
}


def _ensure_warehouse_query_auth(current_user: CurrentUserModel) -> None:
    user = current_user.user
    if bool(getattr(user, "admin", False)):
        return
    permissions = {str(item).strip() for item in current_user.permissions or [] if str(item or "").strip()}
    if "*:*:*" in permissions:
        return
    if permissions & WAREHOUSE_QUERY_PERMISSIONS:
        return
    if any(permission.startswith("warehouse:") for permission in permissions):
        return

    role_keys, role_names = _current_user_roles(current_user)
    if role_keys & WAREHOUSE_ROLE_KEYS:
        return
    if any("仓库" in name or "仓储" in name for name in role_names):
        return
    if any(_is_purchase_or_design_manager_role_name(name) for name in role_names):
        return
    raise PermissionException(message="当前用户无仓库库存 AI 查询权限")


def _current_user_roles(current_user: CurrentUserModel) -> tuple[set[str], set[str]]:
    role_keys: set[str] = set()
    role_names: set[str] = set()
    for item in current_user.roles or []:
        if isinstance(item, str):
            role_keys.add(item.strip())
        elif isinstance(item, dict):
            _add_role_values(item, role_keys, role_names)
        else:
            _add_role_object(item, role_keys, role_names)

    user_roles = getattr(current_user.user, "role", None) if current_user.user else None
    for item in user_roles or []:
        if isinstance(item, dict):
            _add_role_values(item, role_keys, role_names)
        else:
            _add_role_object(item, role_keys, role_names)
    return role_keys, role_names


def _add_role_values(item: dict[str, Any], role_keys: set[str], role_names: set[str]) -> None:
    for key in ("roleKey", "role_key"):
        value = str(item.get(key) or "").strip()
        if value:
            role_keys.add(value)
    for key in ("roleName", "role_name"):
        value = str(item.get(key) or "").strip()
        if value:
            role_names.add(value)


def _add_role_object(item: Any, role_keys: set[str], role_names: set[str]) -> None:
    value = str(getattr(item, "role_key", "") or "").strip()
    if value:
        role_keys.add(value)
    name = str(getattr(item, "role_name", "") or "").strip()
    if name:
        role_names.add(name)


def _is_purchase_or_design_manager_role_name(name: str) -> bool:
    return ("采购" in name or "设计" in name) and any(keyword in name for keyword in ("主管", "经理", "负责人"))
