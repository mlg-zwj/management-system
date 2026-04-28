# 发给订单管理 ERP 同事：当前项目业务接口清单

> 生成时间：2026-04-17
> 适用环境：`http://192.168.3.52:80/dev-api`
> Swagger：`http://192.168.3.52:80/dev-api/docs`
> 鉴权方式：`Authorization: Bearer <token>`

## 1. 先给 ERP 同事的说明

这份文档整理的是**当前项目已经落地的业务模块接口**，用于给订单管理 ERP 同事对接参考。

本次清单基于当前后端控制器代码盘点生成，**不包含**纯后台管理/运维类接口，例如：

- 用户、角色、菜单、部门、岗位
- 日志、缓存、在线用户、服务器监控
- AI 管理、代码生成工具

如果 ERP 同事还需要这些后台接口，再单独补一份即可。

## 2. Token 和联调说明

### 2.1 当前联调地址

- Base URL：`http://192.168.3.52:80/dev-api`
- Swagger：`http://192.168.3.52:80/dev-api/docs`

### 2.2 当前鉴权方式

- 登录接口：`POST /login`
- 受保护接口统一使用：`Authorization: Bearer <token>`

### 2.3 当前 token 时效

当前代码配置如下：

- `JWT_EXPIRE_MINUTES = 14400000`
- `JWT_REDIS_EXPIRE_MINUTES = 14400000`

说明：

- JWT 名义有效期为 14400000 分钟（约 10000 天）
- Redis 会话有效期也已延长到 14400000 分钟（约 10000 天）

### 2.4 已放在 output 目录的脚本

我已经额外放了一套可直接发给 ERP 同事使用的脚本：

- `output/生成ERP对接Token.bat`
- `output/生成ERP对接Token.ps1`

使用方式：

1. 双击 `生成ERP对接Token.bat`
2. 脚本会自动登录并校验 token
3. token 会写入同目录下的 `最新ERP对接Token.txt`
4. 默认还会尝试复制到剪贴板

### 2.5 本地实测

2026-04-17 17:12:48 +08:00 已实测以下流程通过：

- `POST /login`
- `GET /production/workOrder/list?pageNum=1&pageSize=1`

## 3. 接口清单

说明：

- 以下路径均为**相对路径**
- 调用时请统一拼接 Base URL：`http://192.168.3.52:80/dev-api`
- 表格里按“业务模块”分组

## 4. 鉴权与公共接口

| 模块 | 方法 | 路径 | 说明 |
|---|---|---|---|
| 验证码 | GET | `/captchaImage` | 获取验证码 |
| 登录 | POST | `/login` | 登录获取 token |
| 当前用户信息 | GET | `/getInfo` | 获取当前登录用户 |
| 当前用户路由 | GET | `/getRouters` | 获取当前用户菜单/路由 |
| 退出登录 | POST | `/logout` | 退出登录 |
| 通用上传 | POST | `/common/upload` | 文件上传 |
| 通用下载 | GET | `/common/download` | 文件下载 |
| 资源下载 | GET | `/common/download/resource` | 资源文件下载 |

## 5. 生产与排产

