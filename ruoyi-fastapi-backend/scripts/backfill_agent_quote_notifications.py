"""为已有报价补写 entrust_agent_notifications（一次性修复脚本）。"""
from __future__ import annotations

import asyncio
import sys
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from sqlalchemy import select

from config.database import AsyncSessionLocal
from module_entrust.entity.do.entrust_do import (
    EntrustInvitation,
    EntrustOutsourceRequest,
    EntrustProject,
    EntrustQuotation,
    EntrustSupplier,
    EntrustAgentNotification,
)
from module_entrust.service.inquiry_service import InquiryService


async def main() -> None:
    async with AsyncSessionLocal() as db:
        rows = (
            await db.execute(
                select(EntrustQuotation, EntrustInvitation, EntrustOutsourceRequest)
                .join(EntrustInvitation, EntrustQuotation.invitation_id == EntrustInvitation.id)
                .join(EntrustOutsourceRequest, EntrustInvitation.request_id == EntrustOutsourceRequest.id)
                .where(EntrustInvitation.status == "quoted")
                .order_by(EntrustQuotation.submitted_at.desc())
                .limit(50)
            )
        ).all()

        existing_quote_ids = {
            int(row)
            for row in (
                await db.execute(
                    select(EntrustAgentNotification.payload["quotationId"].astext).where(
                        EntrustAgentNotification.notification_type == "quotation_submitted",
                    )
                )
            ).scalars().all()
            if row and str(row).isdigit()
        }

        created = 0
        for quote, invitation, inquiry in rows:
            if int(quote.id) in existing_quote_ids:
                continue
            await InquiryService._create_agent_notification_for_quote(
                db,
                inquiry=inquiry,
                invitation=invitation,
                quote=quote,
                unit_price=quote.unit_price,
            )
            created += 1
            project = (
                await db.execute(select(EntrustProject).where(EntrustProject.id == inquiry.project_id))
            ).scalar_one_or_none()
            supplier = (
                await db.execute(select(EntrustSupplier).where(EntrustSupplier.id == invitation.supplier_id))
            ).scalar_one_or_none()
            print(
                f"backfilled quote={quote.id} inquiry={inquiry.id} "
                f"project={project.project_no if project else '-'} "
                f"supplier={supplier.name if supplier else invitation.supplier_id}"
            )

        count = (await db.execute(select(EntrustAgentNotification.id))).all()
        print(f"done: created={created}, total_notifications={len(count)}")


if __name__ == "__main__":
    asyncio.run(main())
