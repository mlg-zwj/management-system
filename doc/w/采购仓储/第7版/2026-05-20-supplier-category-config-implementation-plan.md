# 供应商分组配置通用化实施方案

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**目标：** 将拆单规则与供应商绑定彻底解耦，新增一套可复用于钢料、五金及未来更多采购分组的“供应商分组配置”模型，用于控制供应商是否参与某个分组以及该分组下的优先级排序。

**架构：** 保持 `purchase_request_supplier_match_rule` 只负责 `material_category + keyword -> category_name` 的分组规则；新增 `supplier_split_category_config` 配置表及前后端维护能力；采购决策阶段改为基于新表中的 `enabled + priority_no` 来筛选与排序候选供应商，不再依赖拆单规则中的供应商字段。

**技术栈：** FastAPI 后端、SQLAlchemy 异步 ORM、Vue 3 + Element Plus、Python `unittest`、SQL 迁移脚本。

---

## 文件结构

- 新增：`ruoyi-fastapi-backend/module_admin/entity/do/supplier_split_category_config_do.py`
  - 新的 ORM 模型，用于通用供应商分组参与与优先级配置。
- 新增：`ruoyi-fastapi-backend/module_admin/entity/vo/supplier_split_category_config_vo.py`
  - 新配置表的查询、入参、出参模型。
- 新增：`ruoyi-fastapi-backend/module_admin/dao/supplier_split_category_config_dao.py`
  - 新配置表的列表、详情、新增、修改、删除数据访问层。
- 新增：`ruoyi-fastapi-backend/module_admin/service/supplier_split_category_config_service.py`
  - 新配置表的业务校验与编排。
- 新增：`ruoyi-fastapi-backend/module_admin/controller/supplier_split_category_config_controller.py`
  - `/master/supplierSplitCategoryConfig` CRUD 接口。
- 新增：`ruoyi-fastapi-backend/sql/2026-05-20_supplier_split_category_config.sql`
  - 新表、索引、菜单、权限 SQL。
- 修改：`ruoyi-fastapi-backend/module_admin/entity/vo/procure_price_vo.py`
  - 调整拆单规则相关 VO，去掉仍被前端维护的供应商字段。
- 修改：`ruoyi-fastapi-backend/module_admin/dao/procure_price_dao.py`
  - 拆单规则列表查询不再按供应商名筛选。
- 修改：`ruoyi-fastapi-backend/module_admin/service/procure_price_service.py`
  - 拆单规则新增/编辑不再读写供应商快照字段。
- 修改：`ruoyi-fastapi-backend/module_admin/controller/procure_price_controller.py`
  - 保持接口地址不变，但入参语义改为纯分组规则。
- 修改：`ruoyi-fastapi-backend/module_admin/service/purchase_decision_service.py`
  - 采购决策阶段按 `supplier_split_category_config` 过滤与排序候选供应商。
- 修改：`ruoyi-fastapi-backend/module_admin/service/purchase_request_supplier_match_service.py`
  - 拆单命中解释不再依赖规则中的供应商字段。
- 修改：`ruoyi-fastapi-backend/module_admin/service/purchase_workbench_service.py`
  - 拆单阶段继续只做分组，不再暗示规则绑定供应商。
- 修改：`ruoyi-fastapi-backend/tests/test_procurecrab_master_price_pages.py`
  - 增加新菜单/页面断言，同时更新拆单规则页面断言。
- 修改：`ruoyi-fastapi-backend/tests/test_purchase_request_supplier_match_service.py`
  - 锁定拆单规则只负责分组的行为。
- 修改：`ruoyi-fastapi-backend/tests/test_purchase_decision_service.py`
  - 增加 `enabled + priority_no` 排序规则测试。
- 新增：`ruoyi-fastapi-backend/tests/test_supplier_split_category_config_controller.py`
  - 新控制器路由与权限测试。
- 新增：`ruoyi-fastapi-backend/tests/test_supplier_split_category_config_service.py`
  - 新业务服务校验测试，如唯一键冲突、优先级可空。
- 新增：`ruoyi-fastapi-backend/tests/test_supplier_split_category_config_sql.py`
  - SQL 文件内容测试。