### 5.1 工单管理

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/production/workOrder/list` | 工单分页列表 |
| GET | `/production/workOrder/pending/list` | 待排产工单列表 |
| POST | `/production/workOrder` | 新增工单 |
| PUT | `/production/workOrder` | 编辑工单 |
| DELETE | `/production/workOrder/{work_order_ids}` | 删除工单 |
| GET | `/production/workOrder/candidates` | 可生成工单零件列表 |
| POST | `/production/workOrder/generate` | 批量生成工单 |
| POST | `/production/workOrder/schedule/writeback` | 排产结果回写 |
| POST | `/production/workOrder/schedule/fail` | 排产失败回写 |
| POST | `/production/workOrder/abnormal/repair` | 工单发起整修单 |
| GET | `/production/workOrder/{work_order_id}/design-impact` | 工单设变影响分析 |
| POST | `/production/workOrder/design-impact/mark` | 标记工单设变影响 |
| POST | `/production/workOrder/rework/create` | 派生返工工单 |
| POST | `/production/workOrder/reschedule/request` | 提交工单重排申请 |
| POST | `/production/workOrder/reschedule/handle` | 处理工单重排申请 |
| GET | `/production/workOrder/{work_order_id}` | 工单详情 |

### 5.2 排产管理

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/system/productionSchedule/list` | 排产单列表 |
| GET | `/system/productionSchedule/{id}` | 排产单详情 |
| POST | `/system/productionSchedule` | 新增排产单 |
| PUT | `/system/productionSchedule` | 编辑排产单 |
| DELETE | `/system/productionSchedule/{ids}` | 删除排产单 |
| PUT | `/system/productionSchedule/{id}/confirm` | 确认排产 |
| PUT | `/system/productionSchedule/{id}/cancel` | 取消排产 |
| GET | `/system/productionSchedule/molds/available` | 可排产模具列表 |
| GET | `/system/productionSchedule/{schedule_id}/details` | 排产明细列表 |
| POST | `/system/productionSchedule/details` | 新增排产明细 |
| POST | `/system/productionSchedule/details/batch` | 批量新增排产明细 |
| PUT | `/system/productionSchedule/details` | 编辑排产明细 |
| DELETE | `/system/productionSchedule/details/{ids}` | 删除排产明细 |
| PUT | `/system/productionSchedule/details/{detail_id}/start` | 开始生产 |
| PUT | `/system/productionSchedule/details/{detail_id}/complete` | 完成生产 |
| POST | `/system/productionSchedule/algorithm/auto` | 自动排产 |
| POST | `/system/productionSchedule/algorithm/backward` | 倒排 |
| POST | `/system/productionSchedule/algorithm/gantt` | 生成甘特图数据 |

### 5.3 工艺与工序

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/system/process/list` | 工艺列表 |
| GET | `/system/process/{process_id}` | 工艺详情 |
| GET | `/system/process/numbers/all` | 全部工艺编号 |
| POST | `/system/process` | 新增工艺 |
| PUT | `/system/process` | 编辑工艺 |
| DELETE | `/system/process/{process_ids}` | 删除工艺 |
| GET | `/system/process/{process_id}/operations` | 工艺下工序 |
| PUT | `/system/process/{process_id}/operations` | 更新工艺工序关系 |
| GET | `/system/operation/list` | 工序列表 |
| GET | `/system/operation/{operation_id}` | 工序详情 |
| POST | `/system/operation` | 新增工序 |
| PUT | `/system/operation` | 编辑工序 |
| DELETE | `/system/operation/{operation_ids}` | 删除工序 |

### 5.4 报工与生产执行

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/production/procedureWorkReport/list` | 工序报工列表 |
| GET | `/production/procedureWorkReport/orders` | 工序报工工单/订单列表 |
| GET | `/production/procedureWorkReport/{report_id}` | 工序报工详情 |
| POST | `/production/procedureWorkReport` | 新增工序报工 |
| DELETE | `/production/procedureWorkReport/{report_ids}` | 删除工序报工 |
| GET | `/production/workReport/list` | 工单报工记录列表 |
| POST | `/production/workReport` | 新增工单报工 |
| DELETE | `/production/workReport/{work_report_ids}` | 删除工单报工 |
| GET | `/production/workReport/{work_report_id}` | 工单报工详情 |
| GET | `/production/workReport/mobile/list` | 移动端报工列表 |
| GET | `/production/workReport/mobile/orders` | 移动端报工订单列表 |
| POST | `/production/workReport/mobile/save` | 移动端保存报工 |

