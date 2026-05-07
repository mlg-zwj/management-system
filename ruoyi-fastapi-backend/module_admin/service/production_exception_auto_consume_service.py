import asyncio
from typing import Any

from config.database import AsyncSessionLocal
from config.get_scheduler import SchedulerUtil
from exceptions.exception import ServiceException
from module_admin.dao.production_exception_dao import ProductionExceptionDao
from module_admin.dao.work_order_dao import WorkOrderDao
from module_admin.service.work_order_service import WorkOrderService
from utils.log_util import logger


class ProductionExceptionAutoConsumeService:
    HANDLE_TYPE = 'work_order_reschedule'
    AUTO_HANDLER = '系统自动处理'
    CLAIM_RESOLUTION = '已自动进入工单重排处理中'
    POLL_INTERVAL_SECONDS = 10.0
    BATCH_SIZE = 20

    _task: asyncio.Task | None = None
    _stop_event: asyncio.Event | None = None

    @classmethod
    async def start_polling(cls) -> None:
        if cls._task and not cls._task.done():
            return
        cls._stop_event = asyncio.Event()
        cls._task = asyncio.create_task(cls._poll_loop())

    @classmethod
    async def stop_polling(cls) -> None:
        if cls._stop_event:
            cls._stop_event.set()
        if cls._task:
            cls._task.cancel()
            try:
                await cls._task
            except asyncio.CancelledError:
                pass
        cls._task = None
        cls._stop_event = None

    @classmethod
    async def _poll_loop(cls) -> None:
        logger.info('生产异常自动消费任务已启动')
        while True:
            try:
                if SchedulerUtil._is_leader:
                    await cls.consume_once()
            except asyncio.CancelledError:
                raise
            except Exception as exc:
                logger.exception(f'生产异常自动消费轮询异常: {exc}')

            if not cls._stop_event:
                await asyncio.sleep(cls.POLL_INTERVAL_SECONDS)
                continue
            try:
                await asyncio.wait_for(cls._stop_event.wait(), timeout=cls.POLL_INTERVAL_SECONDS)
                break
            except asyncio.TimeoutError:
                continue

    @classmethod
    async def consume_once(cls) -> dict[str, int]:
        async with AsyncSessionLocal() as db:
            candidates = await ProductionExceptionDao.get_pending_auto_consume_exceptions(
                db,
                handle_type=cls.HANDLE_TYPE,
                limit=cls.BATCH_SIZE,
            )

        scanned_count = len(candidates)
        claimed_count = 0
        success_count = 0
        failure_count = 0

        for item in candidates:
            exception_id = getattr(item, 'id', None)
            if exception_id is None:
                continue
            claimed, succeeded = await cls._claim_and_process_exception_by_id(int(exception_id))
            if not claimed:
                continue
            claimed_count += 1
            if succeeded:
                success_count += 1
            else:
                failure_count += 1

        return {
            'scannedCount': scanned_count,
            'claimedCount': claimed_count,
            'successCount': success_count,
            'failureCount': failure_count,
        }

    @classmethod
    async def _claim_and_process_exception_by_id(cls, exception_id: int) -> tuple[bool, bool]:
        async with AsyncSessionLocal() as db:
            claimed = await ProductionExceptionDao.claim_production_exception_for_auto_processing(
                db,
                exception_id=exception_id,
                handle_type=cls.HANDLE_TYPE,
                handler=cls.AUTO_HANDLER,
                resolution=cls.CLAIM_RESOLUTION,
            )
            if not claimed:
                await db.rollback()
                return False, False

            await db.commit()
            exception_row = await ProductionExceptionDao.get_production_exception_by_id(db, exception_id)
            if not exception_row:
                logger.warning(f'自动消费异常记录未找到: id={exception_id}')
                return True, False

            succeeded = await cls._process_claimed_exception(db, exception_row)
            return True, succeeded

    @classmethod
    async def _process_claimed_exception(cls, db: Any, exception_row: Any) -> bool:
        exception_id = int(getattr(exception_row, 'id'))
        work_order_id = getattr(exception_row, 'work_order_id', None)
        work_id = str(getattr(exception_row, 'work_id', '') or '').strip()
        part_id = str(getattr(exception_row, 'part_id', '') or '').strip() or None
        description = str(getattr(exception_row, 'description', '') or '').strip() or None

        try:
            source_work_order = None
            if work_order_id not in (None, ''):
                try:
                    source_work_order = await WorkOrderDao.get_work_order_by_id(db, int(work_order_id))
                except (TypeError, ValueError):
                    source_work_order = None
            if source_work_order is None and work_id:
                source_work_order = await WorkOrderDao.get_work_order_by_order_no(db, work_id)
            if not source_work_order or getattr(source_work_order, 'id', None) is None:
                raise ServiceException(message=f'自动重排失败：未找到工单 {work_id}')

            result = await WorkOrderService.auto_reschedule_work_order_services(
                db,
                order_id=int(source_work_order.id),
                request_reason=description,
                target_part_no=part_id,
            )
            success_resolution = cls._build_success_resolution(work_id, result)
            await ProductionExceptionDao.edit_production_exception_dao(
                db,
                exception_id,
                {
                    'handler': cls.AUTO_HANDLER,
                    'resolution': success_resolution,
                },
            )
            await db.commit()
            logger.info(f'生产异常自动消费成功: exception_id={exception_id}, work_id={work_id}')
            return True
        except ServiceException as exc:
            await db.rollback()
            failure_resolution = cls._build_failure_resolution(exc.message)
            await ProductionExceptionDao.edit_production_exception_dao(
                db,
                exception_id,
                {
                    'handler': cls.AUTO_HANDLER,
                    'resolution': failure_resolution,
                },
            )
            await db.commit()
            logger.warning(f'生产异常自动消费失败: exception_id={exception_id}, work_id={work_id}, reason={exc.message}')
            return False
        except Exception as exc:
            await db.rollback()
            failure_resolution = cls._build_failure_resolution(str(exc))
            await ProductionExceptionDao.edit_production_exception_dao(
                db,
                exception_id,
                {
                    'handler': cls.AUTO_HANDLER,
                    'resolution': failure_resolution,
                },
            )
            await db.commit()
            logger.exception(f'生产异常自动消费异常: exception_id={exception_id}, work_id={work_id}, error={exc}')
            return False

    @classmethod
    def _build_success_resolution(cls, work_id: str, result: dict[str, Any]) -> str:
        generated_work_order_count = int(result.get('generatedWorkOrderCount') or 0)
        generated_part_count = int(result.get('generatedPartCount') or 0)
        skipped_part_count = int(result.get('skippedPartCount') or 0)
        generated_order_nos = cls._extract_generated_order_nos(result)
        generated_order_text = f'；新工单号：{", ".join(generated_order_nos)}' if generated_order_nos else ''
        return (
            f'已自动触发工单重排，原工单 {work_id} 已进入重排；'
            f'新工单 {generated_work_order_count} 张，涉及零件 {generated_part_count} 个，'
            f'跳过零件 {skipped_part_count} 个，待人工确认关闭{generated_order_text}'
        )

    @classmethod
    def _build_failure_resolution(cls, reason: str | None) -> str:
        normalized_reason = str(reason or '').strip() or '未知原因'
        return f'已自动进入工单重排处理中，但自动下达失败：{normalized_reason}'

    @classmethod
    def _extract_generated_order_nos(cls, result: dict[str, Any]) -> list[str]:
        generated_details = result.get('generatedDetails') or []
        order_nos: list[str] = []
        seen: set[str] = set()
        for item in generated_details:
            order_no = str(item.get('orderNo') or '').strip()
            if not order_no or order_no in seen:
                continue
            seen.add(order_no)
            order_nos.append(order_no)
        return order_nos