- 新增：`ruoyi-fastapi-frontend/src/api/master/supplierSplitCategoryConfig.js`
  - 新页面的前端 API 封装。
- 新增：`ruoyi-fastapi-frontend/src/views/master/supplierSplitCategoryConfig/index.vue`
  - 供应商分组配置维护页。
- 修改：`ruoyi-fastapi-frontend/src/views/master/splitRule/index.vue`
  - 去掉供应商相关查询、展示、录入项，仅保留分组规则字段。
- 修改：`ruoyi-fastapi-frontend/src/router/index.js`
  - 注册新菜单路由。
- 修改或新增：`ruoyi-fastapi-frontend/tests/supplier-split-category-config-page.test.mjs`
  - 锁定新页面和拆单规则页的前端行为。

## 任务 1：先用测试锁定新的边界

**文件：**
- 修改：`ruoyi-fastapi-backend/tests/test_purchase_request_supplier_match_service.py`
- 修改：`ruoyi-fastapi-backend/tests/test_purchase_decision_service.py`
- 修改：`ruoyi-fastapi-backend/tests/test_procurecrab_master_price_pages.py`
- 新增：`ruoyi-fastapi-backend/tests/test_supplier_split_category_config_sql.py`

- [ ] **步骤 1：先写一个失败测试，锁定“拆单规则不再要求供应商绑定语义”**

```python
    async def test_build_match_rule_reason_keeps_grouping_without_supplier_binding(self):
        rule = SimpleNamespace(
            material_category='steel_plate',
            material_id=None,
            supplier_id=None,
            supplier_name=None,
            keyword_text='模架',
            is_exact=0,
            force_split=0,
            category_name='模架',
        )
        detail = SimpleNamespace(
            material_no='GL-01',
            material_name='模架板',
            specification='100*100*20',
            part_name='A件',
            remark=None,
            mold_no='M-01',
        )

        matched = PurchaseRequestSupplierMatchService._match_rule_keywords(detail, rule)
        reason = PurchaseRequestSupplierMatchService._build_match_rule_reason(
            rule,
            matched_keywords=matched,
            material_category='steel_plate',
        )

        self.assertIn('分类=', reason)
        self.assertIn('关键字', reason)
```

- [ ] **步骤 2：运行测试，确认它先失败**

执行：

```bash
python -m unittest discover -s ruoyi-fastapi-backend/tests -p "test_purchase_request_supplier_match_service.py"
```

预期：FAIL。当前实现如果仍有规则绑定供应商的隐含前提，这里应该先暴露出来。

- [ ] **步骤 3：再写一个失败测试，锁定采购决策阶段的排序规则**

```python
    async def test_group_candidates_sort_enabled_suppliers_with_null_priority_last(self):
        config_rows = [
            SimpleNamespace(supplier_id=10, supplier_name='A', enabled=1, priority_no=2),
            SimpleNamespace(supplier_id=11, supplier_name='B', enabled=1, priority_no=None),
            SimpleNamespace(supplier_id=12, supplier_name='C', enabled=1, priority_no=1),
            SimpleNamespace(supplier_id=13, supplier_name='D', enabled=0, priority_no=1),
        ]

        result = PurchaseDecisionService._sort_supplier_category_configs(config_rows)

        self.assertEqual([item.supplier_id for item in result], [12, 10, 11])
```

- [ ] **步骤 4：运行测试，确认它先失败**

执行：

```bash
python -m unittest discover -s ruoyi-fastapi-backend/tests -p "test_purchase_decision_service.py"
```

预期：FAIL。排序辅助方法当前还不存在，或者没有实现“已启用且空优先级排在最后”的规则。

- [ ] **步骤 5：再写一个失败测试，锁定 SQL 和菜单能力**

```python
class TestSupplierSplitCategoryConfigSql(unittest.TestCase):
    def test_sql_creates_table_and_menu(self):
        content = SQL_PATH.read_text(encoding='utf-8')
        self.assertIn('CREATE TABLE IF NOT EXISTS public.supplier_split_category_config', content)
        self.assertIn("'供应商分组配置'", content)
        self.assertIn("'master:supplierSplitCategoryConfig:list'", content)
```