### 5.5 生产异常与驾驶舱

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/production/exception/list` | 生产异常列表 |
| GET | `/production/exception/{exception_id}` | 生产异常详情 |
| POST | `/production/exception` | 新增生产异常 |
| POST | `/production/exception/update` | 处理生产异常 |
| GET | `/production/dashboard/overview` | 生产驾驶舱概览 |
| GET | `/production/dashboard/bom-overview` | 生产驾驶舱 BOM 概览 |


## 7. 模具、零件、BOM 与组装

### 7.1 模具 

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/system/mold/list` | 模具列表 |
| POST | `/system/mold` | 新增模具 |
| PUT | `/system/mold` | 编辑模具 |
| DELETE | `/system/mold/{mold_ids}` | 删除模具 |
| GET | `/system/mold/{mold_id}` | 模具详情 |
| GET | `/system/mold/amount/{mold_id}` | 模具金额信息 |
| GET | `/system/mold/amount/list/mold/{mold_id}` | 单模具金额列表 |
| GET | `/system/mold/amount/list/{project_id}` | 项目下模具金额列表 |
| POST | `/system/mold/amount` | 新增模具金额 |
| PUT | `/system/mold/amount` | 编辑模具金额 |
| DELETE | `/system/mold/amount/{amount_id}` | 删除模具金额 |

### 7.2 零件与 BOM

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/system/part/list` | 零件列表 |
| GET | `/system/part/{part_id}` | 零件详情 |
| GET | `/system/part/{part_id}/operations` | 零件工艺工序 |
| POST | `/system/part` | 新增零件 |
| PUT | `/system/part` | 编辑零件 |
| DELETE | `/system/part/{part_ids}` | 删除零件 |
| POST | `/system/part/import` | 导入零件 Excel |
| POST | `/system/part/import-json` | 导入零件 JSON |
| GET | `/system/bom/list` | BOM 列表 |
| GET | `/system/bom/{bom_id}` | BOM 详情 |
| POST | `/system/bom` | 新增 BOM |
| PUT | `/system/bom` | 编辑 BOM |
| DELETE | `/system/bom/{bom_ids}` | 删除 BOM |
| GET | `/system/bom/shortage/{mold_id}` | 模具 BOM 缺料 |
| GET | `/system/bom/report/mold-summary` | BOM 模具汇总报表 |
| GET | `/system/bom/report/material-summary` | BOM 物料汇总报表 |
| GET | `/system/bom/report/purchase-progress` | BOM 采购进度报表 |
| GET | `/system/bom/report/pending-purchase` | BOM 待采购报表 |

### 7.3 组装与齐套

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/system/assembly/list` | 组装列表 |
| GET | `/system/assembly/{assembly_id}` | 组装详情 |
| POST | `/system/assembly` | 新增组装 |
| PUT | `/system/assembly` | 编辑组装 |
| DELETE | `/system/assembly/{assembly_ids}` | 删除组装 |
| PUT | `/system/assembly/{assembly_id}/start` | 开始组装 |
| PUT | `/system/assembly/{assembly_id}/complete` | 完成组装 |
| PUT | `/system/assembly/{assembly_id}/cancel` | 中止组装 |
| GET | `/part/check/record/list` | 零件齐套检查记录列表 |
| GET | `/part/check/detail/list` | 零件齐套检查明细列表 |
| GET | `/part/check/record/{record_id}` | 零件齐套检查详情 |
| POST | `/part/check/execute/{mold_id}` | 执行零件齐套检查 |
| DELETE | `/part/check/{record_ids}` | 删除零件齐套检查记录 |

## 8. 物料与仓储

