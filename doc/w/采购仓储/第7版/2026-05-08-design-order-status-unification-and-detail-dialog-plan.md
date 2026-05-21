# Design Order 状态统一与详情弹层改造实施方案

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 让 `/design/order` 使用对齐 ProcureCrab 的统一采购阶段映射，并把“详情”从跳转旧采购页改为当前页内的专用居中弹层。

**Architecture:** 后端在 `design_order_service` 内增加统一阶段映射与详情聚合层，列表和详情接口共用这套结果；前端 `design/order` 页面只消费专用接口返回的统一结构，不再依赖 `/purchase/request` 页面。第一阶段只解决“状态统一、详情展示、旧跳转移除”，不做完整采购域重构。

**Tech Stack:** FastAPI, SQLAlchemy, Pydantic, Vue 3, Element Plus, Node-based page assertions

---

## 文件结构

- 修改：`ruoyi-fastapi-backend/module_admin/service/design_order_service.py`
  责任：新增统一阶段映射、详情聚合、列表/详情共用的状态计算逻辑。
- 修改：`ruoyi-fastapi-backend/module_admin/controller/design_order_controller.py`
  责任：新增 `/design/order/{request_id}` 详情接口。
- 修改：`ruoyi-fastapi-backend/module_admin/entity/vo/design_order_vo.py`
  责任：补充详情响应模型、节点模型、明细模型。
- 修改：`ruoyi-fastapi-frontend/src/api/design/order.js`
  责任：增加详情接口调用。
- 修改：`ruoyi-fastapi-frontend/src/views/design/order/index.vue`
  责任：将“详情”改为居中弹层，展示统一阶段进度、状态分布和物料明细。
- 修改：`ruoyi-fastapi-frontend/tests/design-order-page.test.mjs`
  责任：覆盖详情不再跳旧采购页、存在弹层和详情 API 调用。
- 可选新增：`ruoyi-fastapi-backend/tests/test_design_order_service.py`
  责任：对统一阶段映射与详情聚合做回归测试；如果现有文件已存在则继续扩展。

## 统一口径

- 主流程固定为 9 节点：
  - 上传导入
  - 审批确认
  - 拆单分组
  - 供应商决策
  - 下单
  - 跟单催货
  - 发货物流
  - 收货验收
  - 完工入库
- `/design/order` 第一阶段使用“兼容映射层”而不是改造底层全域表结构。
- 当前节点 = 第一个未完成节点。
- 节点展示状态只返回：
  - `completed`
  - `current`
  - `pending`
- 详情页明细状态第一阶段统一收口为：
  - `待下单`
  - `跟单中`
  - `已发货`
  - `已收货`
  - `已入库`
  - `异常中`

## Task 1: 后端 VO 与接口骨架

**Files:**
- Modify: `ruoyi-fastapi-backend/module_admin/entity/vo/design_order_vo.py`
- Modify: `ruoyi-fastapi-backend/module_admin/controller/design_order_controller.py`
- Test: `ruoyi-fastapi-frontend/tests/design-order-page.test.mjs`

- [ ] **Step 1: 写前端断言的失败测试**

在 `ruoyi-fastapi-frontend/tests/design-order-page.test.mjs` 中补充断言，要求：

```javascript
assert.doesNotMatch(pageSource, /router\.push\(\s*\{\s*path:\s*["']\/purchase\/request["']/s, "detail action should not jump to purchase request");
assert.match(apiSource, /export function getDesignOrderDetail\s*\(/, "design order api should expose a detail endpoint");
assert.match(pageSource, /getDesignOrderDetail/, "page should request dedicated design order detail data");
assert.match(pageSource, /el-dialog/, "page should render detail dialog");
assert.match(pageSource, /采购流程进度|供应商决策|完工入库/, "detail dialog should render unified procurement stages");
```

- [ ] **Step 2: 运行测试确认失败**

Run:

```powershell
node ruoyi-fastapi-frontend/tests/design-order-page.test.mjs
```

Expected: FAIL，提示缺少 `getDesignOrderDetail`、仍然存在旧跳转或缺少弹层结构。

- [ ] **Step 3: 扩展详情 VO**

在 `design_order_vo.py` 中新增以下模型：

```python
class DesignOrderStageNodeModel(BaseModel):
    code: str
    label: str
    step: int
    status: str
    finished_at: datetime | None = None
    hint: str | None = None


class DesignOrderSummaryModel(BaseModel):
    completed_count: int = 0
    tracking_count: int = 0
    arrived_count: int = 0
    pending_order_count: int = 0
    total_count: int = 0


class DesignOrderItemDetailModel(BaseModel):
    id: int | None = None
    seq: int = 0
    material_no: str | None = None
    material_name: str | None = None
    material_mark: str | None = None
    specification: str | None = None
    quantity: float | None = None
    status_label: str | None = None
    supplier_name: str | None = None


class DesignOrderDetailModel(BaseModel):
    request_id: int
    order_no: str | None = None
    mold_no: str | None = None
    type_label: str | None = None
    source_label: str | None = None
    current_status_label: str | None = None
    current_stage_code: str | None = None
    current_stage_label: str | None = None
    abnormal_flag: bool = False
    abnormal_reason: str | None = None
    created_at: datetime | None = None
    nodes: list[DesignOrderStageNodeModel] = []
    summary: DesignOrderSummaryModel
    items: list[DesignOrderItemDetailModel] = []
```

- [ ] **Step 4: 新增详情接口定义**

在 `design_order_controller.py` 中新增：

```python
@design_order_controller.get(
    "/{request_id}",
    summary="获取设计订单详情",
    response_model=ResponseModel[DesignOrderDetailModel],
    dependencies=[UserInterfaceAuthDependency("design:order:list")],
)
async def get_design_order_detail(
    request: Request,
    request_id: int,
    query_db: Annotated[AsyncSession, DBSessionDependency()],
) -> Response:
    result = await DesignOrderService.get_design_order_detail_services(query_db, request_id)
    logger.info("获取设计订单详情成功")
    return ResponseUtil.success(model_content=result)
```

- [ ] **Step 5: 运行前端测试，确认仍因服务层未实现而失败或部分通过**

Run:

```powershell
node ruoyi-fastapi-frontend/tests/design-order-page.test.mjs
```

Expected: 仍 FAIL，原因转为页面和 API 尚未同步完成。

- [ ] **Step 6: Commit**

```bash
git add ruoyi-fastapi-backend/module_admin/entity/vo/design_order_vo.py ruoyi-fastapi-backend/module_admin/controller/design_order_controller.py ruoyi-fastapi-frontend/tests/design-order-page.test.mjs
git commit -m "test: scaffold design order detail contract"
```

## Task 2: 后端统一阶段映射与详情聚合

**Files:**
- Modify: `ruoyi-fastapi-backend/module_admin/service/design_order_service.py`
- Test: `ruoyi-fastapi-backend/tests/test_design_order_service.py`

- [ ] **Step 1: 先写失败的后端测试**

在 `test_design_order_service.py` 中增加以下方向的测试：

```python
def test_build_unified_stage_nodes_marks_current_supplier_decision():
    payload = DesignOrderService._build_stage_progress_payload(
        request_status=1,
        split_group_count=2,
        supplier_decision_done=False,
        purchase_order_count=0,
        accepted_order_count=0,
        delivery_count=0,
        arrival_count=0,
        inbound_count=0,
    )
    assert payload["currentStageCode"] == "supplier_decision"
    assert payload["nodes"][3]["status"] == "current"


def test_build_detail_item_status_prefers_inbound_then_arrival_then_tracking():
    assert DesignOrderService._build_item_status_label(
        ordered_quantity=1,
        inbound_quantity=1,
        arrival_confirmed_quantity=1,
        has_supplier_exception=False,
    ) == "已入库"
```