- [ ] **步骤 6：运行测试，确认它先失败**

执行：

```bash
python -m unittest discover -s ruoyi-fastapi-backend/tests -p "test_supplier_split_category_config_sql.py"
```

预期：FAIL。此时 SQL 文件尚未创建。

- [ ] **步骤 7：提交**

```bash
git add ruoyi-fastapi-backend/tests/test_purchase_request_supplier_match_service.py ruoyi-fastapi-backend/tests/test_purchase_decision_service.py ruoyi-fastapi-backend/tests/test_procurecrab_master_price_pages.py ruoyi-fastapi-backend/tests/test_supplier_split_category_config_sql.py
git commit -m "test: lock supplier category config boundary"
```

## 任务 2：新增数据库结构、菜单和权限

**文件：**
- 新增：`ruoyi-fastapi-backend/sql/2026-05-20_supplier_split_category_config.sql`
- 新增：`ruoyi-fastapi-backend/tests/test_supplier_split_category_config_sql.py`

- [ ] **步骤 1：先补 SQL 内容测试文件**

```python
from pathlib import Path
import unittest

SQL_PATH = Path(__file__).resolve().parents[1] / 'sql' / '2026-05-20_supplier_split_category_config.sql'


class TestSupplierSplitCategoryConfigSql(unittest.TestCase):
    def test_sql_creates_table_and_unique_key(self):
        content = SQL_PATH.read_text(encoding='utf-8')
        self.assertIn('CREATE TABLE IF NOT EXISTS public.supplier_split_category_config', content)
        self.assertIn('UNIQUE INDEX IF NOT EXISTS ux_supplier_split_category_config_key', content)
        self.assertIn('(supplier_id, material_category, category_name)', content)

    def test_sql_bootstraps_menu_and_permissions(self):
        content = SQL_PATH.read_text(encoding='utf-8')
        self.assertIn("'供应商分组配置'", content)
        self.assertIn("'master/supplierSplitCategoryConfig/index'", content)
        self.assertIn("'master:supplierSplitCategoryConfig:list'", content)
        self.assertIn("'master:supplierSplitCategoryConfig:add'", content)
        self.assertIn("'master:supplierSplitCategoryConfig:edit'", content)
        self.assertIn("'master:supplierSplitCategoryConfig:remove'", content)
```

- [ ] **步骤 2：运行测试，确认它失败**

执行：

```bash
python -m unittest discover -s ruoyi-fastapi-backend/tests -p "test_supplier_split_category_config_sql.py"
```

预期：FAIL，提示文件不存在或内容不匹配。

- [ ] **步骤 3：编写 SQL 迁移脚本**

```sql
BEGIN;

CREATE TABLE IF NOT EXISTS public.supplier_split_category_config (
    id BIGSERIAL PRIMARY KEY,
    supplier_id BIGINT NOT NULL,
    supplier_name VARCHAR(200),
    material_category VARCHAR(50) NOT NULL,
    category_name VARCHAR(200) NOT NULL,
    enabled SMALLINT NOT NULL DEFAULT 1,
    priority_no INTEGER,
    remark VARCHAR(500),
    created_by BIGINT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_by BIGINT,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    is_deleted SMALLINT NOT NULL DEFAULT 0
);

CREATE UNIQUE INDEX IF NOT EXISTS ux_supplier_split_category_config_key
    ON public.supplier_split_category_config (supplier_id, material_category, category_name)
    WHERE is_deleted = 0;

CREATE INDEX IF NOT EXISTS idx_supplier_split_category_config_category
    ON public.supplier_split_category_config (material_category, category_name, enabled, priority_no);

INSERT INTO public.sys_menu (menu_name, parent_id, order_num, path, component, perms, icon, remark)
SELECT '供应商分组配置', id, 6, 'supplierSplitCategoryConfig', 'master/supplierSplitCategoryConfig/index',
       'master:supplierSplitCategoryConfig:list', 'connection', '供应商分组参与与优先级配置'
FROM public.sys_menu
WHERE menu_name = '主数据'
  AND NOT EXISTS (
      SELECT 1 FROM public.sys_menu WHERE perms = 'master:supplierSplitCategoryConfig:list'
  );

COMMIT;
```