### 8.1 物料主数据与批次

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/system/material/list` | 物料列表 |
| GET | `/system/material/{id}` | 物料详情 |
| POST | `/system/material` | 新增物料 |
| PUT | `/system/material` | 编辑物料 |
| DELETE | `/system/material/{ids}` | 删除物料 |
| GET | `/material/batch/list` | 物料批次列表 |
| GET | `/material/batch/{material_batch_id}` | 物料批次详情 |
| DELETE | `/material/batch/{material_batch_ids}` | 删除物料批次 |
| GET | `/system/material/supplier/list` | 物料供应商列表 |
| GET | `/system/material/supplier/options/{material_id}` | 按物料查询供应商选项 |
| GET | `/system/material/supplier/partner-options` | 供应商伙伴选项 |
| GET | `/system/material/supplier/{id}` | 物料供应商详情 |
| POST | `/system/material/supplier` | 新增物料供应商 |
| PUT | `/system/material/supplier` | 编辑物料供应商 |
| DELETE | `/system/material/supplier/{ids}` | 删除物料供应商 |

### 8.2 入库、齐套与分配

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/material/check/record/list` | 物料齐套检查记录列表 |
| GET | `/material/check/detail/list` | 物料齐套检查明细列表 |
| GET | `/material/check/record/{record_id}` | 物料齐套检查详情 |
| POST | `/material/check/execute/{mold_id}` | 执行物料齐套检查 |
| DELETE | `/material/check/{record_ids}` | 删除物料齐套检查记录 |
| GET | `/material/inbound/list` | 入库单列表 |
| GET | `/material/inbound/{material_inbound_id}` | 入库单详情 |
| POST | `/material/inbound` | 新增入库单 |
| PUT | `/material/inbound` | 编辑入库单 |
| DELETE | `/material/inbound/{material_inbound_ids}` | 删除入库单 |
| PUT | `/material/inbound/{material_inbound_id}/confirm` | 确认入库 |
| GET | `/material/inbound/detail/list` | 入库明细列表 |
| GET | `/material/inbound/detail/byInboundId/{inbound_id}` | 按入库单查询明细 |
| GET | `/material/inbound/detail/{material_inbound_detail_id}` | 入库明细详情 |
| POST | `/material/inbound/detail` | 新增入库明细 |
| PUT | `/material/inbound/detail` | 编辑入库明细 |
| DELETE | `/material/inbound/detail/{material_inbound_detail_ids}` | 删除入库明细 |
| WS | `/material/inbound/ws` | 入库推送 WebSocket |
| GET | `/inbound/allocation/list` | 入库分配列表 |
| GET | `/inbound/allocation/{allocation_id}` | 入库分配详情 |
| GET | `/inbound/allocation/requirements/{material_id}` | 查询物料需求模具列表 |
| POST | `/inbound/allocation/allocate` | 将入库物料分配到模具 |
| DELETE | `/inbound/allocation/{allocation_ids}` | 删除入库分配 |

### 8.3 仓库与移动端仓储接口

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/system/warehouse/list` | 仓库列表 |
| GET | `/system/warehouse/{warehouse_id}` | 仓库详情 |
| POST | `/system/warehouse` | 新增仓库 |
| PUT | `/system/warehouse` | 编辑仓库 |
| DELETE | `/system/warehouse/{warehouse_ids}` | 删除仓库 |
| GET | `/material/mobile/materials` | 移动端物料选项 |
| GET | `/material/mobile/warehouses` | 移动端仓库选项 |
| GET | `/material/mobile/partners` | 移动端伙伴选项 |
| GET | `/material/mobile/batches` | 移动端批次选项 |
| GET | `/material/mobile/inbound/list` | 移动端入库列表 |
| POST | `/material/mobile/inbound/save` | 移动端保存入库 |
| GET | `/material/mobile/outbound/list` | 移动端出库列表 |
| POST | `/material/mobile/outbound/save` | 移动端保存出库 |

## 9. 采购与委外

### 9.1 采购申请与采购单

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/purchase/request/list` | 采购申请列表 |
| GET | `/purchase/request/{purchase_request_id}` | 采购申请详情 |
| POST | `/purchase/request` | 新增采购申请 |
| PUT | `/purchase/request` | 编辑采购申请 |
| DELETE | `/purchase/request/{purchase_request_ids}` | 删除采购申请 |
| PUT | `/purchase/request/approve/{purchase_request_id}` | 审批采购申请 |
| PUT | `/purchase/request/cancel/{purchase_request_id}` | 取消采购申请 |
| GET | `/purchase/request/detail/list` | 采购申请明细列表 |
| GET | `/purchase/request/detail/{purchase_request_detail_id}` | 采购申请明细详情 |
| POST | `/purchase/request/detail` | 新增采购申请明细 |
| PUT | `/purchase/request/detail` | 编辑采购申请明细 |
| DELETE | `/purchase/request/detail/{purchase_request_detail_ids}` | 删除采购申请明细 |
| GET | `/purchase/order/list` | 采购单列表 |
| GET | `/purchase/order/{purchase_order_id}` | 采购单详情 |
| GET | `/purchase/order/detail/list/{order_id}` | 采购单明细列表 |
| POST | `/purchase/order` | 新增采购单 |
| PUT | `/purchase/order` | 编辑采购单 |
| DELETE | `/purchase/order/{purchase_order_ids}` | 删除采购单 |
| PUT | `/purchase/order/{purchase_order_id}/confirm` | 确认采购单 |
| POST | `/purchase/order/split/preview` | 采购申请拆分预览 |
| POST | `/purchase/order/split/create` | 采购申请拆分生成采购单 |

