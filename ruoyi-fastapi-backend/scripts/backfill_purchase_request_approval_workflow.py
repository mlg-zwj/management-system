from __future__ import annotations

import argparse
import asyncio
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
BACKEND_DIR = SCRIPT_DIR.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from sqlalchemy import select

from config.database import AsyncSessionLocal
from module_admin.dao.purchase_request_dao import PurchaseRequestDao
from module_admin.dao.workflow_dao import WorkflowDao
from module_admin.entity.do.purchase_request_do import PurchaseRequest
from module_admin.entity.vo.workflow_vo import StartProcessModel
from module_admin.service.workflow_seed_service import WorkflowSeedService
from module_admin.service.workflow_service import WorkflowService


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description='Backfill legacy purchase_request.status=0 rows into workflow instances.')
    parser.add_argument('--dry-run', action='store_true', help='Only print what would be backfilled.')
    parser.add_argument('--limit', type=int, default=0, help='Only process the latest N legacy requests.')
    return parser.parse_args()


async def backfill_legacy_purchase_request_workflow(*, dry_run: bool, limit: int) -> int:
    async with AsyncSessionLocal() as db:
        await WorkflowSeedService.ensure_purchase_request_approval_process(db)

        query = (
            select(PurchaseRequest.id)
            .where(PurchaseRequest.status == 0, PurchaseRequest.is_deleted == 0)
            .order_by(PurchaseRequest.id.desc())
        )
        if limit > 0:
            query = query.limit(limit)

        request_ids = [int(row[0]) for row in (await db.execute(query)).all()]
        created_count = 0
        skipped_count = 0

        for request_id in request_ids:
            purchase_request = await PurchaseRequestDao.get_purchase_request_by_id(db, request_id)
            if not purchase_request:
                skipped_count += 1
                continue

            existing_instance = await WorkflowDao.get_process_instance_by_business(db, 'purchase_request', int(request_id))
            if existing_instance:
                skipped_count += 1
                continue

            start_data = StartProcessModel(
                process_code='purchase_request_approval',
                business_type='purchase_request',
                business_id=int(request_id),
                business_no=str(getattr(purchase_request, 'request_no', '') or ''),
                title=getattr(purchase_request, 'title', None) or f"采购申请审批-{getattr(purchase_request, 'request_no', '')}",
            )
            applicant_id = int(getattr(purchase_request, 'applicant_id', 0) or 0)
            applicant_name = getattr(purchase_request, 'applicant_name', None) or str(applicant_id or '系统')

            if dry_run:
                print(f"[DRY-RUN] will backfill request_id={request_id}, request_no={start_data.business_no}")
                created_count += 1
                continue

            instance = await WorkflowService.start_process_services(
                db,
                start_data,
                applicant_id,
                applicant_name,
            )
            await PurchaseRequestDao.edit_purchase_request_dao(
                db,
                {
                    'id': request_id,
                    'workflow_instance_id': instance.id,
                    'approval_status': 'pending',
                    'approval_comment': None,
                    'last_approval_time': None,
                },
            )
            created_count += 1

        if not dry_run:
            await db.commit()

        print(
            f"purchase_request approval workflow backfill finished: created={created_count}, skipped={skipped_count}, dry_run={dry_run}"
        )
        return 0


def main() -> int:
    args = parse_args()
    return asyncio.run(backfill_legacy_purchase_request_workflow(dry_run=args.dry_run, limit=max(int(args.limit or 0), 0)))


if __name__ == '__main__':
    raise SystemExit(main())
