# Purchase Approval Backend Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build the first backend slice of purchase approval so purchase requests automatically enter role-based workflow approval and approvers can list, inspect, approve, reject, and resubmit rejected purchase requests.

**Architecture:** Reuse the existing workflow engine as the approval backbone and add a purchase-domain adapter layer around `purchase_request`. Keep procurement main-flow state separate from approval status by persisting workflow instance linkage and approval result fields on the purchase request header, then expose purchase-specific approval APIs under `/purchase/approval`.

**Tech Stack:** FastAPI, SQLAlchemy async ORM, existing `workflow` service/DAO, unittest with `AsyncMock`, PostgreSQL-backed models

---

### Task 1: Extend Purchase Request Models For Approval Metadata

**Files:**
- Modify: `d:\wzd\111\management-system\ruoyi-fastapi-backend\module_admin\entity\do\purchase_request_do.py`
- Modify: `d:\wzd\111\management-system\ruoyi-fastapi-backend\module_admin\entity\vo\purchase_request_vo.py`
- Test: `d:\wzd\111\management-system\ruoyi-fastapi-backend\tests\test_purchase_request_service.py`

- [ ] **Step 1: Write the failing test**

Add this test to `test_purchase_request_service.py`:

```python
    async def test_add_purchase_request_starts_workflow_and_sets_pending_approval_fields(self):
        db = SimpleNamespace(commit=AsyncMock())
        purchase_request = SimpleNamespace(
            request_no='PR202605080001',
            status=0,
            applicant_name='张三',
            created_by=12,
            id=3001,
        )
        request_model = SimpleNamespace(
            request_no=None,
            status=None,
            applicant_name='张三',
            created_by=12,
            title='测试采购申请',
        )

        with (
            patch(
                'module_admin.service.purchase_request_service.PurchaseRequestService.generate_request_no',
                AsyncMock(return_value='PR202605080001'),
            ),
            patch(
                'module_admin.service.purchase_request_service.PurchaseRequestDao.add_purchase_request_dao',
                AsyncMock(return_value=purchase_request),
            ),
            patch(
                'module_admin.service.purchase_request_service.WorkflowService.start_process_services',
                AsyncMock(return_value=SimpleNamespace(id=9001)),
            ) as start_process,
            patch(
                'module_admin.service.purchase_request_service.PurchaseRequestDao.edit_purchase_request_dao',
                AsyncMock(),
            ) as edit_request,
            patch(
                'module_admin.service.purchase_request_service.MessageCenterService.create_business_trace',
                AsyncMock(),
            ),
        ):
            result = await PurchaseRequestService.add_purchase_request_services(db, request_model)

        self.assertEqual(result, 3001)
        start_process.assert_awaited_once()
        edit_request.assert_awaited_once()
        self.assertEqual(request_model.status, 0)
```

- [ ] **Step 2: Run test to verify it fails**

Run:

```powershell
python -m pytest tests/test_purchase_request_service.py -k starts_workflow_and_sets_pending_approval_fields -v
```

Expected: FAIL because `WorkflowService` is not imported in `purchase_request_service` and the approval metadata update path does not exist yet.

- [ ] **Step 3: Write minimal implementation**

Update `purchase_request_do.py` to add:

```python
    workflow_instance_id = Column(BigInteger, nullable=True, comment="Workflow instance ID")
    approval_status = Column(String(32), nullable=True, comment="Approval status")
    approval_comment = Column(Text, nullable=True, comment="Latest approval comment")
    last_approval_time = Column(DateTime, nullable=True, comment="Latest approval action time")
```

Update `purchase_request_vo.py` to add:

```python
    workflow_instance_id: int | None = Field(default=None, description="Workflow instance ID")
    approval_status: str | None = Field(default=None, description="Approval status")
    approval_comment: str | None = Field(default=None, description="Latest approval comment")
    last_approval_time: datetime | None = Field(default=None, description="Latest approval action time")
```

Update `purchase_request_service.py` imports and `add_purchase_request_services` with:

```python
from module_admin.entity.vo.workflow_vo import StartProcessModel
from module_admin.service.workflow_service import WorkflowService
```

and inside `add_purchase_request_services` after creating the request:

```python
        start_data = StartProcessModel(
            process_code='purchase_request_approval',
            business_type='purchase_request',
            business_id=int(purchase_request_id),
            business_no=db_purchase_request.request_no,
            title=db_purchase_request.title or f'采购申请审批-{db_purchase_request.request_no}',
        )
        instance = await WorkflowService.start_process_services(
            db,
            start_data,
            int(purchase_request.applicant_id or purchase_request.created_by or 0),
            purchase_request.applicant_name or str(purchase_request.created_by or '系统'),
        )
        await PurchaseRequestDao.edit_purchase_request_dao(
            db,
            {
                'id': purchase_request_id,
                'workflow_instance_id': instance.id,
                'approval_status': 'pending',
                'approval_comment': None,
                'last_approval_time': None,
            }
        )
```

- [ ] **Step 4: Run test to verify it passes**

Run:

```powershell
python -m pytest tests/test_purchase_request_service.py -k starts_workflow_and_sets_pending_approval_fields -v
```

Expected: PASS

- [ ] **Step 5: Commit**

```powershell
git add ruoyi-fastapi-backend/module_admin/entity/do/purchase_request_do.py ruoyi-fastapi-backend/module_admin/entity/vo/purchase_request_vo.py ruoyi-fastapi-backend/module_admin/service/purchase_request_service.py ruoyi-fastapi-backend/tests/test_purchase_request_service.py
git commit -m "feat: link purchase requests to workflow approval"
```

### Task 2: Add Workflow Hook For Purchase Approval Outcome

**Files:**
- Create: `d:\wzd\111\management-system\ruoyi-fastapi-backend\module_admin\service\purchase_approval_hook_service.py`
- Modify: `d:\wzd\111\management-system\ruoyi-fastapi-backend\module_admin\service\workflow_service.py`
- Test: `d:\wzd\111\management-system\ruoyi-fastapi-backend\tests\test_purchase_approval_hook_service.py`

- [ ] **Step 1: Write the failing test**

Create `test_purchase_approval_hook_service.py` with:

```python
import sys
import types
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from sqlalchemy.orm import DeclarativeBase

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))


class _TestBase(DeclarativeBase):
    pass


config_database_stub = types.ModuleType('config.database')
config_database_stub.Base = _TestBase
sys.modules['config.database'] = config_database_stub

message_center_service_stub = types.ModuleType('module_admin.service.message_center_service')
message_center_service_stub.MessageCenterService = types.SimpleNamespace(create_business_trace=AsyncMock())
sys.modules['module_admin.service.message_center_service'] = message_center_service_stub

from module_admin.service.purchase_approval_hook_service import PurchaseApprovalHookService


class PurchaseApprovalHookServiceTestCase(unittest.IsolatedAsyncioTestCase):
    async def test_on_rejected_keeps_stage_pending_and_sets_rejected_status(self):
        db = SimpleNamespace()
        request = SimpleNamespace(id=18, request_no='PR18', status=0)

        with (
            patch(
                'module_admin.service.purchase_approval_hook_service.PurchaseRequestDao.get_purchase_request_by_id',
                AsyncMock(return_value=request),
            ),
            patch(
                'module_admin.service.purchase_approval_hook_service.PurchaseRequestDao.edit_purchase_request_dao',
                AsyncMock(),
            ) as edit_request,
            patch(
                'module_admin.service.purchase_approval_hook_service.MessageCenterService.create_business_trace',
                AsyncMock(),
            ),
        ):
            await PurchaseApprovalHookService.on_rejected(db, 18, '资料不全', 7, '李主管')

        update_dict = edit_request.await_args.args[1]
        assert update_dict['status'] == 0
        assert update_dict['approval_status'] == 'rejected'
        assert update_dict['approval_comment'] == '资料不全'
```

- [ ] **Step 2: Run test to verify it fails**

Run:

```powershell
python -m pytest tests/test_purchase_approval_hook_service.py -v
```

Expected: FAIL because `purchase_approval_hook_service.py` does not exist.

- [ ] **Step 3: Write minimal implementation**

Create `purchase_approval_hook_service.py`:

```python
from datetime import datetime

from module_admin.dao.purchase_request_dao import PurchaseRequestDao
from module_admin.service.message_center_service import MessageCenterService


class PurchaseApprovalHookService:
    @classmethod
    async def on_approved(cls, db, purchase_request_id: int, comment: str | None, operator_id: int, operator_name: str):
        purchase_request = await PurchaseRequestDao.get_purchase_request_by_id(db, purchase_request_id)
        if not purchase_request:
            raise ValueError('采购申请不存在')
        await PurchaseRequestDao.edit_purchase_request_dao(
            db,
            {
                'id': purchase_request_id,
                'status': 1,
                'approval_status': 'approved',
                'approval_comment': comment,
                'approval_id': operator_id,
                'approval_name': operator_name,
                'approval_time': datetime.now(),
                'last_approval_time': datetime.now(),
            }
        )
        await MessageCenterService.create_business_trace(
            db,
            title=f'采购申请审批通过-{purchase_request.request_no}',
            content=f'{operator_name} 审批通过了采购申请 {purchase_request.request_no}。',
            module_name='采购申请',
            business_type='purchase_request',
            business_id=int(purchase_request_id),
            business_no=purchase_request.request_no,
            operator_name=operator_name,
            operation_type='approve',
            operation_type_label='审批通过',
            operation_status='approved',
            operation_status_label='已通过',
            message_type='approval',
        )

    @classmethod
    async def on_rejected(cls, db, purchase_request_id: int, comment: str | None, operator_id: int, operator_name: str):
        purchase_request = await PurchaseRequestDao.get_purchase_request_by_id(db, purchase_request_id)
        if not purchase_request:
            raise ValueError('采购申请不存在')
        now = datetime.now()
        await PurchaseRequestDao.edit_purchase_request_dao(
            db,
            {
                'id': purchase_request_id,
                'status': 0,
                'approval_status': 'rejected',
                'approval_comment': comment,
                'approval_id': operator_id,
                'approval_name': operator_name,
                'approval_time': now,
                'last_approval_time': now,
            }
        )
        await MessageCenterService.create_business_trace(
            db,
            title=f'采购申请审批驳回-{purchase_request.request_no}',
            content=f'{operator_name} 驳回了采购申请 {purchase_request.request_no}。',
            module_name='采购申请',
            business_type='purchase_request',
            business_id=int(purchase_request_id),
            business_no=purchase_request.request_no,
            operator_name=operator_name,
            operation_type='reject',
            operation_type_label='审批驳回',
            operation_status='rejected',
            operation_status_label='已驳回',
            message_type='approval',
        )
```

Update `workflow_service.py` after `approve_services` records the action:

```python
from module_admin.service.purchase_approval_hook_service import PurchaseApprovalHookService
```

Inside `_handle_approve` final completion path, before returning:

```python
                if instance.business_type == 'purchase_request':
                    await PurchaseApprovalHookService.on_approved(db, instance.business_id, None, task.assignee_id, task.assignee_name)
```

Inside `_handle_reject` after updating the instance:

```python
        if instance.business_type == 'purchase_request':
            records = await WorkflowDao.get_approval_records_by_instance_id(db, instance.id)
            last_record = records[-1] if records else None
            await PurchaseApprovalHookService.on_rejected(
                db,
                instance.business_id,
                last_record.comment if last_record else None,
                last_record.approver_id if last_record else 0,
                last_record.approver_name if last_record else '',
            )
```

- [ ] **Step 4: Run test to verify it passes**

Run:

```powershell
python -m pytest tests/test_purchase_approval_hook_service.py -v
```

Expected: PASS

- [ ] **Step 5: Commit**

```powershell
git add ruoyi-fastapi-backend/module_admin/service/purchase_approval_hook_service.py ruoyi-fastapi-backend/module_admin/service/workflow_service.py ruoyi-fastapi-backend/tests/test_purchase_approval_hook_service.py
git commit -m "feat: sync purchase request approval outcomes"
```

### Task 3: Add Purchase Approval API Endpoints

**Files:**
- Create: `d:\wzd\111\management-system\ruoyi-fastapi-backend\module_admin\controller\purchase_approval_controller.py`
- Create: `d:\wzd\111\management-system\ruoyi-fastapi-backend\module_admin\entity\vo\purchase_approval_vo.py`
- Modify: `d:\wzd\111\management-system\ruoyi-fastapi-backend\module_admin\asgi.py`
- Test: `d:\wzd\111\management-system\ruoyi-fastapi-backend\tests\test_purchase_approval_controller.py`

- [ ] **Step 1: Write the failing test**

Create `test_purchase_approval_controller.py`:

```python
import sys
import types
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, patch

from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy.orm import DeclarativeBase

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))


class _TestBase(DeclarativeBase):
    pass


config_database_stub = types.ModuleType('config.database')
config_database_stub.Base = _TestBase
sys.modules['config.database'] = config_database_stub

from module_admin.controller.purchase_approval_controller import purchase_approval_controller


class PurchaseApprovalControllerTestCase(unittest.TestCase):
    def test_todo_list_endpoint_uses_purchase_business_type(self):
        app = FastAPI()
        app.include_router(purchase_approval_controller)
        client = TestClient(app)

        with patch(
            'module_admin.controller.purchase_approval_controller.PurchaseApprovalService.get_todo_list_services',
            AsyncMock(return_value={'rows': [], 'total': 0}),
        ) as get_list:
            response = client.get('/purchase/approval/todo/list')

        self.assertEqual(response.status_code, 200)
        get_list.assert_awaited_once()
```

- [ ] **Step 2: Run test to verify it fails**

Run:

```powershell
python -m pytest tests/test_purchase_approval_controller.py -v
```

Expected: FAIL because `purchase_approval_controller.py` does not exist.

- [ ] **Step 3: Write minimal implementation**

Create `purchase_approval_vo.py`:

```python
from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


class PurchaseApprovalTodoQueryModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    page_num: int = Field(default=1)
    page_size: int = Field(default=10)
    request_no: str | None = None
    applicant_name: str | None = None


class PurchaseApprovalActionModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)

    task_id: int
    comment: str | None = None
```

Create `purchase_approval_controller.py`:

```python
from typing import Annotated

from fastapi import Query, Request, Response
from sqlalchemy.ext.asyncio import AsyncSession

from common.aspect.db_seesion import DBSessionDependency
from common.aspect.interface_auth import UserInterfaceAuthDependency
from common.aspect.pre_auth import CurrentUserDependency, PreAuthDependency
from common.router import APIRouterPro
from common.vo import PageResponseModel, ResponseBaseModel
from module_admin.entity.vo.purchase_approval_vo import PurchaseApprovalActionModel, PurchaseApprovalTodoQueryModel
from module_admin.entity.vo.user_vo import CurrentUserModel
from module_admin.service.purchase_approval_service import PurchaseApprovalService
from utils.response_util import ResponseUtil

purchase_approval_controller = APIRouterPro(
    prefix='/purchase/approval',
    tags=['Purchase Approval'],
    dependencies=[PreAuthDependency()],
)


@purchase_approval_controller.get(
    '/todo/list',
    response_model=PageResponseModel[dict],
    dependencies=[UserInterfaceAuthDependency('purchase:approval:list')],
)
async def get_purchase_approval_todo_list(
    request: Request,
    query: Annotated[PurchaseApprovalTodoQueryModel, Query()],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    result = await PurchaseApprovalService.get_todo_list_services(query_db, query, current_user.user.user_id)
    return ResponseUtil.success(model_content=result)


@purchase_approval_controller.post(
    '/approve',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('purchase:approval:approve')],
)
async def approve_purchase_approval_task(
    request: Request,
    action_model: PurchaseApprovalActionModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    await PurchaseApprovalService.approve_task_services(query_db, action_model, current_user.user.user_id, current_user.user.nick_name)
    return ResponseUtil.success(msg='处理成功')


@purchase_approval_controller.post(
    '/reject',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('purchase:approval:approve')],
)
async def reject_purchase_approval_task(
    request: Request,
    action_model: PurchaseApprovalActionModel,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
    current_user: Annotated[CurrentUserModel, CurrentUserDependency()],
) -> Response:
    await PurchaseApprovalService.reject_task_services(query_db, action_model, current_user.user.user_id, current_user.user.nick_name)
    return ResponseUtil.success(msg='处理成功')
```

Create `purchase_approval_service.py` with minimal wrappers that call `WorkflowService`.

- [ ] **Step 4: Run test to verify it passes**

Run:

```powershell
python -m pytest tests/test_purchase_approval_controller.py -v
```

Expected: PASS

- [ ] **Step 5: Commit**

```powershell
git add ruoyi-fastapi-backend/module_admin/controller/purchase_approval_controller.py ruoyi-fastapi-backend/module_admin/entity/vo/purchase_approval_vo.py ruoyi-fastapi-backend/module_admin/service/purchase_approval_service.py ruoyi-fastapi-backend/tests/test_purchase_approval_controller.py
git commit -m "feat: add purchase approval task endpoints"
```

### Task 4: Add Rejected Approval Resubmission Support