### 9.2 委外管理

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/system/outsourceOrder/list` | 委外工单列表 |
| GET | `/system/outsourceOrder/{outsource_order_id}` | 委外工单详情 |
| POST | `/system/outsourceOrder` | 新增委外工单 |
| PUT | `/system/outsourceOrder` | 编辑委外工单 |
| DELETE | `/system/outsourceOrder/{outsource_order_ids}` | 删除委外工单 |
| POST | `/system/outsourceOrder/send/{outsource_order_id}` | 发单 |
| POST | `/system/outsourceOrder/complete/{outsource_order_id}` | 完成委外工单 |
| POST | `/system/outsourceOrder/cancel/{outsource_order_id}` | 取消委外工单 |
| GET | `/system/outsourceOrder/tracking/{outsource_order_id}` | 委外跟踪记录列表 |
| POST | `/system/outsourceOrder/tracking` | 新增委外跟踪记录 |

## 10. 项目、合同、交付、设变与整修

### 10.1 项目与项目节点

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/system/project/list` | 项目列表 |
| GET | `/system/project/{project_id}` | 项目详情 |
| POST | `/system/project` | 新增项目 |
| PUT | `/system/project` | 编辑项目 |
| DELETE | `/system/project/{project_ids}` | 删除项目 |
| POST | `/system/project/export` | 导出项目 |
| POST | `/system/project/import` | 导入项目 Excel |
| GET | `/system/project/{project_id}/outsourcePackage` | 项目外部整套承接记录 |
| PUT | `/system/project/{project_id}/outsourcePackage` | 保存项目外部整套承接记录 |
| GET | `/system/project/{project_id}/outsourcePackage/trace` | 项目外部整套承接跟踪 |
| GET | `/system/project/{project_id}/designChanges` | 项目设变记录 |
| POST | `/system/project/{project_id}/designChanges` | 新增项目设变记录 |
| POST | `/system/project/designChanges/{design_change_id}/submit` | 提交项目设变 |
| POST | `/system/project/designChanges/review` | 评审项目设变 |
| POST | `/system/project/designChanges/confirm` | 确认项目设变 |
| GET | `/system/project/{project_id}/delayAgreements` | 项目延期协议 |
| POST | `/system/project/{project_id}/delayAgreements` | 新增延期协议 |
| PUT | `/system/project/{project_id}/delayAgreements` | 编辑延期协议 |
| GET | `/system/project/{project_id}/qualityAgreements` | 项目质量协议 |
| POST | `/system/project/{project_id}/qualityAgreements` | 新增质量协议 |
| PUT | `/system/project/{project_id}/qualityAgreements` | 编辑质量协议 |
| GET | `/system/projectNode/list` | 项目节点列表 |
| GET | `/system/projectNode/project/{project_id}` | 按项目查询节点 |
| GET | `/system/projectNode/progress/{project_id}` | 项目进度 |
| GET | `/system/projectNode/{project_node_id}` | 节点详情 |
| POST | `/system/projectNode` | 新增项目节点 |
| POST | `/system/projectNode/batch` | 批量新增项目节点 |
| PUT | `/system/projectNode` | 编辑项目节点 |
| PUT | `/system/projectNode/progress` | 更新节点进度 |
| DELETE | `/system/projectNode/{project_node_ids}` | 删除项目节点 |