- [ ] **步骤 4：再次运行测试，确认通过**

执行：

```bash
python -m unittest discover -s ruoyi-fastapi-backend/tests -p "test_supplier_split_category_config_sql.py"
```

预期：PASS。

- [ ] **步骤 5：提交**

```bash
git add ruoyi-fastapi-backend/sql/2026-05-20_supplier_split_category_config.sql ruoyi-fastapi-backend/tests/test_supplier_split_category_config_sql.py
git commit -m "feat: add supplier category config sql"
```

## 任务 3：落后端 CRUD 能力

**文件：**
- 新增：`ruoyi-fastapi-backend/module_admin/entity/do/supplier_split_category_config_do.py`
- 新增：`ruoyi-fastapi-backend/module_admin/entity/vo/supplier_split_category_config_vo.py`
- 新增：`ruoyi-fastapi-backend/module_admin/dao/supplier_split_category_config_dao.py`
- 新增：`ruoyi-fastapi-backend/module_admin/service/supplier_split_category_config_service.py`
- 新增：`ruoyi-fastapi-backend/module_admin/controller/supplier_split_category_config_controller.py`
- 新增：`ruoyi-fastapi-backend/tests/test_supplier_split_category_config_controller.py`
- 新增：`ruoyi-fastapi-backend/tests/test_supplier_split_category_config_service.py`

- [ ] **步骤 1：先写失败测试，锁定唯一键冲突校验**

```python
    async def test_add_config_rejects_duplicate_supplier_category_key(self):
        db = AsyncMock()
        model = SupplierSplitCategoryConfigModel(
            supplier_id=9,
            material_category='steel_plate',
            category_name='模架',
            enabled=1,
            priority_no=1,
        )

        with patch(
            'module_admin.service.supplier_split_category_config_service.SupplierSplitCategoryConfigDao.get_by_unique_key',
            AsyncMock(return_value=SimpleNamespace(id=1)),
        ):
            with self.assertRaises(ServiceException):
                await SupplierSplitCategoryConfigService.add_services(db, model)
```

- [ ] **步骤 2：运行测试，确认它失败**

执行：

```bash
python -m unittest discover -s ruoyi-fastapi-backend/tests -p "test_supplier_split_category_config_service.py"
```

预期：FAIL。因为模块和类都还不存在。

- [ ] **步骤 3：先创建 DO**

```python
class SupplierSplitCategoryConfig(Base):
    __tablename__ = 'supplier_split_category_config'

    id = Column(BigInteger, primary_key=True, autoincrement=True, nullable=False)
    supplier_id = Column(BigInteger, nullable=False)
    supplier_name = Column(String(200), nullable=True)
    material_category = Column(String(50), nullable=False)
    category_name = Column(String(200), nullable=False)
    enabled = Column(SmallInteger, nullable=False, default=1)
    priority_no = Column(Integer, nullable=True)
    remark = Column(String(500), nullable=True)
    created_by = Column(BigInteger, nullable=True)
    created_at = Column(DateTime, nullable=True, default=datetime.now)
    updated_by = Column(BigInteger, nullable=True)
    updated_at = Column(DateTime, nullable=True, onupdate=datetime.now)
    is_deleted = Column(SmallInteger, nullable=False, default=0)
```

- [ ] **步骤 4：创建 VO**

```python
class SupplierSplitCategoryConfigModel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, from_attributes=True, populate_by_name=True)

    id: int | None = None
    supplier_id: int | None = None
    supplier_name: str | None = None
    material_category: str | None = None
    category_name: str | None = None
    enabled: int | None = 1
    priority_no: int | None = None
    remark: str | None = None
```

- [ ] **步骤 5：补 DAO / Service / Controller，并实现唯一键校验**

```python
existing = await SupplierSplitCategoryConfigDao.get_by_unique_key(
    db,
    supplier_id=int(model.supplier_id),
    material_category=model.material_category,
    category_name=model.category_name,
)
if existing:
    raise ServiceException(message='supplier split category config already exists')
```

