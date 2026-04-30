# 到货确认承接与旧菜单清理实施方案

**日期**：2026-04-30

## 1. 背景

本轮已经完成第一阶段收口：

- 普通采购不再允许从“发货处理”直接入库
- `supplierDelivery` 页面已降级为跳转壳页
- 采购总览入口已改为进入“到货确认”
- 工作台节点文案已从“发货处理”调整为“发货执行”

但还存在两个尾项没有完成：

1. 到货确认页虽然已成为主执行入口，但发货信息承接还不够完整，用户仍可能需要额外进入旧页面查信息。
2. 后台菜单与权限口径仍保留“供应商发货单 / 发货处理”旧入口，容易造成使用认知混乱。

## 2. 本轮目标

本轮只做两个目标，不扩散范围：

### 2.1 到货确认页补足发货详情承接

让用户在到货确认页内就能看到原发货处理页最常用的信息，不再需要把旧页当作执行前置页。

重点补足：

- 发货单号
- 供应商
- 采购来源
- 物流单号
- 发货时间
- 预计到货时间
- 发货总数量
- 已确认到货
- 待确认数量
- 待入库数量
- 异常记录摘要（如有）

目标口径：

```text
发货事实查看 -> 到货确认 -> 进入入库
```

即：查看和执行统一收口到“到货确认”。

### 2.2 清理旧菜单入口

清理“采购管理”下仍以旧语义暴露给用户的菜单项，避免用户继续从菜单理解成：

```text
采购订单 -> 发货处理 -> 入库
```

本轮清理原则：

- 删除或隐藏 `purchase/supplierDelivery/index` 菜单
- 保留 `supplierDeliveryException` 异常处理入口
- 保留后端查询权限，但停用“发货单直入库”相关按钮权限
- 菜单主线统一为：

```text
采购工作台
采购申请
拆单分组
采购决策
采购订单
到货确认
异常处理
直送委外
```

## 3. 实施范围

### 前端

- `ruoyi-fastapi-frontend/src/views/purchase/arrivalConfirm/index.vue`
- `ruoyi-fastapi-frontend/src/api/purchase/arrivalConfirm.js`
- `ruoyi-fastapi-frontend/src/views/purchase/supplierDelivery/index.vue`

### 后端

- `ruoyi-fastapi-backend/module_admin/entity/vo/purchase_arrival_confirm_vo.py`
- `ruoyi-fastapi-backend/module_admin/service/purchase_arrival_confirm_service.py`

### 菜单 SQL

- 新增一份第 6 版后续菜单清理 SQL

## 4. 详细实施思路

## 4.1 到货确认详情补足

当前到货确认页已经有：

- 发货单号
- 供应商
- 发货总数量
- 已确认到货
- 异常量
- 待确认
- 待入库

本轮补足以下字段到详情模型和前端展示：

- `logistics_no`
- `delivery_time`
- `expected_arrival_time`
- `received_qty`
- `return_qty`

如果后端详情里已有异常列表能力，优先直接复用；
如果当前返回模型未带异常列表，则本轮先补“异常数量摘要”，不在本轮扩展完整异常分页明细。

## 4.2 supplierDelivery 页面处理策略

本轮不恢复该页执行能力，也不重新扩展它的展示。

继续保持：

- 访问旧页面自动跳转到到货确认页
- 给出提示“发货处理页已停用”

这样可以兼容老菜单、旧收藏链接和历史跳转。

## 4.3 菜单清理策略

使用 SQL 对 `sys_menu` 做收口：

- 删除采购管理下 `component = 'purchase/supplierDelivery/index'` 的菜单项
- 同步删除该菜单对应的 `sys_role_menu` 关联
- 删除其下属功能按钮菜单：
  - `purchase:supplierDelivery:remove`
  - `purchase:supplierDelivery:edit`
  - `purchase:supplierDelivery:query`
  - `purchase:supplierDelivery:inbound`

注意：

- 不清理 `purchase:supplierDeliveryException:*`
- 不动 `purchase:supplierDelivery:list/query` 这类后端鉴权字符串的代码级定义，本轮只处理菜单暴露层
- 到货确认页当前仍沿用 `purchase:supplierDelivery:*` 部分权限口径，后续如要重构权限，可单独开一轮

## 5. 风险与控制

### 风险 1：旧菜单删除后，历史路由收藏仍访问旧页

控制：

- 保留 `supplierDelivery/index.vue` 跳转壳页

### 风险 2：到货确认页信息承接不完整，用户找不到物流/发货信息

控制：

- 本轮优先补足详情页关键发货字段

### 风险 3：权限口径完全重构会波及较大

控制：

- 本轮只清理菜单与按钮暴露，不做权限字符串重构

## 6. 验收标准

完成后应满足：

1. 用户从采购视图、工作台、旧菜单进入时，最终都落到“到货确认”。
2. 到货确认页可以直接查看发货核心信息，不需要再依赖旧页做前置查看。
3. 采购管理菜单中不再存在“供应商发货单 / 发货处理”独立菜单项。
4. 普通采购主链路在页面层面的用户认知统一为：

```text
采购订单 -> 到货确认 -> 入库确认
```

## 7. 本轮不做

本轮明确不做：

- 到货确认权限模型重命名
- 异常处理模型重构
- 直送委外工作台总览并入
- 入库页结构性重做

本轮只做“主入口承接”和“旧菜单清理”。