- [ ] **Step 2: 运行测试确认失败**

Run:

```powershell
python -m pytest ruoyi-fastapi-backend/tests/test_design_order_service.py -q
```

Expected: FAIL，提示缺少统一阶段映射或明细状态方法。

- [ ] **Step 3: 在服务层新增统一阶段常量和映射方法**

在 `design_order_service.py` 中新增最小实现：

```python
UNIFIED_STAGE_DEFINITIONS = [
    ("upload_import", "上传导入"),
    ("approval_confirm", "审批确认"),
    ("split_group", "拆单分组"),
    ("supplier_decision", "供应商决策"),
    ("place_order", "下单"),
    ("follow_up", "跟单催货"),
    ("shipping_logistics", "发货物流"),
    ("receiving_inspection", "收货验收"),
    ("finish_inbound", "完工入库"),
]
```

并新增：

- `_build_stage_progress_payload(...)`
- `_build_item_status_label(...)`
- `_build_detail_summary(...)`

映射规则按第一阶段兼容逻辑：

- 有设计上传来源则 `upload_import` 完成
- `request_status >= 1` 则 `approval_confirm` 完成
- `split_group_count > 0` 则 `split_group` 完成
- 有决策确认或供应商确认则 `supplier_decision` 完成
- `purchase_order_count > 0` 则 `place_order` 完成
- `accepted_order_count > 0` 则 `follow_up` 完成
- `delivery_count > 0` 则 `shipping_logistics` 完成
- `arrival_count > 0` 则 `receiving_inspection` 完成
- `inbound_count > 0` 则 `finish_inbound` 完成

- [ ] **Step 4: 实现详情查询聚合**

在 `design_order_service.py` 中新增 `get_design_order_detail_services`，查询以下信息：

- 申请单头：`PurchaseRequest`
- 明细：`PurchaseRequestDetail`
- 分组数量：`PurchaseRequestSplitGroup`
- 订单数量与接单数量：`PurchaseOrder`
- 发货数量：供应商发货相关表
- 到货确认数量：到货确认相关表
- 入库数量：入库相关表

组装成 `DesignOrderDetailModel`。

- [ ] **Step 5: 让列表接口共用统一状态映射**

修改现有列表序列化逻辑：

- `statusLabel` 不再只靠“待下单/已下单/跟单中/已取消”硬编码
- 改为复用统一阶段映射后的 `current_status_label`

第一阶段可保留列表上的简化文案，但来源必须统一。

- [ ] **Step 6: 运行后端测试确认通过**

Run:

```powershell
python -m pytest ruoyi-fastapi-backend/tests/test_design_order_service.py -q
```

Expected: PASS

- [ ] **Step 7: Commit**

```bash
git add ruoyi-fastapi-backend/module_admin/service/design_order_service.py ruoyi-fastapi-backend/tests/test_design_order_service.py
git commit -m "feat: add unified design order stage mapping"
```

## Task 3: 前端详情弹层替换旧跳转

**Files:**
- Modify: `ruoyi-fastapi-frontend/src/api/design/order.js`
- Modify: `ruoyi-fastapi-frontend/src/views/design/order/index.vue`
- Test: `ruoyi-fastapi-frontend/tests/design-order-page.test.mjs`

- [ ] **Step 1: 写 API 调用的失败测试补充**

继续在 `design-order-page.test.mjs` 增加：