- [ ] **步骤 6：运行后端 CRUD 相关测试，确认通过**

执行：

```bash
python -m unittest discover -s ruoyi-fastapi-backend/tests -p "test_supplier_split_category_config_service.py"
python -m unittest discover -s ruoyi-fastapi-backend/tests -p "test_supplier_split_category_config_controller.py"
```

预期：PASS。

- [ ] **步骤 7：提交**

```bash
git add ruoyi-fastapi-backend/module_admin/entity/do/supplier_split_category_config_do.py ruoyi-fastapi-backend/module_admin/entity/vo/supplier_split_category_config_vo.py ruoyi-fastapi-backend/module_admin/dao/supplier_split_category_config_dao.py ruoyi-fastapi-backend/module_admin/service/supplier_split_category_config_service.py ruoyi-fastapi-backend/module_admin/controller/supplier_split_category_config_controller.py ruoyi-fastapi-backend/tests/test_supplier_split_category_config_service.py ruoyi-fastapi-backend/tests/test_supplier_split_category_config_controller.py
git commit -m "feat: add supplier category config backend crud"
```

## 任务 4：去掉拆单规则中的供应商维护语义

**文件：**
- 修改：`ruoyi-fastapi-backend/module_admin/entity/vo/procure_price_vo.py`
- 修改：`ruoyi-fastapi-backend/module_admin/dao/procure_price_dao.py`
- 修改：`ruoyi-fastapi-backend/module_admin/service/procure_price_service.py`
- 修改：`ruoyi-fastapi-backend/module_admin/controller/procure_price_controller.py`
- 修改：`ruoyi-fastapi-frontend/src/views/master/splitRule/index.vue`
- 修改：`ruoyi-fastapi-frontend/src/api/master/splitRule.js`
- 修改：`ruoyi-fastapi-backend/tests/test_procurecrab_master_price_pages.py`

- [ ] **步骤 1：先写失败测试，锁定拆单规则页面不再展示供应商字段**

```python
    def test_split_rule_page_is_grouping_only(self):
        page_path = BACKEND_ROOT.parent / 'ruoyi-fastapi-frontend' / 'src' / 'views' / 'master' / 'splitRule' / 'index.vue'
        content = page_path.read_text(encoding='utf-8')
        self.assertNotIn('supplierName', content)
        self.assertNotIn('supplierCode', content)
        self.assertIn('categoryName', content)
        self.assertIn('materialCategory', content)
```

- [ ] **步骤 2：运行测试，确认它失败**

执行：

```bash
python -m unittest discover -s ruoyi-fastapi-backend/tests -p "test_procurecrab_master_price_pages.py"
```

预期：FAIL。当前页面仍包含供应商字段。

- [ ] **步骤 3：调整拆单规则相关后端 VO 和 Service**

```python
class ProcureSplitRuleQueryModel(ProcureBasePageQueryModel):
    keyword_text: str | None = None
    category_name: str | None = None
    status: str | None = None
```

```python
async def add_split_rule(cls, db: AsyncSession, model: ProcureSplitRuleModel) -> None:
    model.match_scope = model.match_scope or 'material_name'
    model.status = model.status or 'active'
    model.priority = model.priority if model.priority is not None else 100
    await ProcurePriceDao.add_split_rule(db, model)
    await db.commit()
```

- [ ] **步骤 4：移除拆单规则前端页面中的供应商查询、展示、录入**

```vue
<el-table-column label="分组/类别" prop="categoryName" width="140" />
<el-table-column label="品类" prop="materialCategory" width="120">
  <template #default="{ row }">{{ materialCategoryLabel(row.materialCategory) }}</template>
</el-table-column>
```

- [ ] **步骤 5：再次运行测试，确认通过**

执行：

```bash
python -m unittest discover -s ruoyi-fastapi-backend/tests -p "test_procurecrab_master_price_pages.py"
```

预期：PASS。

- [ ] **步骤 6：提交**

