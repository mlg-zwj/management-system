from __future__ import annotations

import asyncio
import json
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
    ProductionPreplanSchedulingDecisionModel,
    ProductionPreplanOrderSyncModel,
)
from module_admin.service.work_order_db_bridge_service import WorkOrderDbBridgeService
from utils.log_util import logger


class ProductionPreplanOrderService:
    """Production preplan order business service."""

    TERMINAL_STATUSES = {"converted", "discarded"}
    OPEN_STATUSES = {"pending_material", "preplanned"}
    DIRECT_CONVERT_BLOCKING_DECISIONS = {"needs_outsource", "mandatory_outsource", "blocked"}
    HEAT_TREATMENT_CODES = {"PTR", "ZKR", "SL", "CSL", "NH", "CJNH"}
    HEAT_TREATMENT_KEYWORDS = (
        "\u666e\u901a\u70ed\u5904\u7406",
        "\u70ed\u5904\u7406",
        "\u771f\u7a7a\u70ed\u5904\u7406",
        "\u6df1\u51b7",
        "\u6c2e\u5316",
    )

    @classmethod
    async def get_preplan_order_list_services(
        cls,
        db: AsyncSession,
        query_object: ProductionPreplanOrderPageQueryModel,
        is_page: bool = False,
    ) -> PageModel | list[ProductionPreplanOrderModel]:
        result = await ProductionPreplanOrderDao.get_preplan_order_list(db, query_object, is_page)
        if isinstance(result, PageModel):
            rows = await cls._apply_realtime_material_status(
                db,
                [ProductionPreplanOrderModel.model_validate(item) for item in result.rows],
            )
            result.rows = await cls._attach_operation_details(db, rows)
            return result
        rows = await cls._apply_realtime_material_status(
            db,
            [ProductionPreplanOrderModel.model_validate(item) for item in result],
        )
        return await cls._attach_operation_details(db, rows)

    @classmethod
    async def get_candidate_list_services(
        cls,
        db: AsyncSession,
        query_object: ProductionPreplanCandidateQueryModel,
    ) -> list[ProductionPreplanCandidateModel]:
        rows = await ProductionPreplanOrderDao.get_preplan_candidates(db, query_object)
        part_ids = [int(item["part_id"]) for item in rows if item.get("part_id") is not None]
        open_count_map = await ProductionPreplanOrderDao.get_open_preplan_counts_by_part_ids(db, part_ids)
        material_status_map = await cls._build_realtime_material_status_map(db, rows)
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
                        "materialStatus": material_status_map.get(part_id, "pending_material"),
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
                    material_status=candidate.material_status or "pending_material",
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
                "remote_sync_message": "已废弃，排产系统数据后台清理中" if has_remote_preplan else None,
                "discard_reason": discard_model.reason,
                "updated_by": operator_id,
            },
        )
        await db.commit()
        if has_remote_preplan and remote_delete_target:
            cls._schedule_remote_preplan_delete(remote_delete_target)

    @classmethod
    async def convert_preplan_order_services(
        cls,
        db: AsyncSession,
        preplan_order_id: int,
        operator_id: int | None = None,
    ) -> dict[str, Any]:
        return await cls.convert_preplan_orders_services(db, [preplan_order_id], operator_id)

    @classmethod
    async def convert_preplan_orders_services(
        cls,
        db: AsyncSession,
        preplan_order_ids: list[int],
        operator_id: int | None = None,
    ) -> dict[str, Any]:
        ids = sorted({int(item) for item in preplan_order_ids or [] if item is not None})
        if not ids:
            raise ServiceException(message="请选择需要转正式的预排产工单")
        rows = await ProductionPreplanOrderDao.get_list_by_ids(db, ids)
        if not rows:
            raise ServiceException(message="预排产工单不存在")

        invalid_rows: list[str] = []
        part_ids: list[int] = []
        for row in rows:
            row_no = str(getattr(row, "preplan_no", "") or getattr(row, "id", "") or "").strip()
            status = str(getattr(row, "status", "") or "").strip()
            decision = str(getattr(row, "scheduling_decision", "") or "").strip()
            if status == "discarded":
                invalid_rows.append(f"{row_no}已废弃")
                continue
            if status == "converted":
                invalid_rows.append(f"{row_no}已转正式")
                continue
            if decision in cls.DIRECT_CONVERT_BLOCKING_DECISIONS:
                summary = str(getattr(row, "scheduling_decision_summary", "") or "").strip()
                invalid_rows.append(f"{row_no}{summary or '排产决策不允许直接转正式'}")
                continue
            if getattr(row, "part_id", None) is None:
                invalid_rows.append(f"{row_no}缺少零件信息")
                continue
            part_ids.append(int(row.part_id))
        if invalid_rows:
            raise ServiceException(message="；".join(invalid_rows))
        if not part_ids:
            raise ServiceException(message="没有可转正式的预排产工单")

        from module_admin.entity.vo.work_order_vo import GenerateWorkOrderModel
        from module_admin.service.work_order_service import WorkOrderService

        return await WorkOrderService.generate_work_order_services(
            db,
            GenerateWorkOrderModel(part_ids=sorted(set(part_ids))),
            operator_id,
        )

    @classmethod
    async def sync_scheduling_decision_services(
        cls,
        db: AsyncSession,
        decision_model: ProductionPreplanSchedulingDecisionModel,
        operator_id: int | None = None,
    ) -> dict[str, Any]:
        row = None
        for value in (decision_model.preplan_no, decision_model.remote_demand_name):
            normalized_value = str(value or "").strip()
            if not normalized_value:
                continue
            row = await ProductionPreplanOrderDao.get_by_preplan_no_or_remote_demand_name(db, normalized_value)
            if row:
                break
        if not row:
            raise ServiceException(message="预排产工单不存在，无法同步排产决策")

        status = str(getattr(row, "status", "") or "").strip()
        if status in cls.TERMINAL_STATUSES:
            return {
                "updated": False,
                "preplanNo": getattr(row, "preplan_no", None),
                "status": status,
                "message": "预排产工单已终态，忽略排产决策同步",
            }

        decision = cls._normalize_scheduling_decision(decision_model)
        payload = decision_model.payload or {
            "decision": decision,
            "capacityStatus": decision_model.capacity_status,
            "hasOutsource": decision_model.has_outsource,
            "mandatoryOutsource": decision_model.mandatory_outsource,
            "outsourceSuggestionCount": decision_model.outsource_suggestion_count,
            "mandatoryOutsourceCount": decision_model.mandatory_outsource_count,
            "promotableTaskCount": decision_model.promotable_task_count,
            "summary": decision_model.summary,
            "blockedReason": decision_model.blocked_reason,
        }
        summary = cls._build_scheduling_decision_summary(decision_model, decision)
        update_payload = {
            "scheduling_session_id": str(decision_model.preplan_session_id or "").strip() or None,
            "scheduling_session_code": str(decision_model.preplan_session_code or "").strip() or None,
            "scheduling_decision": decision,
            "capacity_status": str(decision_model.capacity_status or decision or "").strip() or None,
            "outsource_decision_status": cls._resolve_outsource_decision_status(decision_model, decision),
            "outsource_suggestion_count": cls._safe_int(decision_model.outsource_suggestion_count),
            "mandatory_outsource_count": cls._safe_int(decision_model.mandatory_outsource_count),
            "promotable_task_count": cls._safe_int(decision_model.promotable_task_count),
            "scheduling_decision_summary": summary,
            "scheduling_decision_payload": json.dumps(payload, ensure_ascii=False, default=str),
            "scheduling_decision_at": datetime.now(),
            "updated_by": operator_id,
        }
        if status in cls.OPEN_STATUSES and status != "preplanned":
            update_payload["status"] = "preplanned"
        await ProductionPreplanOrderDao.update_preplan_order(db, int(row.id), update_payload)
        await db.commit()
        return {
            "updated": True,
            "preplanNo": getattr(row, "preplan_no", None),
            "decision": decision,
            "message": summary,
        }

    @classmethod
    async def sync_scheduling_decisions_services(
        cls,
        db: AsyncSession,
        decision_model: ProductionPreplanSchedulingDecisionModel,
        operator_id: int | None = None,
    ) -> dict[str, Any]:
        target_values = [
            str(value or "").strip()
            for value in [
                *(decision_model.preplan_nos or []),
                decision_model.preplan_no,
                decision_model.remote_demand_name,
            ]
            if str(value or "").strip()
        ]
        rows = await ProductionPreplanOrderDao.get_list_by_preplan_nos_or_remote_demand_names(db, target_values)
        if not rows:
            raise ServiceException(message="预排产工单不存在，无法同步排产决策")

        decision = cls._normalize_scheduling_decision(decision_model)
        payload = decision_model.payload or {
            "preplanNos": target_values,
            "decision": decision,
            "capacityStatus": decision_model.capacity_status,
            "hasOutsource": decision_model.has_outsource,
            "mandatoryOutsource": decision_model.mandatory_outsource,
            "outsourceSuggestionCount": decision_model.outsource_suggestion_count,
            "mandatoryOutsourceCount": decision_model.mandatory_outsource_count,
            "promotableTaskCount": decision_model.promotable_task_count,
            "summary": decision_model.summary,
            "blockedReason": decision_model.blocked_reason,
        }
        summary = cls._build_scheduling_decision_summary(decision_model, decision)
        base_update_payload = {
            "scheduling_session_id": str(decision_model.preplan_session_id or "").strip() or None,
            "scheduling_session_code": str(decision_model.preplan_session_code or "").strip() or None,
            "scheduling_decision": decision,
            "capacity_status": str(decision_model.capacity_status or decision or "").strip() or None,
            "outsource_decision_status": cls._resolve_outsource_decision_status(decision_model, decision),
            "outsource_suggestion_count": cls._safe_int(decision_model.outsource_suggestion_count),
            "mandatory_outsource_count": cls._safe_int(decision_model.mandatory_outsource_count),
            "promotable_task_count": cls._safe_int(decision_model.promotable_task_count),
            "scheduling_decision_summary": summary,
            "scheduling_decision_payload": json.dumps(payload, ensure_ascii=False, default=str),
            "scheduling_decision_at": datetime.now(),
            "updated_by": operator_id,
        }

        updated_preplan_nos: list[str] = []
        skipped_details: list[dict[str, Any]] = []
        for row in rows:
            status = str(getattr(row, "status", "") or "").strip()
            preplan_no = str(getattr(row, "preplan_no", "") or "").strip()
            if status in cls.TERMINAL_STATUSES:
                skipped_details.append({"preplanNo": preplan_no, "status": status})
                continue
            update_payload = dict(base_update_payload)
            if status in cls.OPEN_STATUSES and status != "preplanned":
                update_payload["status"] = "preplanned"
            await ProductionPreplanOrderDao.update_preplan_order(db, int(row.id), update_payload)
            updated_preplan_nos.append(preplan_no)

        await db.commit()
        return {
            "updated": bool(updated_preplan_nos),
            "updatedCount": len(updated_preplan_nos),
            "preplanNos": updated_preplan_nos,
            "skippedDetails": skipped_details,
            "decision": decision,
            "message": summary,
        }

    @classmethod
    async def mark_converted_by_work_orders(
        cls,
        db: AsyncSession,
        work_orders: list[Any],
        operator_id: int | None,
    ) -> dict[str, Any]:
        """Close open preplan orders when formal work orders are generated."""
        part_to_work_order: dict[int, Any] = {}
        for work_order in work_orders or []:
            part_id = getattr(work_order, "part_id", None)
            order_no = str(getattr(work_order, "order_no", "") or "").strip()
            if part_id is None or not order_no:
                continue
            part_to_work_order.setdefault(int(part_id), work_order)
        if not part_to_work_order:
            return {"convertedCount": 0, "remoteDeleteTargets": []}

        preplan_rows = await ProductionPreplanOrderDao.get_open_preplan_orders_by_part_ids(
            db,
            list(part_to_work_order.keys()),
        )
        remote_delete_targets: list[dict[str, Any]] = []
        converted_details: list[dict[str, Any]] = []
        for row in preplan_rows:
            part_id = getattr(row, "part_id", None)
            if part_id is None:
                continue
            work_order = part_to_work_order.get(int(part_id))
            if work_order is None:
                continue
            preplan_no = str(getattr(row, "preplan_no", "") or "").strip()
            await ProductionPreplanOrderDao.update_preplan_order(
                db,
                int(row.id),
                {
                    "status": "converted",
                    "converted_work_order_id": getattr(work_order, "id", None),
                    "converted_work_order_no": getattr(work_order, "order_no", None),
                    "remote_sync_message": "正式工单生成后自动关闭预排产工单，排产系统预排产数据后台清理中"
                    if cls._has_remote_preplan(row, preplan_no)
                    else None,
                    "updated_by": operator_id,
                },
            )
            converted_details.append(
                {
                    "preplanNo": preplan_no,
                    "workOrderNo": getattr(work_order, "order_no", None),
                    "partId": part_id,
                }
            )
            if cls._has_remote_preplan(row, preplan_no):
                target = cls._build_remote_delete_target(row, preplan_no)
                if target:
                    remote_delete_targets.append(target)

        return {
            "convertedCount": len(converted_details),
            "convertedDetails": converted_details,
            "remoteDeleteTargets": remote_delete_targets,
        }

    @classmethod
    def schedule_remote_preplan_delete_many(cls, targets: list[dict[str, Any]]) -> None:
        for target in targets or []:
            cls._schedule_remote_preplan_delete(target)

    @classmethod
    def _has_remote_preplan(cls, row: Any, preplan_no: str) -> bool:
        remote_sync_status = str(getattr(row, "remote_sync_status", "") or "").strip()
        return (
            bool(preplan_no)
            and (
                remote_sync_status == "synced"
                or bool(str(getattr(row, "remote_demand_name", "") or "").strip())
                or str(getattr(row, "status", "") or "").strip() == "preplanned"
            )
        )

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

    @classmethod
    async def _attach_operation_details(
        cls,
        db: AsyncSession,
        rows: list[ProductionPreplanOrderModel],
    ) -> list[ProductionPreplanOrderModel]:
        process_ids = sorted(
            {
                int(item.process_id)
                for item in rows
                if getattr(item, "process_id", None) is not None
            }
        )
        operation_map: dict[int, list[Any]] = {}
        for process_id in process_ids:
            operation_map[process_id] = await ProcessDao.get_process_operations(db, process_id)

        for row in rows:
            try:
                process_id = int(row.process_id) if row.process_id is not None else None
            except (TypeError, ValueError):
                process_id = None
            operations = operation_map.get(process_id or 0, [])
            row.operation_details = cls._build_preplan_operation_details(row, operations)
        return rows

    @classmethod
    def _build_preplan_operation_details(cls, row: ProductionPreplanOrderModel, operations: list[Any]) -> list[dict[str, Any]]:
        decision_payload = cls._parse_scheduling_decision_payload(getattr(row, "scheduling_decision_payload", None))
        outsource_items = cls._decision_outsource_items(decision_payload)
        task_items = cls._decision_task_items(decision_payload)
        details: list[dict[str, Any]] = []

        for index, operation in enumerate(operations or [], start=1):
            faces = list(getattr(operation, "faces", []) or [])
            if faces:
                for face_index, face in enumerate(faces, start=1):
                    detail = cls._build_single_operation_detail(
                        row,
                        operation,
                        outsource_items,
                        task_items,
                        sequence=getattr(face, "sequence", None) or getattr(operation, "sequence", None) or index,
                        face_name=getattr(face, "face_name", None),
                        face_code=getattr(face, "face_code", None),
                        plan_hours=float(getattr(face, "plan_hours", 0) or 0),
                        reserve_hours=float(getattr(face, "reserve_hours", 0) or getattr(operation, "reserve_hours", 0) or 0),
                    )
                    detail["rowKey"] = f"{getattr(row, 'id', '')}-{index}-{face_index}"
                    details.append(detail)
                continue

            detail = cls._build_single_operation_detail(
                row,
                operation,
                outsource_items,
                task_items,
                sequence=getattr(operation, "sequence", None) or index,
                plan_hours=float(getattr(operation, "hours", 0) or 0),
                reserve_hours=float(getattr(operation, "reserve_hours", 0) or 0),
            )
            detail["rowKey"] = f"{getattr(row, 'id', '')}-{index}"
            details.append(detail)
        return details

    @classmethod
    def _build_single_operation_detail(
        cls,
        row: ProductionPreplanOrderModel,
        operation: Any,
        outsource_items: list[dict[str, Any]],
        task_items: list[dict[str, Any]],
        *,
        sequence: Any,
        face_name: Any = None,
        face_code: Any = None,
        plan_hours: float = 0,
        reserve_hours: float = 0,
    ) -> dict[str, Any]:
        operation_no = str(getattr(operation, "operation_no", "") or "").strip()
        parent_name = str(getattr(operation, "operation_name", "") or "").strip()
        face_label = str(face_name or "").strip()
        operation_name = f"{parent_name} {face_label}".strip() if face_label else parent_name
        matched_task = cls._match_operation_payload_item(row, operation_no, operation_name, task_items, parent_name)
        matched_outsource = cls._match_operation_payload_item(row, operation_no, operation_name, outsource_items, parent_name)
        is_heat_treatment = cls._is_heat_treatment_operation(operation_no, operation_name)

        outsource_type = ""
        outsource_reason = ""
        if is_heat_treatment:
            outsource_type = "mandatory_outsource"
            outsource_reason = "\u70ed\u5904\u7406\u5de5\u5e8f\u5fc5\u5b9a\u59d4\u5916"
        if matched_outsource:
            outsource_reason = str(matched_outsource.get("reason") or outsource_reason or "").strip()
            if not outsource_type:
                row_decision = str(getattr(row, "scheduling_decision", "") or "").strip().lower()
                outsource_type = "mandatory_outsource" if row_decision == "mandatory_outsource" else "needs_outsource"

        task_outsourced = bool(matched_task.get("isOutsourced") or matched_task.get("is_outsourced")) if matched_task else False
        task_suggested = bool(matched_task.get("suggestOutsource") or matched_task.get("suggest_outsource")) if matched_task else False
        if task_outsourced and not outsource_type:
            outsource_type = "mandatory_outsource"
        elif task_suggested and not outsource_type:
            outsource_type = "needs_outsource"

        return {
            "sequence": sequence,
            "operationNo": operation_no,
            "operationName": operation_name,
            "parentOperationName": parent_name,
            "faceCode": str(face_code or "").strip(),
            "faceName": face_label,
            "planHours": plan_hours,
            "reserveHours": reserve_hours,
            "scheduleStart": cls._first_present(matched_task, "startdate", "startDate", "recommendedStartdate", "recommended_startdate"),
            "scheduleEnd": cls._first_present(matched_task, "enddate", "endDate", "recommendedEnddate", "recommended_enddate"),
            "scheduleStatus": cls._resolve_operation_schedule_status(row, matched_task),
            "outsourceType": outsource_type,
            "outsourceReason": outsource_reason or cls._first_present(matched_task, "outsourceReason", "outsource_reason", "recommendedResourceReason", "recommended_resource_reason") or "",
        }

    @classmethod
    def _parse_scheduling_decision_payload(cls, raw_payload: Any) -> dict[str, Any]:
        if isinstance(raw_payload, dict):
            return raw_payload
        if not raw_payload:
            return {}
        try:
            parsed = json.loads(str(raw_payload))
        except Exception:
            return {}
        return parsed if isinstance(parsed, dict) else {}

    @classmethod
    def _decision_payload_body(cls, parsed_payload: dict[str, Any]) -> dict[str, Any]:
        body = parsed_payload.get("payload")
        return body if isinstance(body, dict) else parsed_payload

    @classmethod
    def _decision_outsource_items(cls, parsed_payload: dict[str, Any]) -> list[dict[str, Any]]:
        body = cls._decision_payload_body(parsed_payload)
        values = body.get("outsourceItems") or body.get("outsource_items") or parsed_payload.get("outsourceItems") or []
        return [dict(item) for item in values if isinstance(item, dict)]

    @classmethod
    def _decision_task_items(cls, parsed_payload: dict[str, Any]) -> list[dict[str, Any]]:
        body = cls._decision_payload_body(parsed_payload)
        values = body.get("tasks") or body.get("taskItems") or body.get("task_items") or []
        return [dict(item) for item in values if isinstance(item, dict)]

    @classmethod
    def _match_operation_payload_item(
        cls,
        row: ProductionPreplanOrderModel,
        operation_no: str,
        operation_name: str,
        items: list[dict[str, Any]],
        parent_operation_name: str = "",
    ) -> dict[str, Any]:
        operation_tokens = [
            operation_no,
            operation_name,
            parent_operation_name,
            f"{getattr(row, 'part_no', '')} {operation_name}",
            f"{getattr(row, 'part_no', '')} {parent_operation_name}",
            f"{getattr(row, 'part_no', '')} / {operation_name}",
            f"{getattr(row, 'part_no', '')} / {parent_operation_name}",
        ]
        normalized_tokens = [cls._normalize_match_text(item) for item in operation_tokens if cls._normalize_match_text(item)]
        for item in items:
            target_texts = [
                item.get("targetCode"),
                item.get("target_code"),
                item.get("targetName"),
                item.get("target_name"),
                item.get("operation"),
                item.get("operationId"),
                item.get("operation_id"),
                item.get("operationKey"),
                item.get("operation_key"),
            ]
            normalized_targets = [cls._normalize_match_text(value) for value in target_texts if cls._normalize_match_text(value)]
            for token in normalized_tokens:
                if any(token == target or token in target or target in token for target in normalized_targets):
                    return item
        return {}

    @staticmethod
    def _normalize_match_text(value: Any) -> str:
        return "".join(str(value or "").strip().lower().split())

    @classmethod
    def _is_heat_treatment_operation(cls, operation_no: Any, operation_name: Any) -> bool:
        code = str(operation_no or "").strip().upper()
        if code in cls.HEAT_TREATMENT_CODES:
            return True
        text = str(operation_name or "").strip()
        return any(keyword and keyword in text for keyword in cls.HEAT_TREATMENT_KEYWORDS)

    @staticmethod
    def _first_present(source: dict[str, Any] | None, *keys: str) -> Any:
        if not source:
            return None
        for key in keys:
            value = source.get(key)
            if value not in (None, ""):
                return value
        return None

    @classmethod
    def _resolve_operation_schedule_status(cls, row: ProductionPreplanOrderModel, task_item: dict[str, Any]) -> str:
        decision = str(getattr(row, "scheduling_decision", "") or "").strip().lower()
        if not decision:
            return "pending"
        if task_item:
            if bool(task_item.get("isOutsourced") or task_item.get("is_outsourced")):
                return "outsourced"
            if bool(task_item.get("suggestOutsource") or task_item.get("suggest_outsource")):
                return "suggest_outsource"
            if cls._first_present(task_item, "startdate", "startDate", "recommendedStartdate", "recommended_startdate"):
                return "scheduled"
        if decision == "capacity_ok":
            return "scheduled"
        if decision in cls.DIRECT_CONVERT_BLOCKING_DECISIONS:
            return "need_review"
        return "pending"

    @classmethod
    async def _apply_realtime_material_status(
        cls,
        db: AsyncSession,
        rows: list[ProductionPreplanOrderModel],
    ) -> list[ProductionPreplanOrderModel]:
        status_rows = [
            {
                "part_id": item.part_id,
                "mold_id": item.mold_id,
                "quantity": item.quantity,
            }
            for item in rows
            if item.part_id is not None
        ]
        material_status_map = await cls._build_realtime_material_status_map(db, status_rows)
        for item in rows:
            if item.part_id is None:
                continue
            item.material_status = material_status_map.get(int(item.part_id), item.material_status or "pending_material")
        return rows

    @classmethod
    async def _build_realtime_material_status_map(
        cls,
        db: AsyncSession,
        rows: list[dict[str, Any]],
    ) -> dict[int, str]:
        part_ids = cls._unique_int_list([item.get("part_id") for item in rows])
        mold_ids = cls._unique_int_list([item.get("mold_id") for item in rows])
        if not part_ids:
            return {}

        from module_admin.dao.bom_dao import BomDao
        from module_admin.service.work_order_service import WorkOrderService

        part_boms = await BomDao.get_boms_by_part_ids(db, part_ids)
        common_mold_boms = await BomDao.get_common_boms_by_mold_ids(db, mold_ids)
        part_requirements = await WorkOrderService._list_material_requirements_for_work_order_context(
            db,
            part_ids,
            mold_ids,
        )
        part_bom_map, mold_bom_map = WorkOrderService._build_bom_maps_from_rows(part_boms, common_mold_boms)
        part_requirement_map = WorkOrderService._build_requirement_map_from_rows(part_requirements)
        bom_source_pool_map = await WorkOrderService._build_bom_source_pool_map(db, part_boms + common_mold_boms)
        requirement_source_pool_map = await WorkOrderService._build_requirement_source_pool_map(db, part_requirements)

        result: dict[int, str] = {}
        for row in rows:
            try:
                part_id = int(row.get("part_id") or 0)
            except (TypeError, ValueError):
                continue
            if part_id <= 0:
                continue
            try:
                mold_id = int(row.get("mold_id")) if row.get("mold_id") is not None else None
            except (TypeError, ValueError):
                mold_id = None
            try:
                remaining_quantity = max(int(float(row.get("quantity") or 0)), 0)
            except (TypeError, ValueError):
                remaining_quantity = 0

            selected_demands = WorkOrderService._build_material_demands(
                selected_boms=WorkOrderService._select_boms_for_part(part_id, mold_id, part_bom_map, mold_bom_map),
                selected_requirements=WorkOrderService._select_requirements_for_part(part_id, part_requirement_map),
            )
            demand_count, shortage_item_count, _total_shortage_quantity = WorkOrderService._summarize_material_demand_status(
                selected_demands=selected_demands,
                bom_source_pool_map=bom_source_pool_map,
                requirement_source_pool_map=requirement_source_pool_map,
            )
            simulated_plan_quantity = WorkOrderService._calculate_simulated_plan_quantity(
                remaining_quantity=remaining_quantity,
                selected_demands=selected_demands,
                bom_source_pool_map=bom_source_pool_map,
                requirement_source_pool_map=requirement_source_pool_map,
            )
            result[part_id] = cls._resolve_material_status(
                demand_count=demand_count,
                shortage_item_count=shortage_item_count,
                simulated_plan_quantity=simulated_plan_quantity,
                remaining_quantity=remaining_quantity,
            )
        return result

    @staticmethod
    def _resolve_material_status(
        *,
        demand_count: int,
        shortage_item_count: int,
        simulated_plan_quantity: int,
        remaining_quantity: int,
    ) -> str:
        if demand_count <= 0:
            return "pending_material"
        if shortage_item_count <= 0:
            return "arrived"
        if remaining_quantity > 0 and simulated_plan_quantity > 0:
            return "partial"
        return "pending_material"

    @classmethod
    def _normalize_scheduling_decision(cls, decision_model: ProductionPreplanSchedulingDecisionModel) -> str:
        raw_decision = str(decision_model.decision or decision_model.capacity_status or "").strip().lower()
        if raw_decision in {"capacity_ok", "ok", "accepted", "can_promote", "promotable"}:
            return "capacity_ok"
        if raw_decision in {"mandatory_outsource", "must_outsource"}:
            return "mandatory_outsource"
        if raw_decision in {"needs_outsource", "outsource", "suggest_outsource"}:
            return "needs_outsource"
        if raw_decision in {"blocked", "failed", "error", "no_capacity"}:
            return "blocked"
        if decision_model.mandatory_outsource or cls._safe_int(decision_model.mandatory_outsource_count) > 0:
            return "mandatory_outsource"
        if decision_model.has_outsource or cls._safe_int(decision_model.outsource_suggestion_count) > 0:
            return "needs_outsource"
        return "capacity_ok"

    @classmethod
    def _resolve_outsource_decision_status(
        cls,
        decision_model: ProductionPreplanSchedulingDecisionModel,
        decision: str,
    ) -> str:
        if decision == "mandatory_outsource":
            return "mandatory"
        if decision == "needs_outsource":
            return "pending_approval"
        if decision == "blocked":
            return "blocked"
        return "none"

    @classmethod
    def _build_scheduling_decision_summary(
        cls,
        decision_model: ProductionPreplanSchedulingDecisionModel,
        decision: str,
    ) -> str:
        explicit_summary = str(decision_model.summary or decision_model.blocked_reason or "").strip()
        if explicit_summary:
            return explicit_summary
        if decision == "capacity_ok":
            return "本厂产能可承接，可按物料齐套结果转正式工单"
        if decision == "mandatory_outsource":
            return "存在必定委外工序，需先走人工审批"
        if decision == "needs_outsource":
            return "存在建议委外内容，需先走人工审批"
        if decision == "blocked":
            return "预排产存在阻塞，暂不可直接转正式"
        return "排产系统已同步预排产决策"

    @staticmethod
    def _safe_int(value: Any) -> int:
        try:
            return int(value or 0)
        except (TypeError, ValueError):
            return 0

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