### 10.2 合同与 PDF 导入

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/system/contract/list` | 合同列表 |
| GET | `/system/contract/{contract_id}` | 合同详情 |
| GET | `/system/contract/detail/no/{contract_no}` | 按合同编号查详情 |
| POST | `/system/contract` | 新增合同 |
| PUT | `/system/contract` | 编辑合同 |
| DELETE | `/system/contract/{contract_id}` | 删除合同 |
| POST | `/system/contract/export` | 导出合同 |
| GET | `/system/contract/attachment/preview` | 预览合同附件 |
| GET | `/system/contract/change/list/{contract_id}` | 合同变更列表 |
| GET | `/system/contract/change/{change_id}` | 合同变更详情 |
| POST | `/system/contract/change` | 新增合同变更 |
| PUT | `/system/contract/change` | 编辑合同变更 |
| DELETE | `/system/contract/change/{change_id}` | 删除合同变更 |
| GET | `/system/contract/paymentPlan/list/{contract_id}` | 合同付款计划列表 |
| POST | `/system/contract/paymentPlan` | 新增付款计划 |
| PUT | `/system/contract/paymentPlan` | 编辑付款计划 |
| DELETE | `/system/contract/paymentPlan/{plan_id}` | 删除付款计划 |
| GET | `/system/contract/paymentRecord/list/{contract_id}` | 合同付款记录列表 |
| POST | `/system/contract/paymentRecord` | 新增付款记录 |
| PUT | `/system/contract/paymentRecord` | 编辑付款记录 |
| DELETE | `/system/contract/paymentRecord/{record_id}` | 删除付款记录 |
| POST | `/system/contract/pdf/upload` | 上传 PDF |
| GET | `/system/contract/pdf/files` | 已上传 PDF 文件列表 |
| POST | `/system/contract/pdf/extract` | OCR 提取 PDF |
| POST | `/system/contract/pdf/analyze` | LLM 分析 PDF |
| POST | `/system/contract/pdf/process` | PDF 全流程处理 |
| GET | `/system/contract/pdf/source/{filename}` | 下载 PDF 原文件 |
| GET | `/system/contract/pdf/excel/{filename}` | 下载 Excel |
| GET | `/system/contract/pdf/excel/preview/{filename}` | 预览 Excel 内容 |
| POST | `/system/contract/pdf/excel/upload` | 上传 Excel |
| POST | `/system/contract/pdf/excel/prepare-chat-attachment` | 准备聊天附件 Excel |
| POST | `/system/contract/pdf/excel/import` | 导入解析后的 Excel 数据 |
| GET | `/system/contract/pdf/excel/list` | Excel 文件列表 |

### 10.3 试模、交付、伙伴、设变、整修

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/trialMold/list` | 试模记录列表 |
| GET | `/trialMold/{trial_id}` | 试模记录详情 |
| POST | `/trialMold` | 新增试模记录 |
| PUT | `/trialMold` | 编辑试模记录 |
| PUT | `/trialMold/{trial_id}/start` | 开始试模 |
| PUT | `/trialMold/{trial_id}/complete` | 完成试模 |
| DELETE | `/trialMold/{trial_ids}` | 删除试模记录 |
| GET | `/delivery/list` | 交付记录列表 |
| GET | `/delivery/{delivery_id}` | 交付记录详情 |
| POST | `/delivery` | 新增交付记录 |
| PUT | `/delivery` | 编辑交付记录 |
| PUT | `/delivery/{delivery_id}/deliver` | 发货 |
| PUT | `/delivery/{delivery_id}/receive` | 签收 |
| DELETE | `/delivery/{delivery_ids}` | 删除交付记录 |
| GET | `/system/partner/list` | 合作伙伴列表 |
| GET | `/system/partner/{partner_id}` | 合作伙伴详情 |
| POST | `/system/partner` | 新增合作伙伴 |
| PUT | `/system/partner` | 编辑合作伙伴 |
| DELETE | `/system/partner/{partner_ids}` | 删除合作伙伴 |
| GET | `/designChange/apply/list` | 设变申请列表 |
| GET | `/designChange/apply/{design_change_id}` | 设变申请详情 |
| POST | `/designChange/apply` | 新增设变申请 |
| PUT | `/designChange/apply` | 编辑设变申请 |
| DELETE | `/designChange/apply/{design_change_ids}` | 删除设变申请 |
| POST | `/designChange/apply/submit/{design_change_id}` | 提交设变申请 |
| POST | `/designChange/apply/review` | 评审设变申请 |
| POST | `/designChange/apply/confirm` | 确认设变申请 |
| GET | `/designChange/apply/analyze` | 设变影响分析 |
| GET | `/designChange/apply/item/list/{change_id}` | 设变明细列表 |
| POST | `/designChange/apply/item` | 新增设变明细 |
| POST | `/designChange/apply/item/batch` | 批量新增设变明细 |
| PUT | `/designChange/apply/item` | 编辑设变明细 |
| DELETE | `/designChange/apply/item/{item_ids}` | 删除设变明细 |
| POST | `/designChange/apply/item/execute` | 执行设变明细 |
| GET | `/system/deliveryChange/list` | 交付变更列表 |
| GET | `/system/deliveryChange/{id}` | 交付变更详情 |
| POST | `/system/deliveryChange` | 新增交付变更 |
| PUT | `/system/deliveryChange` | 编辑交付变更 |
| DELETE | `/system/deliveryChange/{ids}` | 删除交付变更 |
| PUT | `/system/deliveryChange/approve` | 审批交付变更 |
| GET | `/system/repair/list` | 整修单列表 |
| GET | `/system/repair/{repair_order_id}` | 整修单详情 |
| GET | `/system/repair/{repair_order_id}/flow` | 整修流程详情 |
| GET | `/system/repair/attachment/preview` | 预览整修附件 |
| POST | `/system/repair` | 新增整修单 |
| PUT | `/system/repair` | 编辑整修单 |
| DELETE | `/system/repair/{repair_order_ids}` | 删除整修单 |
| POST | `/system/repair/{repair_order_id}/submit` | 提交整修审批 |
| POST | `/system/repair/{repair_order_id}/approve` | 审批整修单 |
| POST | `/system/repair/{repair_order_id}/plan` | 提交整改方案 |
| POST | `/system/repair/{repair_order_id}/plan/review` | 评审整改方案 |
| POST | `/system/repair/{repair_order_id}/progress` | 上报整改进度 |
| POST | `/system/repair/{repair_order_id}/acceptance/submit` | 提交验收 |
| POST | `/system/repair/{repair_order_id}/acceptance/review` | 执行验收 |
| POST | `/system/repair/{repair_order_id}/complete` | 闭环完成 |
| POST | `/system/repair/{repair_order_id}/close` | 关闭整修单 |

## 11. 给 ERP 同事的建议

建议先按下面优先级联调：

1. 登录与 token：`/login`
2. 工单与待排产：`/production/workOrder/list`、`/production/workOrder/pending/list`、`/production/workOrder/{id}`
3. 基础主数据：`/system/mold/list`、`/system/part/list`、`/system/process/list`、`/system/operation/list`
4. 设备能力：`/system/equipment/list`、`/system/equipmentOperation/list`、`/system/equipmentTimeWindow/list`
5. 物料齐套与入库：`/material/check/record/list`、`/material/inbound/list`、`/material/batch/list`
6. 回写接口：`/production/workOrder/schedule/writeback`、`/production/workOrder/schedule/fail`

如果需要，我下一步可以继续补一版“只保留 ERP 真正要接的核心接口版”，把这份全量清单再收缩成 1 到 2 页的对接文档。