```bash
git add ruoyi-fastapi-backend/module_admin/entity/vo/procure_price_vo.py ruoyi-fastapi-backend/module_admin/dao/procure_price_dao.py ruoyi-fastapi-backend/module_admin/service/procure_price_service.py ruoyi-fastapi-backend/module_admin/controller/procure_price_controller.py ruoyi-fastapi-frontend/src/views/master/splitRule/index.vue ruoyi-fastapi-frontend/src/api/master/splitRule.js ruoyi-fastapi-backend/tests/test_procurecrab_master_price_pages.py
git commit -m "refactor: remove supplier binding from split rules"
```

## 任务 5：新增供应商分组配置前端页面

**文件：**
- 新增：`ruoyi-fastapi-frontend/src/api/master/supplierSplitCategoryConfig.js`
- 新增：`ruoyi-fastapi-frontend/src/views/master/supplierSplitCategoryConfig/index.vue`
- 修改：`ruoyi-fastapi-frontend/src/router/index.js`
- 新增或修改：`ruoyi-fastapi-frontend/tests/supplier-split-category-config-page.test.mjs`

- [ ] **步骤 1：先写失败测试，锁定新页面应包含的核心字段**

```javascript
import fs from "fs";
import assert from "node:assert/strict";

const page = fs.readFileSync("ruoyi-fastapi-frontend/src/views/master/supplierSplitCategoryConfig/index.vue", "utf8");

assert.match(page, /materialCategory/);
assert.match(page, /categoryName/);
assert.match(page, /enabled/);
assert.match(page, /priorityNo/);
```

- [ ] **步骤 2：运行测试，确认它失败**

执行：

```bash
node ruoyi-fastapi-frontend/tests/supplier-split-category-config-page.test.mjs
```

预期：FAIL。页面此时还不存在。

- [ ] **步骤 3：新增前端 API 封装**

```javascript
export function listSupplierSplitCategoryConfig(query) {
  return request({
    url: '/master/supplierSplitCategoryConfig/list',
    method: 'get',
    params: query,
  })
}
```

- [ ] **步骤 4：创建页面并注册路由**

```javascript
{
  path: '/master/supplierSplitCategoryConfig',
  component: Layout,
  permissions: ['master:supplierSplitCategoryConfig:list'],
  children: [
    {
      path: 'index',
      component: () => import('@/views/master/supplierSplitCategoryConfig/index.vue'),
      name: 'MasterSupplierSplitCategoryConfig',
      meta: { title: '供应商分组配置' }
    }
  ]
}
```

- [ ] **步骤 5：再次运行前端测试，确认通过**

执行：

```bash
node ruoyi-fastapi-frontend/tests/supplier-split-category-config-page.test.mjs
```

预期：PASS。

- [ ] **步骤 6：提交**

```bash
git add ruoyi-fastapi-frontend/src/api/master/supplierSplitCategoryConfig.js ruoyi-fastapi-frontend/src/views/master/supplierSplitCategoryConfig/index.vue ruoyi-fastapi-frontend/src/router/index.js ruoyi-fastapi-frontend/tests/supplier-split-category-config-page.test.mjs
git commit -m "feat: add supplier category config page"
```

## 任务 6：将采购决策阶段候选供应商改为读取新配置表

**文件：**
- 修改：`ruoyi-fastapi-backend/module_admin/service/purchase_decision_service.py`
- 修改：`ruoyi-fastapi-backend/module_admin/service/purchase_request_supplier_match_service.py`
- 修改：`ruoyi-fastapi-backend/module_admin/service/purchase_workbench_service.py`
- 修改：`ruoyi-fastapi-backend/tests/test_purchase_decision_service.py`
- 修改：`ruoyi-fastapi-backend/tests/test_purchase_request_supplier_match_service.py`

- [ ] **步骤 1：先写失败测试，锁定排序辅助方法**

```python
    def test_sort_supplier_category_configs_puts_null_priority_after_ranked_items(self):
        rows = [
            SimpleNamespace(supplier_id=2, enabled=1, priority_no=None),
            SimpleNamespace(supplier_id=3, enabled=1, priority_no=2),
            SimpleNamespace(supplier_id=1, enabled=1, priority_no=1),
            SimpleNamespace(supplier_id=4, enabled=0, priority_no=1),
        ]

        result = PurchaseDecisionService._sort_supplier_category_configs(rows)
        self.assertEqual([item.supplier_id for item in result], [1, 3, 2])
```