```javascript
assert.match(apiSource, /url:\s*`?["']?\/design\/order\/\$\{requestId\}/i, "detail api should call the backend detail endpoint");
```

- [ ] **Step 2: 运行测试确认失败**

Run:

```powershell
node ruoyi-fastapi-frontend/tests/design-order-page.test.mjs
```

Expected: FAIL，提示缺少详情 API 或页面还存在旧跳转。

- [ ] **Step 3: 新增前端详情 API**

在 `src/api/design/order.js` 中新增：

```javascript
export function getDesignOrderDetail(requestId) {
  return request({
    url: `/design/order/${requestId}`,
    method: "get",
  });
}
```

- [ ] **Step 4: 把详情从跳转改成弹层**

在 `src/views/design/order/index.vue` 中：

- 删除 `useRouter` 和 `router.push('/purchase/request')` 的详情逻辑
- 新增 `detailOpen`、`detailLoading`、`detailData`
- `openDetail(row)` 中调用 `getDesignOrderDetail`
- 打开 `el-dialog`

最小代码结构示意：

```javascript
const detailOpen = ref(false);
const detailLoading = ref(false);
const detailData = ref(null);

async function openDetail(row = {}) {
  const requestId = row.requestId ?? row.id;
  if (!requestId) return;
  detailOpen.value = true;
  detailLoading.value = true;
  try {
    const response = await getDesignOrderDetail(requestId);
    detailData.value = normalizeDetail(response.data || response || {});
  } finally {
    detailLoading.value = false;
  }
}
```

- [ ] **Step 5: 实现居中弹窗结构**

弹层中渲染：

- 头部摘要
- 9 节点进度
- 状态分布
- 物料明细表

节点渲染要求：

- `completed`：绿色
- `current`：橙色高亮
- `pending`：灰色

- [ ] **Step 6: 保持页面第一阶段只读**

不加入编辑、审批、跳转旧采购页等动作。  
如果需要操作入口，只保留占位按钮或先不显示。

- [ ] **Step 7: 运行前端测试确认通过**

Run:

```powershell
node ruoyi-fastapi-frontend/tests/design-order-page.test.mjs
```

Expected: PASS

- [ ] **Step 8: Commit**

```bash
git add ruoyi-fastapi-frontend/src/api/design/order.js ruoyi-fastapi-frontend/src/views/design/order/index.vue ruoyi-fastapi-frontend/tests/design-order-page.test.mjs
git commit -m "feat: add design order detail dialog"
```

## Task 4: 联调验证

**Files:**
- Modify: `ruoyi-fastapi-backend/module_admin/service/design_order_service.py`（若联调发现小问题）
- Modify: `ruoyi-fastapi-frontend/src/views/design/order/index.vue`（若联调发现小问题）

- [ ] **Step 1: 运行后端测试**

Run:

```powershell
python -m pytest ruoyi-fastapi-backend/tests/test_design_order_service.py -q
```

Expected: PASS

- [ ] **Step 2: 运行前端页面断言测试**

Run:

```powershell
node ruoyi-fastapi-frontend/tests/design-order-page.test.mjs
```

Expected: PASS

- [ ] **Step 3: 自查需求覆盖**

检查以下项：

- `/design/order` 详情是否不再跳 `/purchase/request`
- 是否新增专用详情接口
- 列表和详情是否都使用统一状态映射
- 弹层是否展示 9 节点
- 第 4 节点名称是否为“供应商决策”

- [ ] **Step 4: Commit**

```bash
git add ruoyi-fastapi-backend/module_admin/service/design_order_service.py ruoyi-fastapi-frontend/src/views/design/order/index.vue
git commit -m "chore: verify design order status unification flow"
```

## 自检

- Spec coverage：已覆盖状态统一、详情接口、弹层替换旧跳转、第一阶段只读展示。
- Placeholder scan：无 TBD/TODO。
- Type consistency：统一使用 `currentStageCode` / `currentStageLabel` / `statusLabel` / `nodes` / `summary` / `items`。

## 执行说明

本方案文档保存于：

`doc/w/采购仓储/第7版/2026-05-08-design-order-status-unification-and-detail-dialog-plan.md`

后续按本方案顺序执行，先完成状态统一与详情弹层，再评估第二阶段对旧采购页的进一步收口或删除。
