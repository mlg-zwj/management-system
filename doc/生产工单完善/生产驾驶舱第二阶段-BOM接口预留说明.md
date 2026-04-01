# 生产驾驶舱第二阶段-BOM接口预留说明

## 1. 本次开发目标

本次开发对应《生产管理驾驶舱设计方案》中的第二阶段，但当前 BOM 模块尚未正式合并，因此本次目标不是接入真实 BOM 统计，而是：

1. 预留统一的 BOM 驾驶舱接口
2. 在驾驶舱页面增加“齐套与缺料”区块
3. 用占位结构固定前后端数据契约
4. 等 BOM 项目组正式接入后，只替换接口实现，不改页面结构

---

## 2. 本次改动文件

## 2.1 后端文件

1. [production_dashboard_service.py](/d:/management-system/ruoyi-fastapi-backend/module_admin/service/production_dashboard_service.py)
2. [production_dashboard_controller.py](/d:/management-system/ruoyi-fastapi-backend/module_admin/controller/production_dashboard_controller.py)

## 2.2 前端文件

1. [dashboard.js](/d:/management-system/ruoyi-fastapi-frontend/src/api/production/dashboard.js)
2. [index.vue](/d:/management-system/ruoyi-fastapi-frontend/src/views/production/dashboard/index.vue)

## 2.3 文档文件

1. [生产管理驾驶舱设计方案.md](/d:/management-system/doc/生产管理驾驶舱设计方案.md)
2. [生产驾驶舱第二阶段-BOM接口预留说明.md](/d:/management-system/doc/生产驾驶舱第二阶段-BOM接口预留说明.md)

---

## 3. 新增接口

新增接口：

`GET /production/dashboard/bom-overview`

当前返回的是占位结构，不接真实 BOM 逻辑。

当前返回示例：

```json
{
  "connected": false,
  "materialCompleteMolds": 0,
  "shortageMolds": 0,
  "shortageParts": 0,
  "blockedWorkOrders": 0,
  "completeRate": 0,
  "todayInboundAffectedWorkOrders": 0,
  "message": "BOM模块未正式接入，当前为驾驶舱第二阶段预留接口"
}
```

---

## 4. 页面改动说明

驾驶舱页面已新增第二阶段区块：

`齐套与缺料`

当前展示内容：

1. 齐套模具
2. 缺料模具
3. 缺料零件
4. 阻塞工单

但当前这些值全部来自占位接口，不代表真实 BOM 结果。

页面同时增加了明确提示：

`BOM模块未正式接入，当前为预留占位数据`

这样可以避免误解为“驾驶舱已经正式接上 BOM”。

---

## 5. 为什么当前不直接接 BOM 逻辑

当前不建议硬接 BOM 临时逻辑，原因如下：

1. BOM 项目组尚未正式合并
2. 齐套、缺料、阻塞口径还未冻结
3. 如果现在用临时字段硬算，后续正式接入时大概率返工

因此，本次采取的方案是：

```text
先固定接口结构
先固定页面区块
后续只替换接口实现
```

---

## 6. 后续接入方式建议

等 BOM 项目组正式接入后，建议由其输出或确认以下数据：

1. `materialCompleteMolds`
2. `shortageMolds`
3. `shortageParts`
4. `blockedWorkOrders`
5. `completeRate`
6. `todayInboundAffectedWorkOrders`
7. `message`

推荐口径：

1. `materialCompleteMolds`
   齐套模具数

2. `shortageMolds`
   缺料模具数

3. `shortageParts`
   缺料零件数

4. `blockedWorkOrders`
   因 BOM 不齐套导致无法下发或排产的工单数

5. `completeRate`
   BOM 齐套率

6. `todayInboundAffectedWorkOrders`
   今日因入库导致状态变化的工单数

## 6.1 推荐对接方式

推荐后续对接时：

1. 保持接口路径不变
2. 保持返回字段不变
3. 只在后端 service 内替换占位实现

这样前端驾驶舱页面无需调整结构。

---

## 7. 当前可验证内容

当前阶段可验证：

1. 驾驶舱页面是否出现“齐套与缺料”区块
2. 是否能正常调用 `/production/dashboard/bom-overview`
3. 是否显示占位数据
4. 是否明确提示“待 BOM 接入”

---

## 8. 当前未完成内容

本次未实现：

1. 真实 BOM 数据统计
2. 缺料阻塞工单联动
3. 今日入库影响工单统计

这些需要等 BOM 模块正式合并后继续开发。
