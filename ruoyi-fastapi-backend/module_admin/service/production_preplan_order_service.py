from __future__ import annotations

import asyncio
from datetime import datetime
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from exceptions.exception import ServiceException
from common.vo import PageModel
from module_admin.dao.part_dao import PartDao
from module_admin.dao.process_dao import ProcessDao
from module_admin.dao.production_preplan_order_dao import ProductionPreplanOrderDao
from module_admin.entity.vo.production_preplan_order_vo import (
    GenerateProductionPreplanOrderModel,
    ProductionPreplanCandidateModel,
    ProductionPreplanCandidateQueryModel,
    ProductionPreplanOrderDiscardModel,
    ProductionPreplanOrderModel,
    ProductionPreplanOrderPageQueryModel,
    ProductionPreplanOrderSyncModel,
)
from module_admin.service.work_order_db_bridge_service import WorkOrderDbBridgeService
from utils.log_util import logger


class ProductionPreplanOrderService:
    """Production preplan order business service."""

    TERMINAL_STATUSES = {"converted", "discarded"}
    OPEN_STATUSES = {"pending_material", "preplanned"}

    @classmethod
    async def get_preplan_order_list_services(
        cls,
        db: AsyncSession,
        query_object: ProductionPreplanOrderPageQueryModel,
        is_page: bool = False,
    ) -> PageModel | list[ProductionPreplanOrderModel]:
        result = await ProductionPreplanOrderDao.get_preplan_order_list(db, query_object, is_page)
        if isinstance(result, PageModel):
            result.rows = [ProductionPreplanOrderModel.model_validate(item) for item in result.rows]
            return result
        return [ProductionPreplanOrderModel.model_validate(item) for item in result]

    @classmethod
    async def get_candidate_list_services(
        cls,
        db: AsyncSession,
        query_object: ProductionPreplanCandidateQueryModel,
    ) -> list[ProductionPreplanCandidateModel]:
        rows = await ProductionPreplanOrderDao.get_preplan_candidates(db, query_object)
        part_ids = [int(item["part_id"]) for item in rows if item.get("part_id") is not None]
        open_count_map = await ProductionPreplanOrderDao.get_open_preplan_counts_by_part_ids(db, part_ids)
        result: list[ProductionPreplanCandidateModel] = []
        for row in rows:
            part_id = int(row.get("part_id") or 0)
            operation_count = int(row.get("operation_count") or 0)
            plan_hours = float(row.get("plan_hours") or 0)
            quantity = float(row.get("quantity") or 0)
            open_preplan_count = int(open_count_map.get(part_id, 0))
            formal_work_order_count = int(row.get("formal_work_order_count") or 0)
            operation_models = []
            if row.get("process_id"):
                operation_models = await ProcessDao.get_process_operations(db, int(row["process_id"]))
                operation_count = len(operation_models)
                plan_hours = cls._sum_process_plan_hours(operation_models)
            selectable = True
            block_code = None
            block_reason = None
            if not row.get("process_id"):
                selectable = False
                block_code = "missing_process"
                block_reason = "零件未配置工艺路线"
            elif operation_count <= 0:
                selectable = False
                block_code = "missing_operation"
                block_reason = "工艺路线未配置工序"
            elif plan_hours <= 0:
                selectable = False
                block_code = "missing_hours"
                block_reason = "工序未配置有效工时"
            elif quantity <= 0:
                selectable = False
                block_code = "invalid_quantity"
                block_reason = "零件数量为空或小于等于0"
            elif open_preplan_count > 0:
                selectable = False
                block_code = "open_preplan_exists"
                block_reason = "该零件已有未关闭预排产工单"
            elif formal_work_order_count > 0:
                selectable = False
                block_code = "formal_work_order_exists"
                block_reason = "该零件已有正式工单，不允许重复下达预排产工单"

            result.append(
                ProductionPreplanCandidateModel.model_validate(
                    {
                        **row,
                        "materialStatus": "pending_material",
                        "openPreplanCount": open_preplan_count,
                        "formalWorkOrderCount": formal_work_order_count,
                        "processRouteText": cls._build_process_route_text(operation_models),
                        "selectable": selectable,
                        "blockCode": block_code,
                        "blockReason": block_reason,
                    }
                )
            )
        return result

    @classmethod
    async def generate_preplan_order_services(
        cls,
        db: AsyncSession,
        generate_model: GenerateProductionPreplanOrderModel,
        operator_id: int | None,
    ) -> dict[str, Any]:
        part_ids = cls._unique_int_list(generate_model.part_ids)
        if not part_ids and generate_model.targets:
            part_ids = await cls._resolve_target_part_ids(db, generate_model)
        if not part_ids:
            raise ServiceException(message="请选择需要下达预排产工单的零件")

        candidates = await cls.get_candidate_list_services(
            db,
            generate_model.candidate_query or ProductionPreplanCandidateQueryModel(),
        )
        candidate_map = {int(item.part_id): item for item in candidates if item.part_id is not None}
        created_models: list[ProductionPreplanOrderModel] = []
        skipped_details: list[dict[str, Any]] = []
        seq = await ProductionPreplanOrderDao.count_today_preplan_orders(db, datetime.now().strftime("%Y%m%d"))
        date_prefix = datetime.now().strftime("%Y%m%d")

        for part_id in part_ids:
            candidate = candidate_map.get(int(part_id))
            if not candidate:
                skipped_details.append({"partId": part_id, "reason": "候选零件不存在或不满足当前筛选条件"})
                continue
            if not candidate.selectable and not generate_model.force:
                skipped_details.append(
                    {
                        "partId": part_id,
                        "partNo": candidate.part_no,
                        "partName": candidate.part_name,
                        "reason": candidate.block_reason or "当前零件不可下达预排产工单",
                    }
                )
                continue
            seq += 1
            preplan_no = f"PP{date_prefix}{seq:04d}"
            created_models.append(
                ProductionPreplanOrderModel(
                    preplan_no=preplan_no,
                    project_id=candidate.project_id,
                    project_no=candidate.project_no,
                    mold_id=candidate.mold_id,
                    mold_no=candidate.mold_no,
                    mold_name=candidate.mold_name,
                    part_id=candidate.part_id,
                    part_no=candidate.part_no,
                    part_name=candidate.part_name,
                    quantity=candidate.quantity,
                    process_id=candidate.process_id,
                    process_name=candidate.process_name,
                    plan_hours=candidate.plan_hours,
                    reserve_hours=candidate.reserve_hours,
                    planned_due_time=generate_model.planned_due_time,
                    material_status="pending_material",
                    material_eta=generate_model.material_eta,
                    status="pending_material",
                    remote_sync_status="pending",
                    remark=generate_model.remark,
                    created_by=operator_id,
                    created_at=datetime.now(),
                )
            )

        if not created_models:
            reason_text = "、".join(sorted({item.get("reason") for item in skipped_details if item.get("reason")}))
            raise ServiceException(message=f"没有生成任何预排产工单：{reason_text or '请检查候选零件'}")

        db_rows = await ProductionPreplanOrderDao.batch_add_preplan_orders(db, created_models)
        generated_ids = [int(item.id) for item in db_rows if getattr(item, "id", None) is not None]
        await db.commit()

        remote_sync_result = None
        if generate_model.auto_sync and generated_ids:
            remote_sync_result = await cls.sync_preplan_order_services(
                db,
                ProductionPreplanOrderSyncModel(ids=generated_ids),
                operator_id,
            )

        return {
            "generatedPreplanOrderCount": len(db_rows),
            "generatedDetails": [
                {
                    "id": int(item.id),
                    "preplanNo": item.preplan_no,
                    "partId": item.part_id,
                    "partNo": item.part_no,
                    "partName": item.part_name,
                }
                for item in db_rows
            ],
            "skippedDetails": skipped_details,
            "remoteSync": remote_sync_result,
        }

    @classmethod
    async def sync_single_preplan_order_services(
        cls,
        db: AsyncSession,
        preplan_order_id: int,
        operator_id: int | None,
    ) -> dict[str, Any]:
        return await cls.sync_preplan_order_services(
            db,
            ProductionPreplanOrderSyncModel(ids=[preplan_order_id]),
            operator_id,
        )

    @classmethod
    async def sync_preplan_order_services(
        cls,
        db: AsyncSession,
        sync_model: ProductionPreplanOrderSyncModel,
        operator_id: int | None,
    ) -> dict[str, Any]:
        ids = cls._unique_int_list(sync_model.ids)
        if not ids:
            raise ServiceException(message="请选择需要同步的预排产工单")

        rows = await ProductionPreplanOrderDao.get_list_by_ids(db, ids)
        if not rows:
            raise ServiceException(message="未找到可同步的预排产工单")

        payloads = []
        blocked_details = []
        for row in rows:
            status = str(getattr(row, "status", "") or "").strip()
            if status in cls.TERMINAL_STATUSES:
                blocked_details.append({"id": row.id, "preplanNo": row.preplan_no, "reason": "终态预排产工单不允许同步"})
                continue
            operations = await cls._load_process_operations(db, getattr(row, "process_id", None))
            if not operations:
                blocked_details.append({"id": row.id, "preplanNo": row.preplan_no, "reason": "工艺路线未配置有效工序和工时"})
                continue
            payloads.append(cls._build_sync_payload(row, operations))

        if not payloads:
            raise ServiceException(message="没有可同步的预排产工单")

        sync_result = await WorkOrderDbBridgeService.sync_preplan_orders(payloads)
        success_map = {item.get("preplanNo"): item for item in sync_result.get("succeededOrders", [])}
        failed_map = {item.get("preplanNo"): item for item in sync_result.get("failedOrders", [])}
        now = datetime.now()
        for row in rows:
            preplan_no = getattr(row, "preplan_no", None)
            if preplan_no in success_map:
                await ProductionPreplanOrderDao.update_preplan_order(
                    db,
                    int(row.id),
                    {
                        "remote_sync_status": "synced",
                        "remote_sync_message": sync_result.get("message"),
                        "remote_demand_name": preplan_no,
                        "status": "preplanned",
                        "last_synced_at": now,
                        "updated_by": operator_id,
                    },
                )
            elif preplan_no in failed_map:
                await ProductionPreplanOrderDao.update_preplan_order(
                    db,
                    int(row.id),
                    {
                        "remote_sync_status": "failed",
                        "remote_sync_message": failed_map[preplan_no].get("error"),
                        "updated_by": operator_id,
                    },
                )
        await db.commit()
        sync_result["blockedDetails"] = blocked_details
        return sync_result

    @classmethod
    async def discard_preplan_order_services(
        cls,
        db: AsyncSession,
        preplan_order_id: int,
        discard_model: ProductionPreplanOrderDiscardModel | None,
        operator_id: int | None,
    ) -> None:
        discard_model = discard_model or ProductionPreplanOrderDiscardModel()
        row = await ProductionPreplanOrderDao.get_by_id(db, preplan_order_id)
        if not row:
            raise ServiceException(message="预排产工单不存在")
        if str(row.status or "") == "converted":
            raise ServiceException(message="已转正式工单的预排产工单不允许废弃")
        preplan_no = str(getattr(row, "preplan_no", "") or "").strip()
        remote_sync_status = str(getattr(row, "remote_sync_status", "") or "").strip()
        remote_delete_target = cls._build_remote_delete_target(row, preplan_no)
        has_remote_preplan = (
            bool(preplan_no)
            and (
                remote_sync_status == "synced"
                or bool(str(getattr(row, "remote_demand_name", "") or "").strip())
                or str(getattr(row, "status", "") or "").strip() == "preplanned"
            )
        )
        await ProductionPreplanOrderDao.update_preplan_order(
            db,
            int(row.id),
            {
                "status": "discarded",
                "remote_sync_status": "discarded",
                "remote_sync_message": "已作废，排产系统数据后台清理中" if has_remote_preplan else None,
                "discard_reason": discard_model.reason,
                "updated_by": operator_id,
            },
        )
        await db.commit()
        if has_remote_preplan and remote_delete_target:
            cls._schedule_remote_preplan_delete(remote_delete_target)

    @classmethod
    async def convert_preplan_order_services(cls, db: AsyncSession, preplan_order_id: int) -> dict[str, Any]:
        row = await ProductionPreplanOrderDao.get_by_id(db, preplan_order_id)
        if not row:
            raise ServiceException(message="预排产工单不存在")
        raise ServiceException(message="第一阶段暂不开放转正式工单，请在第二阶段接入正式工单生成校验")

    @classmethod
    def _build_remote_delete_target(cls, row: Any, preplan_no: str) -> dict[str, Any] | None:
        if not preplan_no:
            return None
        return {
            "orderNo": preplan_no,
            "itemName": str(getattr(row, "part_no", None) or getattr(row, "part_id", None) or preplan_no).strip(),
            "deleteItemMaster": False,
            "deleteOperationMaster": True,
            "source": "erp_preplan",
        }

    @classmethod
    def _schedule_remote_preplan_delete(cls, target: dict[str, Any]) -> None:
        async def runner() -> None:
            await cls._delete_remote_preplan_order_artifacts(target)

        try:
            asyncio.create_task(runner())
        except RuntimeError:
            logger.exception("预排产工单远端清理后台任务启动失败: {}", target.get("orderNo"))

    @classmethod
    async def _delete_remote_preplan_order_artifacts(cls, target: dict[str, Any]) -> None:
        order_no = target.get("orderNo")
        try:
            result = await WorkOrderDbBridgeService.delete_work_orders([target])
            if result.get("enabled") is True and result.get("success") is False:
                logger.warning("预排产工单远端后台清理失败 order_no={} result={}", order_no, result)
            else:
                logger.info("预排产工单远端后台清理完成 order_no={} result={}", order_no, result)
        except Exception as exc:
            logger.exception("预排产工单远端后台清理异常 order_no={} error={}", order_no, exc)

    @classmethod
    def _build_sync_payload(cls, row: Any, operations: list[dict[str, Any]]) -> dict[str, Any]:
        return {
            "id": getattr(row, "id", None),
            "preplan_no": getattr(row, "preplan_no", None),
            "project_id": getattr(row, "project_id", None),
            "project_no": getattr(row, "project_no", None),
            "mold_id": getattr(row, "mold_id", None),
            "mold_no": getattr(row, "mold_no", None),
            "mold_name": getattr(row, "mold_name", None),
            "part_id": getattr(row, "part_id", None),
            "part_no": getattr(row, "part_no", None),
            "part_name": getattr(row, "part_name", None),
            "quantity": getattr(row, "quantity", None),
            "process_id": getattr(row, "process_id", None),
            "process_name": getattr(row, "process_name", None),
            "planned_due_time": getattr(row, "planned_due_time", None),
            "material_status": getattr(row, "material_status", None),
            "material_eta": getattr(row, "material_eta", None),
            "created_at": getattr(row, "created_at", None),
            "operations": operations,
        }

    @classmethod
    async def _load_process_operations(cls, db: AsyncSession, process_id: Any) -> list[dict[str, Any]]:
        try:
            normalized_process_id = int(process_id)
        except (TypeError, ValueError):
            return []
        operation_models = await ProcessDao.get_process_operations(db, normalized_process_id)
        rows: list[dict[str, Any]] = []
        for item in operation_models:
            faces = list(getattr(item, "faces", []) or [])
            if faces:
                for face in faces:
                    hours = float(getattr(face, "plan_hours", 0) or 0)
                    if hours <= 0:
                        continue
                    face_code = str(getattr(face, "face_code", "") or "").strip().upper()
                    face_name = str(getattr(face, "face_name", "") or "").strip() or (f"{face_code}面" if face_code else None)
                    rows.append(
                        {
                            "operation_no": getattr(item, "operation_no", None),
                            "operation_name": f"{getattr(item, 'operation_name', None) or ''} {face_name or ''}".strip(),
                            "parent_operation_name": getattr(item, "operation_name", None),
                            "sequence": getattr(face, "sequence", None) or getattr(item, "sequence", None),
                            "hours": hours,
                            "reserve_hours": float(getattr(face, "reserve_hours", None) or getattr(item, "reserve_hours", 0) or 0),
                            "face_code": face_code or None,
                            "face_name": face_name,
                        }
                    )
                continue

            hours = float(getattr(item, "hours", 0) or 0)
            if hours > 0:
                rows.append(
                    {
                        "operation_no": getattr(item, "operation_no", None),
                        "operation_name": getattr(item, "operation_name", None),
                        "sequence": getattr(item, "sequence", None),
                        "hours": hours,
                        "reserve_hours": float(getattr(item, "reserve_hours", 0) or 0),
                    }
                )
        return rows

    @staticmethod
    def _sum_process_plan_hours(operation_models: list[Any]) -> float:
        total = 0.0
        for item in operation_models:
            faces = list(getattr(item, "faces", []) or [])
            if faces:
                face_total = sum(float(getattr(face, "plan_hours", 0) or 0) for face in faces)
                total += face_total if face_total > 0 else float(getattr(item, "hours", 0) or 0)
            else:
                total += float(getattr(item, "hours", 0) or 0)
        return total

    @staticmethod
    def _build_process_route_text(operation_models: list[Any]) -> str | None:
        operation_names: list[str] = []
        seen_names: set[str] = set()
        for item in operation_models or []:
            operation_name = str(getattr(item, "operation_name", "") or "").strip()
            if not operation_name or operation_name in seen_names:
                continue
            seen_names.add(operation_name)
            operation_names.append(operation_name)
        return " -> ".join(operation_names) if operation_names else None

    @staticmethod
    def _unique_int_list(values: list[Any]) -> list[int]:
        result: list[int] = []
        seen: set[int] = set()
        for value in values or []:
            try:
                item = int(value)
            except (TypeError, ValueError):
                continue
            if item <= 0 or item in seen:
                continue
            seen.add(item)
            result.append(item)
        return result

    @classmethod
    async def _resolve_target_part_ids(
        cls,
        db: AsyncSession,
        generate_model: GenerateProductionPreplanOrderModel,
    ) -> list[int]:
        result: list[int] = []
        seen: set[int] = set()

        def add_part_id(value: Any) -> None:
            try:
                item = int(value)
            except (TypeError, ValueError):
                return
            if item <= 0 or item in seen:
                return
            seen.add(item)
            result.append(item)

        for target in generate_model.targets or []:
            if target.target_type == "part":
                add_part_id(target.part_id)
            elif target.target_type == "mold" and target.mold_id is not None:
                for part in await PartDao.get_part_list_by_mold_id(db, int(target.mold_id)):
                    add_part_id(part.id)
            elif target.target_type == "project" and target.project_no:
                rows = await ProductionPreplanOrderDao.get_preplan_candidates(
                    db,
                    ProductionPreplanCandidateQueryModel(project_no=target.project_no),
                )
                for row in rows:
                    add_part_id(row.get("part_id"))
        return result