- [ ] **步骤 2：运行测试，确认它失败**

执行：

```bash
python -m unittest discover -s ruoyi-fastapi-backend/tests -p "test_purchase_decision_service.py"
```

预期：FAIL。当前方法还不存在。

- [ ] **步骤 3：实现排序辅助方法和配置读取逻辑**

```python
@staticmethod
def _sort_supplier_category_configs(rows):
    enabled_rows = [row for row in rows if int(getattr(row, 'enabled', 0) or 0) == 1]
    return sorted(
        enabled_rows,
        key=lambda item: (
            getattr(item, 'priority_no', None) is None,
            getattr(item, 'priority_no', 0) if getattr(item, 'priority_no', None) is not None else 10**9,
            getattr(item, 'supplier_id', 0),
        ),
    )
```

- [ ] **步骤 4：在采购决策逻辑中按 `material_category + category_name` 查询配置**

```python
config_rows = await SupplierSplitCategoryConfigDao.list_enabled_by_category(
    db,
    material_category=group.biz_type,
    category_name=group.category_name,
)
sorted_rows = cls._sort_supplier_category_configs(config_rows)
```

- [ ] **步骤 5：运行采购决策和拆单匹配相关测试，确认通过**

执行：

```bash
python -m unittest discover -s ruoyi-fastapi-backend/tests -p "test_purchase_decision_service.py"
python -m unittest discover -s ruoyi-fastapi-backend/tests -p "test_purchase_request_supplier_match_service.py"
```

预期：PASS。

- [ ] **步骤 6：提交**

```bash
git add ruoyi-fastapi-backend/module_admin/service/purchase_decision_service.py ruoyi-fastapi-backend/module_admin/service/purchase_request_supplier_match_service.py ruoyi-fastapi-backend/module_admin/service/purchase_workbench_service.py ruoyi-fastapi-backend/tests/test_purchase_decision_service.py ruoyi-fastapi-backend/tests/test_purchase_request_supplier_match_service.py
git commit -m "feat: rank decision candidates by supplier category config"
```

## 任务 7：最终联调与验证

**文件：**
- 如有必要，回写前面任务中涉及的文件

- [ ] **步骤 1：运行后端定向测试集**

执行：

```bash
python -m unittest discover -s ruoyi-fastapi-backend/tests -p "test_supplier_split_category_config_*.py"
python -m unittest discover -s ruoyi-fastapi-backend/tests -p "test_purchase_decision_service.py"
python -m unittest discover -s ruoyi-fastapi-backend/tests -p "test_purchase_request_supplier_match_service.py"
python -m unittest discover -s ruoyi-fastapi-backend/tests -p "test_procurecrab_master_price_pages.py"
```

预期：全部 PASS。

- [ ] **步骤 2：运行前端定向测试**

执行：

```bash
node ruoyi-fastapi-frontend/tests/supplier-split-category-config-page.test.mjs
node ruoyi-fastapi-frontend/tests/purchase-split-workbench-page.test.mjs
```

预期：全部 PASS。

- [ ] **步骤 3：跑一次前端构建，确认菜单和页面引用没有断裂**

执行：

```bash
cmd /c npm run build:prod
```

预期：前端生产构建成功。

- [ ] **步骤 4：如联调中有修正，最后统一提交**

```bash
git add ruoyi-fastapi-backend ruoyi-fastapi-frontend
git commit -m "test: verify supplier category config integration"
```

## 自检

- 需求覆盖：
  - 拆单规则去供应商绑定：覆盖于任务 4
  - 新增 1 张通用供应商分组配置表：覆盖于任务 2、任务 3
  - 采购决策阶段按 `enabled + priority_no` 排序：覆盖于任务 6
  - 新增前端维护页：覆盖于任务 5
  - 菜单、权限、SQL：覆盖于任务 2
- 占位符检查：
  - 文档中没有 `TODO`、`TBD`、`后续再说` 之类占位描述
- 命名一致性：
  - 全文统一使用 `supplier_split_category_config` / `SupplierSplitCategoryConfig` / `supplierSplitCategoryConfig`