**Files:**
- Modify: `d:\wzd\111\management-system\ruoyi-fastapi-backend\module_admin\service\purchase_request_service.py`
- Modify: `d:\wzd\111\management-system\ruoyi-fastapi-backend\module_admin\controller\purchase_request_controller.py`
- Test: `d:\wzd\111\management-system\ruoyi-fastapi-backend\tests\test_purchase_request_service.py`

- [ ] **Step 1: Write the failing test**

Add this test to `test_purchase_request_service.py`:

```python
    async def test_resubmit_rejected_purchase_request_creates_new_workflow_instance(self):
        db = SimpleNamespace(commit=AsyncMock())
        request = SimpleNamespace(
            id=21,
            request_no='PR202605080021',
            approval_status='rejected',
            applicant_id=12,
            applicant_name='张三',
            title='重提测试',
            status=0,
        )

        with (
            patch(
                'module_admin.service.purchase_request_service.PurchaseRequestDao.get_purchase_request_by_id',
                AsyncMock(return_value=request),
            ),
            patch(
                'module_admin.service.purchase_request_service.WorkflowService.start_process_services',
                AsyncMock(return_value=SimpleNamespace(id=9010)),
            ) as start_process,
            patch(
                'module_admin.service.purchase_request_service.PurchaseRequestDao.edit_purchase_request_dao',
                AsyncMock(),
            ) as edit_request,
        ):
            await PurchaseRequestService.resubmit_purchase_request_approval_services(db, 21)

        start_process.assert_awaited_once()
        update_dict = edit_request.await_args.args[1]
        self.assertEqual(update_dict['workflow_instance_id'], 9010)
        self.assertEqual(update_dict['approval_status'], 'pending')
```

- [ ] **Step 2: Run test to verify it fails**

Run:

```powershell
python -m pytest tests/test_purchase_request_service.py -k resubmit_rejected_purchase_request_creates_new_workflow_instance -v
```

Expected: FAIL because the resubmission service method does not exist.

- [ ] **Step 3: Write minimal implementation**

In `purchase_request_service.py` add:

```python
    @classmethod
    async def resubmit_purchase_request_approval_services(cls, db: AsyncSession, purchase_request_id: int) -> None:
        purchase_request = await PurchaseRequestDao.get_purchase_request_by_id(db, purchase_request_id)
        if not purchase_request:
            raise ValueError('采购申请不存在')
        if (purchase_request.approval_status or '') != 'rejected':
            raise ValueError('只有已驳回的采购申请才能重新提交审批')

        start_data = StartProcessModel(
            process_code='purchase_request_approval',
            business_type='purchase_request',
            business_id=int(purchase_request.id),
            business_no=purchase_request.request_no,
            title=purchase_request.title or f'采购申请审批-{purchase_request.request_no}',
        )
        instance = await WorkflowService.start_process_services(
            db,
            start_data,
            int(purchase_request.applicant_id or 0),
            purchase_request.applicant_name or str(purchase_request.applicant_id or '系统'),
        )
        await PurchaseRequestDao.edit_purchase_request_dao(
            db,
            {
                'id': purchase_request_id,
                'status': 0,
                'workflow_instance_id': instance.id,
                'approval_status': 'pending',
                'approval_comment': None,
                'last_approval_time': None,
            }
        )
        await db.commit()
```

In `purchase_request_controller.py` add:

```python
@purchase_request_controller.post(
    '/{purchase_request_id}/resubmit-approval',
    summary='Resubmit rejected purchase request approval',
    response_model=ResponseBaseModel,
    dependencies=[UserInterfaceAuthDependency('purchase:request:edit')],
)
async def resubmit_purchase_request_approval(
    request: Request,
    purchase_request_id: Annotated[int, Path(description='Purchase request ID')],
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    await PurchaseRequestService.resubmit_purchase_request_approval_services(query_db, purchase_request_id)
    return ResponseUtil.success(msg='重新提交成功')
```

- [ ] **Step 4: Run test to verify it passes**

Run:

```powershell
python -m pytest tests/test_purchase_request_service.py -k resubmit_rejected_purchase_request_creates_new_workflow_instance -v
```

Expected: PASS

- [ ] **Step 5: Commit**

```powershell
git add ruoyi-fastapi-backend/module_admin/service/purchase_request_service.py ruoyi-fastapi-backend/module_admin/controller/purchase_request_controller.py ruoyi-fastapi-backend/tests/test_purchase_request_service.py
git commit -m "feat: allow rejected purchase approvals to be resubmitted"
```
