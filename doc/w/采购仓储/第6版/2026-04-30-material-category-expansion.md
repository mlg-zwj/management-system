# 物料分类扩展 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 扩展物料分类体系，新增 7 个独立存库分类，并让前后端与采购链路完整识别这些分类。

**Architecture:** 以前后端共享“分类编码 + 中文标签 + 归一化规则”为主线，在不改变现有钢料特殊逻辑的前提下，把新增分类全部当作“非钢料分类”处理。分类新增后，同步补齐编号前缀和采购页面标签映射，避免显示与存储不一致。

**Tech Stack:** Vue 3、JavaScript、FastAPI、Python、unittest

---

### Task 1: 固定分类设计文档

**Files:**
- Create: `docs/superpowers/specs/2026-04-30-material-category-expansion-design.md`
- Create: `docs/superpowers/plans/2026-04-30-material-category-expansion.md`

- [ ] **Step 1: 写入设计文档**

记录新增分类编码、中文名称、显示顺序、编号前缀，以及“一期复用辅料规则”的边界。

- [ ] **Step 2: 写入实施计划**

把测试、实现、采购链路同步和验证拆成清晰任务，避免遗漏。

### Task 2: 后端测试先行锁定分类规则

**Files:**
- Create: `ruoyi-fastapi-backend/tests/test_material_category_service.py`

- [ ] **Step 1: 写失败测试**

覆盖以下行为：

- `MaterialService.normalize_material_category("mold") == "mold"`
- `MaterialService.normalize_material_category("服务") == "service"`
- `MaterialService.label_material_category("packaging_material") == "包装物料"`
- `MaterialService.resolve_material_no_prefix("fixed_asset") == "GD"`
- `PurchaseRequestDetailService._normalize_material_category("trial_material") == "trial_material"`

- [ ] **Step 2: 运行测试确认失败**

Run: `python -m pytest ruoyi-fastapi-backend/tests/test_material_category_service.py -q`

Expected: 失败，原因是当前服务层尚未识别新增分类或前缀。

- [ ] **Step 3: 实现最小代码使测试通过**

更新后端物料服务与采购明细服务的分类常量、标签、前缀和归一化集合。

- [ ] **Step 4: 再次运行测试确认通过**

Run: `python -m pytest ruoyi-fastapi-backend/tests/test_material_category_service.py -q`

Expected: 通过。

### Task 3: 扩展后端物料分类与前缀

**Files:**
- Modify: `ruoyi-fastapi-backend/module_admin/service/material_service.py`

- [ ] **Step 1: 增加新增分类常量**

补充 `mold / trial_material / fixed_asset / office_supply / service / misc / packaging_material`。

- [ ] **Step 2: 增加分类中文标签**

把新增分类加入 `CATEGORY_LABEL_MAP`。

- [ ] **Step 3: 增加编号前缀映射**

把 `MJ / SM / GD / BG / FW / ZX / BZ` 加入 `MATERIAL_NO_PREFIX_MAP`。

- [ ] **Step 4: 扩展分类归一化规则**

确保新编码可以直通识别，中文别名如“服务”“办公用品”也能识别到对应编码。

### Task 4: 扩展采购链路的分类识别与展示

**Files:**
- Modify: `ruoyi-fastapi-backend/module_admin/service/purchase_request_detail_service.py`
- Modify: `ruoyi-fastapi-backend/module_admin/service/purchase_request_service.py`

- [ ] **Step 1: 扩展采购明细识别集合**

让 `_normalize_material_category` 和 `_normalize_procurement_strategy` 接受新增分类编码。

- [ ] **Step 2: 扩展采购分类标签**

让采购申请汇总页能把新增分类显示成中文，而不是原始编码。

- [ ] **Step 3: 保持默认策略兼容**

不新增特殊采购策略，新分类保持按既有非钢料路径工作。

### Task 5: 扩展前端分类下拉与工具类

**Files:**
- Modify: `ruoyi-fastapi-frontend/src/utils/materialMeta.js`
- Modify: `ruoyi-fastapi-frontend/src/utils/procurementMeta.js`
- Modify: `ruoyi-fastapi-frontend/src/views/purchase/request/index.vue`

- [ ] **Step 1: 扩展物料分类下拉顺序**

按最终业务顺序加入 12 个分类显示项。

- [ ] **Step 2: 扩展前端分类归一化**

让新增编码和中文名都能在前端被识别。

- [ ] **Step 3: 扩展采购页标签映射**

让采购申请页对新分类保持一致显示。

### Task 6: 针对性验证

**Files:**
- Test: `ruoyi-fastapi-backend/tests/test_material_category_service.py`
- Test: `ruoyi-fastapi-backend/tests/test_material_status_service.py`

- [ ] **Step 1: 运行新增测试**

Run: `python -m pytest ruoyi-fastapi-backend/tests/test_material_category_service.py -q`

Expected: PASS

- [ ] **Step 2: 回归现有物料服务测试**

Run: `python -m pytest ruoyi-fastapi-backend/tests/test_material_status_service.py -q`

Expected: PASS

- [ ] **Step 3: 记录未自动验证部分**

注明前端当前未运行自动化测试，仅完成静态代码同步。
