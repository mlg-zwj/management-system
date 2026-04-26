# 订单 ERP 当前系统接口整理
> 整理时间：2026-04-25
> 整理人：订单 ERP 开发侧
> 整理依据：`ruoyi-fastapi-backend` 当前代码中的控制器路由定义自动扫描结果
> 说明：本清单覆盖 `module_admin/controller`、`module_generator/controller`、`module_ai/controller` 中已定义的 HTTP 接口；不含静态文件挂载，不含排产独立系统接口。

---

## 一、系统文档入口

- Swagger：`/docs`
- ReDoc：`/redoc`
- OpenAPI JSON：`/openapi.json`
- 代理 Swagger：`/proxy-docs`
- 代理 ReDoc：`/proxy-redoc`
- 代理 OpenAPI JSON：`/proxy-openapi.json`

---

## 二、认证与通用返回约定

### 1. 认证接口

- `POST /login`：登录，返回 `token`
- `POST /logout`：退出登录
- `GET /getInfo`：获取当前登录用户信息
- `GET /getRouters`：获取当前用户可访问路由
- `POST /register`：用户注册

### 2. 鉴权方式

- 大部分业务接口需要请求头：`Authorization: Bearer <token>`
- 登录接口为表单提交，核心字段包括 `username`、`password`，并支持 `code`、`uuid` 等验证码字段

### 3. 通用成功返回格式

```json
{
  "code": 200,
  "msg": "操作成功",
  "success": true,
  "time": "2026-04-25T19:00:00",
  "data": {},
  "rows": []
}
```

说明：不同接口会按需返回 `data`、`rows`，分页接口通常还会包含 `pageNum`、`pageSize`、`total`、`hasNext`。

### 4. 常见错误返回

- 未登录或登录过期：`code = 401`
- 无权限：`code = 403`
- 业务失败或系统异常：`code = 500` 或业务自定义错误码

---

## 三、接口规模统计

- 接口总数：`583`
- `DELETE`：`79`
- `GET`：`243`
- `POST`：`156`
- `PUT`：`105`

### 按一级路径统计

| 一级路径 | 数量 |
| --- | ---: |
| `/system` | 331 |
| `/purchase` | 43 |
| `/production` | 36 |
| `/monitor` | 31 |
| `/material` | 29 |
| `/ai` | 22 |
| `/designChange` | 15 |
| `/supplier` | 13 |
| `/workflow` | 12 |
| `/tool` | 11 |
| `/delivery` | 5 |
| `/inbound` | 5 |
| `/part` | 5 |
| `/trialMold` | 5 |
| `/schedule` | 4 |
| `/common` | 3 |
| `/scheduling` | 3 |
| `/d` | 2 |
| `/g` | 2 |
| `/l` | 2 |
| `/t` | 2 |
| `/c` | 1 |
| `/r` | 1 |

---

## 四、重点业务模块说明

- `/production/*`：工单、报工、异常、排产结果回写等生产相关接口
- `/system/*`：主数据、设备、模具、零件、项目、BOM、采购、组织权限等系统级接口
- `/material/*`：物料、入库、齐套、移动端物料查询等接口
- `/purchase/*`：采购申请、采购订单、直发、供应商送货等接口
- `/monitor/*`：缓存、日志、定时任务、在线用户等运维接口
- `/workflow/*`：流程审批接口
- `/ai/*`：AI 会话相关接口
- `/tool/*`：代码生成辅助接口

---

## 五、全量接口总表

以下为按控制器归类的当前系统接口清单。

### 数据管理-组装管理

源码：`module_admin/controller/assembly_controller.py`

| 方法 | 路径 | 摘要 |
| --- | --- | --- |
| `POST` | `/system/assembly` | 新增组装接口 |
| `PUT` | `/system/assembly` | 编辑组装接口 |
| `GET` | `/system/assembly/{assembly_id}` | 获取组装详情接口 |
| `PUT` | `/system/assembly/{assembly_id}/cancel` | ä¸­æ–­ç»„è£…æŽ¥å£ |
| `PUT` | `/system/assembly/{assembly_id}/complete` | å®Œæˆç»„è£…æŽ¥å£ |
| `PUT` | `/system/assembly/{assembly_id}/start` | å¼€å§‹ç»„è£…æŽ¥å£ |
| `DELETE` | `/system/assembly/{assembly_ids}` | 删除组装接口 |
| `GET` | `/system/assembly/list` | 获取组装分页列表接口 |

### 设备管理-辅资源管理

源码：`module_admin/controller/auxiliary_resource_controller.py`

| 方法 | 路径 | 摘要 |
| --- | --- | --- |
| `POST` | `/system/auxiliary-resource` | 新增辅资源 |
| `PUT` | `/system/auxiliary-resource` | 修改辅资源 |
| `GET` | `/system/auxiliary-resource/{auxiliary_resource_id}` | 查询辅资源详情 |
| `DELETE` | `/system/auxiliary-resource/{auxiliary_resource_ids}` | 删除辅资源 |
| `GET` | `/system/auxiliary-resource/list` | 查询辅资源列表 |

### 系统管理-BOM管理

源码：`module_admin/controller/bom_controller.py`

| 方法 | 路径 | 摘要 |
| --- | --- | --- |
| `POST` | `/system/bom` | 新增 BOM |
| `PUT` | `/system/bom` | 编辑 BOM |
| `GET` | `/system/bom/{bom_id}` | 获取 BOM 详情 |
| `DELETE` | `/system/bom/{bom_ids}` | 删除 BOM |
| `GET` | `/system/bom/list` | 获取 BOM 分页列表 |
| `GET` | `/system/bom/report/material-summary` | 获取 BOM 按物料汇总报表 |
| `GET` | `/system/bom/report/mold-summary` | 获取 BOM 按模具汇总报表 |
| `GET` | `/system/bom/report/pending-purchase` | 获取 BOM 待采购报表 |
| `GET` | `/system/bom/report/purchase-progress` | 获取 BOM 采购进度报表 |
| `GET` | `/system/bom/shortage/{mold_id}` | 获取模具 BOM 缺料信息 |

### 系统监控-缓存监控

源码：`module_admin/controller/cache_controller.py`

| 方法 | 路径 | 摘要 |
| --- | --- | --- |
| `GET` | `/monitor/cache` | 获取缓存监控信息接口 |
| `DELETE` | `/monitor/cache/clearCacheAll` | 清除所有缓存接口 |
| `DELETE` | `/monitor/cache/clearCacheKey/{cache_key}` | 清除缓存键接口 |
| `DELETE` | `/monitor/cache/clearCacheName/{cache_name}` | 清除缓存名称接口 |
| `GET` | `/monitor/cache/getKeys/{cache_name}` | 获取缓存键列表接口 |
| `GET` | `/monitor/cache/getNames` | 获取缓存名称列表接口 |
| `GET` | `/monitor/cache/getValue/{cache_name}/{cache_key}` | 获取缓存值接口 |

### 验证码模块

源码：`module_admin/controller/captcha_controller.py`

| 方法 | 路径 | 摘要 |
| --- | --- | --- |
| `GET` | `/captchaImage` | 获取图片验证码接口 |

### 通用模块

源码：`module_admin/controller/common_controller.py`

| 方法 | 路径 | 摘要 |
| --- | --- | --- |
| `GET` | `/common/download` | 通用文件下载接口 |
| `GET` | `/common/download/resource` | 通用资源文件下载接口 |
| `POST` | `/common/upload` | 通用文件上传接口 |

### 系统管理-参数管理

源码：`module_admin/controller/config_controller.py`

| 方法 | 路径 | 摘要 |
| --- | --- | --- |
| `POST` | `/system/config` | 新增参数接口 |
| `PUT` | `/system/config` | 编辑参数接口 |
| `GET` | `/system/config/{config_id}` | 获取参数详情接口 |
| `DELETE` | `/system/config/{config_ids}` | 删除参数接口 |
| `GET` | `/system/config/configKey/{config_key}` | 根据参数键查询参数值接口 |
| `POST` | `/system/config/export` | 导出参数列表接口 |
| `GET` | `/system/config/list` | 获取参数分页列表接口 |
| `DELETE` | `/system/config/refreshCache` | 刷新参数缓存接口 |

### 系统管理-合同管理

源码：`module_admin/controller/contract_controller.py`

| 方法 | 路径 | 摘要 |
| --- | --- | --- |
| `POST` | `/system/contract` | 新增合同接口 |
| `PUT` | `/system/contract` | 修改合同接口 |
| `DELETE` | `/system/contract/{contract_id}` | 删除合同接口 |
| `GET` | `/system/contract/{contract_id}` | 获取合同详情接口 |
| `GET` | `/system/contract/attachment/preview` | 预览合同附件接口 |
| `POST` | `/system/contract/change` | 新增合同变更接口 |
| `PUT` | `/system/contract/change` | 修改合同变更接口 |
| `DELETE` | `/system/contract/change/{change_id}` | 删除合同变更接口 |
| `GET` | `/system/contract/change/{change_id}` | 获取合同变更详情接口 |
| `GET` | `/system/contract/change/list/{contract_id}` | 获取合同变更列表接口 |
| `GET` | `/system/contract/detail/no/{contract_no}` | 根据合同编号获取合同详情接口 |
| `POST` | `/system/contract/export` | 导出合同列表接口 |
| `GET` | `/system/contract/list` | 获取合同分页列表接口 |
| `POST` | `/system/contract/paymentPlan` | 新增合同付款计划接口 |
| `PUT` | `/system/contract/paymentPlan` | 修改合同付款计划接口 |
| `DELETE` | `/system/contract/paymentPlan/{plan_id}` | 删除合同付款计划接口 |
| `GET` | `/system/contract/paymentPlan/list/{contract_id}` | 获取合同付款计划列表接口 |
| `POST` | `/system/contract/paymentRecord` | 新增付款记录接口 |
| `PUT` | `/system/contract/paymentRecord` | 修改付款记录接口 |
| `DELETE` | `/system/contract/paymentRecord/{record_id}` | 删除付款记录接口 |
| `GET` | `/system/contract/paymentRecord/list/{contract_id}` | 获取付款记录列表接口 |

### 业务管理-变更管理

源码：`module_admin/controller/delivery_change_controller.py`

| 方法 | 路径 | 摘要 |
| --- | --- | --- |
| `POST` | `/system/deliveryChange` | 新增变更 |
| `PUT` | `/system/deliveryChange` | 修改变更 |
| `GET` | `/system/deliveryChange/{id}` | 获取变更详情 |
| `DELETE` | `/system/deliveryChange/{ids}` | 删除变更 |
| `PUT` | `/system/deliveryChange/approve` | 审批变更 |
| `GET` | `/system/deliveryChange/list` | 获取变更管理列表 |

### 系统管理-部门管理

源码：`module_admin/controller/dept_controller.py`

| 方法 | 路径 | 摘要 |
| --- | --- | --- |
| `POST` | `/system/dept` | 新增部门接口 |
| `PUT` | `/system/dept` | 编辑部门接口 |
| `GET` | `/system/dept/{dept_id}` | 获取部门详情接口 |
| `DELETE` | `/system/dept/{dept_ids}` | 删除部门接口 |
| `GET` | `/system/dept/list` | 获取部门列表接口 |
| `GET` | `/system/dept/list/exclude/{dept_id}` | 获取编辑部门的下拉树接口 |

### 设变管理-设变申请

源码：`module_admin/controller/design_change_controller.py`

| 方法 | 路径 | 摘要 |
| --- | --- | --- |
| `POST` | `/designChange/apply` | 新增设变申请接口 |
| `PUT` | `/designChange/apply` | 编辑设变申请接口 |
| `GET` | `/designChange/apply/{design_change_id}` | 获取设变申请详情接口 |
| `DELETE` | `/designChange/apply/{design_change_ids}` | 删除设变申请接口 |
| `GET` | `/designChange/apply/analyze` | 设变影响分析接口 |
| `POST` | `/designChange/apply/confirm` | 确认设变申请接口 |
| `POST` | `/designChange/apply/item` | 新增设变明细接口 |
| `PUT` | `/designChange/apply/item` | 编辑设变明细接口 |
| `DELETE` | `/designChange/apply/item/{item_ids}` | 删除设变明细接口 |
| `POST` | `/designChange/apply/item/batch` | 批量新增设变明细接口 |
| `POST` | `/designChange/apply/item/execute` | 执行设变明细接口 |
| `GET` | `/designChange/apply/item/list/{change_id}` | 获取设变明细列表接口 |
| `GET` | `/designChange/apply/list` | 获取设变申请分页列表接口 |
| `POST` | `/designChange/apply/review` | 评审设变申请接口 |
| `POST` | `/designChange/apply/submit/{design_change_id}` | 提交设变申请接口 |

### 系统管理-字典管理

源码：`module_admin/controller/dict_controller.py`

| 方法 | 路径 | 摘要 |
| --- | --- | --- |
| `POST` | `/system/dict/data` | 新增字典数据接口 |
| `PUT` | `/system/dict/data` | 编辑字典数据接口 |
| `GET` | `/system/dict/data/{dict_code}` | 获取字典数据详情接口 |
| `DELETE` | `/system/dict/data/{dict_codes}` | 删除字典数据接口 |
| `POST` | `/system/dict/data/export` | 导出字典数据列表接口 |
| `GET` | `/system/dict/data/list` | 获取字典数据分页列表接口 |
| `GET` | `/system/dict/data/type/{dict_type}` | 获取指定字典类型的数据列表接口 |
| `POST` | `/system/dict/type` | 新增字典类型接口 |
| `PUT` | `/system/dict/type` | 编辑字典类型接口 |
| `GET` | `/system/dict/type/{dict_id}` | 获取字典类型详情接口 |
| `DELETE` | `/system/dict/type/{dict_ids}` | 删除字典类型接口 |
| `POST` | `/system/dict/type/export` | 导出字典类型列表接口 |
| `GET` | `/system/dict/type/list` | 获取字典类型分页列表接口 |
| `GET` | `/system/dict/type/optionselect` | 获取字典类型下拉列表接口 |
| `DELETE` | `/system/dict/type/refreshCache` | 刷新字典缓存接口 |

### 设备管理-主资源管理

源码：`module_admin/controller/equipment_controller.py`

| 方法 | 路径 | 摘要 |
| --- | --- | --- |
| `POST` | `/system/equipment` | 新增主资源接口 |
| `PUT` | `/system/equipment` | 编辑主资源接口 |
| `GET` | `/system/equipment/{equipment_id}` | 获取主资源详情接口 |
| `DELETE` | `/system/equipment/{equipment_ids}` | 删除主资源接口 |
| `POST` | `/system/equipment/export` | 导出主资源列表接口 |
| `GET` | `/system/equipment/list` | 获取主资源分页列表接口 |

### 系统管理-设备工序关联

源码：`module_admin/controller/equipment_operation_controller.py`

| 方法 | 路径 | 摘要 |
| --- | --- | --- |
| `POST` | `/system/equipmentOperation` | 新增设备-工序关联接口 |
| `PUT` | `/system/equipmentOperation` | 编辑设备-工序关联接口 |
| `GET` | `/system/equipmentOperation/{equipment_operation_id}` | 获取设备-工序关联详情接口 |
| `DELETE` | `/system/equipmentOperation/{equipment_operation_ids}` | 删除设备-工序关联接口 |
| `POST` | `/system/equipmentOperation/batch` | 批量新增设备-工序关联接口 |
| `GET` | `/system/equipmentOperation/byEquipment/{equipment_id}` | 根据设备ID获取支持的工序列表 |
| `GET` | `/system/equipmentOperation/byOperation/{operation_id}` | 根据工序ID获取支持的设备列表 |
| `GET` | `/system/equipmentOperation/list` | 获取设备-工序关联列表接口 |

### 系统管理-设备可用时间窗

源码：`module_admin/controller/equipment_time_window_controller.py`

| 方法 | 路径 | 摘要 |
| --- | --- | --- |
| `POST` | `/system/equipmentTimeWindow` | 新增设备可用时间窗接口 |
| `PUT` | `/system/equipmentTimeWindow` | 编辑设备可用时间窗接口 |
| `GET` | `/system/equipmentTimeWindow/{equipment_time_window_id}` | 获取设备可用时间窗详情接口 |
| `DELETE` | `/system/equipmentTimeWindow/{equipment_time_window_ids}` | 删除设备可用时间窗接口 |
| `POST` | `/system/equipmentTimeWindow/batch` | 批量新增设备可用时间窗接口 |
| `GET` | `/system/equipmentTimeWindow/byEquipment/{equipment_id}` | 根据设备ID获取可用时间窗列表 |
| `GET` | `/system/equipmentTimeWindow/list` | 获取设备可用时间窗列表接口 |

### 设备类型管理

源码：`module_admin/controller/equipment_type_controller.py`

| 方法 | 路径 | 摘要 |
| --- | --- | --- |
| `POST` | `/system/equipment_type` |  |
| `PUT` | `/system/equipment_type` |  |
| `GET` | `/system/equipment_type/{id}` |  |
| `DELETE` | `/system/equipment_type/{ids}` |  |
| `GET` | `/system/equipment_type/list` |  |

### 系统管理-设备不可用区间

源码：`module_admin/controller/equipment_unavailable_controller.py`

| 方法 | 路径 | 摘要 |
| --- | --- | --- |
| `POST` | `/system/equipmentUnavailable` | 新增设备不可用区间接口 |
| `PUT` | `/system/equipmentUnavailable` | 编辑设备不可用区间接口 |
| `GET` | `/system/equipmentUnavailable/{equipment_unavailable_id}` | 获取设备不可用区间详情接口 |
| `DELETE` | `/system/equipmentUnavailable/{equipment_unavailable_ids}` | 删除设备不可用区间接口 |
| `GET` | `/system/equipmentUnavailable/byEquipment/{equipment_id}` | 根据设备ID获取不可用区间列表 |
| `GET` | `/system/equipmentUnavailable/list` | 获取设备不可用区间列表接口 |

### 仓库管理-入库分配

源码：`module_admin/controller/inbound_allocation_controller.py`

| 方法 | 路径 | 摘要 |
| --- | --- | --- |
| `GET` | `/inbound/allocation/{allocation_id}` | 获取入库分配详情接口 |
| `DELETE` | `/inbound/allocation/{allocation_ids}` | 删除入库分配接口 |
| `POST` | `/inbound/allocation/allocate` | 分配入库物料到模具接口 |
| `GET` | `/inbound/allocation/list` | 获取入库分配列表接口 |
| `GET` | `/inbound/allocation/requirements/{material_id}` | 获取物料需求模具列表接口 |

### 系统监控-定时任务

源码：`module_admin/controller/job_controller.py`

| 方法 | 路径 | 摘要 |
| --- | --- | --- |
| `POST` | `/monitor/job` | 新增定时任务接口 |
| `PUT` | `/monitor/job` | 编辑定时任务接口 |
| `GET` | `/monitor/job/{job_id}` | 获取定时任务详情接口 |
| `DELETE` | `/monitor/job/{job_ids}` | 删除定时任务接口 |
| `PUT` | `/monitor/job/changeStatus` | 修改定时任务状态接口 |
| `POST` | `/monitor/job/export` | 导出定时任务列表接口 |
| `GET` | `/monitor/job/list` | 获取定时任务分页列表接口 |
| `PUT` | `/monitor/job/run` | 执行定时任务接口 |
| `DELETE` | `/monitor/jobLog/{job_log_ids}` | 删除定时任务调度日志接口 |
| `DELETE` | `/monitor/jobLog/clean` | 清空定时任务调度日志接口 |
| `POST` | `/monitor/jobLog/export` | 导出定时任务调度日志列表接口 |
| `GET` | `/monitor/jobLog/list` | 获取定时任务调度日志分页列表接口 |

### 系统管理-日志管理

源码：`module_admin/controller/log_controller.py`

| 方法 | 路径 | 摘要 |
| --- | --- | --- |
| `DELETE` | `/monitor/logininfor/{info_ids}` | 删除登录日志接口 |
| `DELETE` | `/monitor/logininfor/clean` | 清空登录日志接口 |
| `POST` | `/monitor/logininfor/export` | 导出登录日志接口 |
| `GET` | `/monitor/logininfor/list` | 获取登录日志分页列表接口 |
| `GET` | `/monitor/logininfor/unlock/{user_name}` | 解锁账户接口 |
| `DELETE` | `/monitor/operlog/{oper_ids}` | 删除操作日志接口 |
| `DELETE` | `/monitor/operlog/clean` | 清空操作日志接口 |
| `POST` | `/monitor/operlog/export` | 导出操作日志接口 |
| `GET` | `/monitor/operlog/list` | 获取操作日志分页列表接口 |

### 登录模块

源码：`module_admin/controller/login_controller.py`

| 方法 | 路径 | 摘要 |
| --- | --- | --- |
| `GET` | `/getInfo` | 获取用户信息接口 |
| `GET` | `/getRouters` | 获取用户路由接口 |
| `POST` | `/login` | 登录接口 |
| `POST` | `/logout` | 退出登录接口 |
| `POST` | `/register` | 注册接口 |

### Warehouse Management - Material Batch

源码：`module_admin/controller/material_batch_controller.py`

| 方法 | 路径 | 摘要 |
| --- | --- | --- |
| `GET` | `/material/batch/{material_batch_id}` | Get material batch detail |
| `DELETE` | `/material/batch/{material_batch_ids}` | Delete material batch |
| `GET` | `/material/batch/list` | Get material batch list |

### 仓储管理-物料齐套检查

源码：`module_admin/controller/material_check_controller.py`

| 方法 | 路径 | 摘要 |
| --- | --- | --- |
| `DELETE` | `/material/check/{record_ids}` | 删除齐套检查记录接口 |
| `GET` | `/material/check/detail/list` | 获取齐套检查明细列表接口 |
| `POST` | `/material/check/execute/{mold_id}` | 执行物料齐套检查接口 |
| `GET` | `/material/check/record/{record_id}` | 获取齐套检查记录详情接口 |
| `GET` | `/material/check/record/list` | 获取齐套检查记录分页列表接口 |

### 主数据-物料管理

源码：`module_admin/controller/material_controller.py`

| 方法 | 路径 | 摘要 |
| --- | --- | --- |
| `POST` | `/system/material` | 新增物料 |
| `PUT` | `/system/material` | 修改物料 |
| `GET` | `/system/material/{id}` | 获取物料详情 |
| `DELETE` | `/system/material/{ids}` | 删除物料 |
| `GET` | `/system/material/list` | 获取物料列表 |

### Warehouse Management - Material Inbound

源码：`module_admin/controller/material_inbound_controller.py`

| 方法 | 路径 | 摘要 |
| --- | --- | --- |
| `POST` | `/material/inbound` | Create material inbound |
| `PUT` | `/material/inbound` | Update material inbound |
| `GET` | `/material/inbound/{material_inbound_id}` | Get material inbound detail |
| `PUT` | `/material/inbound/{material_inbound_id}/confirm` | Confirm material inbound |
| `DELETE` | `/material/inbound/{material_inbound_ids}` | Delete material inbound |
| `GET` | `/material/inbound/list` | Get material inbound list |

### 仓储管理-物料入库明细

源码：`module_admin/controller/material_inbound_detail_controller.py`

| 方法 | 路径 | 摘要 |
| --- | --- | --- |
| `POST` | `/material/inbound/detail` | 新增物料入库明细接口 |
| `PUT` | `/material/inbound/detail` | 编辑物料入库明细接口 |
| `GET` | `/material/inbound/detail/{material_inbound_detail_id}` | 获取物料入库明细详情接口 |
| `DELETE` | `/material/inbound/detail/{material_inbound_detail_ids}` | 删除物料入库明细接口 |
| `GET` | `/material/inbound/detail/byInboundId/{inbound_id}` | 根据入库单ID获取物料入库明细列表接口 |
| `GET` | `/material/inbound/detail/list` | 获取物料入库明细分页列表接口 |

### warehouse-mobile-material-io

源码：`module_admin/controller/material_mobile_controller.py`

| 方法 | 路径 | 摘要 |
| --- | --- | --- |
| `GET` | `/material/mobile/batches` | 移动端出库批次选项列表接口 |
| `GET` | `/material/mobile/inbound/list` | 移动端最近入库单列表接口 |
| `POST` | `/material/mobile/inbound/save` | 移动端提交入库单接口 |
| `GET` | `/material/mobile/materials` | 移动端物料选项列表接口 |
| `GET` | `/material/mobile/outbound/list` | 移动端最近出库单列表接口 |
| `POST` | `/material/mobile/outbound/save` | 移动端提交出库单接口 |
| `GET` | `/material/mobile/partners` | 移动端供应商选项列表接口 |
| `GET` | `/material/mobile/purchase-inbound-details` | 移动端采购入库可选明细接口 |
| `GET` | `/material/mobile/warehouses` | 移动端仓库选项列表接口 |

### Admin - Material Requirement

源码：`module_admin/controller/material_requirement_controller.py`

| 方法 | 路径 | 摘要 |
| --- | --- | --- |
| `POST` | `/system/materialRequirement` | Create material requirement |
| `PUT` | `/system/materialRequirement` | Update material requirement |
| `DELETE` | `/system/materialRequirement/{ids}` | Delete material requirements |
| `GET` | `/system/materialRequirement/{requirement_id}` | Get material requirement detail |
| `GET` | `/system/materialRequirement/list` | List material requirements |
| `GET` | `/system/materialRequirement/mold/{mold_id}` | List material requirements by mold |
| `GET` | `/system/materialRequirement/part/{part_id}` | List material requirements by part |
| `POST` | `/system/materialRequirement/sync/mold/{mold_id}` | Sync shared material requirements by mold |

### material-supplier

源码：`module_admin/controller/material_supplier_controller.py`

| 方法 | 路径 | 摘要 |
| --- | --- | --- |
| `POST` | `/system/material/supplier` | Add material supplier |
| `PUT` | `/system/material/supplier` | Edit material supplier |
| `GET` | `/system/material/supplier/{id}` | Get material supplier detail |
| `DELETE` | `/system/material/supplier/{ids}` | Delete material supplier |
| `GET` | `/system/material/supplier/list` | Get material supplier list |
| `GET` | `/system/material/supplier/options/{material_id}` | Get active suppliers for material |
| `GET` | `/system/material/supplier/partner-options` | Get supplier partner options |
| `GET` | `/system/material/supplier/requirement-options/{requirement_id}` | Get active suppliers for material requirement |

### 系统管理-菜单管理

源码：`module_admin/controller/menu_controller.py`

| 方法 | 路径 | 摘要 |
| --- | --- | --- |
| `POST` | `/system/menu` | 新增菜单接口 |
| `PUT` | `/system/menu` | 编辑菜单接口 |
| `GET` | `/system/menu/{menu_id}` | 获取菜单详情接口 |
| `DELETE` | `/system/menu/{menu_ids}` | 删除菜单接口 |
| `GET` | `/system/menu/list` | 获取菜单列表接口 |
| `GET` | `/system/menu/roleMenuTreeselect/{role_id}` | 获取角色菜单树接口 |
| `GET` | `/system/menu/treeselect` | 获取菜单树接口 |

### 工作台-消息中心

源码：`module_admin/controller/message_center_controller.py`

| 方法 | 路径 | 摘要 |
| --- | --- | --- |
| `GET` | `/system/message/detail` | 获取统一消息详情接口 |
| `GET` | `/system/message/list` | 获取统一消息分页列表接口 |
| `PUT` | `/system/message/read` | 标记消息已读接口 |
| `PUT` | `/system/message/readAll` | 全部标记已读接口 |

### 系统管理-模具管理

源码：`module_admin/controller/mold_controller.py`

| 方法 | 路径 | 摘要 |
| --- | --- | --- |
| `POST` | `/system/mold` | 新增模具接口 |
| `PUT` | `/system/mold` | 修改模具接口 |
| `GET` | `/system/mold/{mold_id}` | 获取模具详情接口 |
| `DELETE` | `/system/mold/{mold_ids}` | 删除模具接口 |
| `POST` | `/system/mold/amount` | 新增模具金额接口 |
| `PUT` | `/system/mold/amount` | 修改模具金额接口 |
| `DELETE` | `/system/mold/amount/{amount_id}` | 删除模具金额接口 |
| `GET` | `/system/mold/amount/{mold_id}` | 获取模具金额信息接口 |
| `GET` | `/system/mold/amount/list/{project_id}` | 获取项目下模具金额列表接口 |
| `GET` | `/system/mold/amount/list/mold/{mold_id}` | 获取单个模具金额列表接口 |
| `POST` | `/system/mold/import-zip` | 模具ZIP批次导入接口 |
| `GET` | `/system/mold/list` | 获取模具分页列表接口 |

### 系统管理-通知公告管理

源码：`module_admin/controller/notice_controller.py`

| 方法 | 路径 | 摘要 |
| --- | --- | --- |
| `POST` | `/system/notice` | 新增通知公告接口 |
| `PUT` | `/system/notice` | 编辑通知公告接口 |
| `GET` | `/system/notice/{notice_id}` | 获取通知公告详情接口 |
| `DELETE` | `/system/notice/{notice_ids}` | 删除通知公告接口 |
| `GET` | `/system/notice/list` | 获取通知公告分页列表接口 |

### 系统监控-在线用户

源码：`module_admin/controller/online_controller.py`

| 方法 | 路径 | 摘要 |
| --- | --- | --- |
| `DELETE` | `/monitor/online/{token_ids}` | 强退在线用户接口 |
| `GET` | `/monitor/online/list` | 获取在线用户分页列表接口 |

### 工序管理

源码：`module_admin/controller/operation_controller.py`

| 方法 | 路径 | 摘要 |
| --- | --- | --- |
| `POST` | `/system/operation` |  |
| `PUT` | `/system/operation` |  |
| `GET` | `/system/operation/{operation_id}` |  |
| `DELETE` | `/system/operation/{operation_ids}` |  |
| `GET` | `/system/operation/list` |  |

### 系统管理-委外管理

源码：`module_admin/controller/outsource_order_controller.py`

| 方法 | 路径 | 摘要 |
| --- | --- | --- |
| `POST` | `/system/outsourceOrder` | 新增委外工单接口 |
| `PUT` | `/system/outsourceOrder` | 编辑委外工单接口 |
| `GET` | `/system/outsourceOrder/{outsource_order_id}` | 获取委外工单详情接口 |
| `DELETE` | `/system/outsourceOrder/{outsource_order_ids}` | 删除委外工单接口 |
| `POST` | `/system/outsourceOrder/cancel/{outsource_order_id}` | 取消委外工单接口 |
| `POST` | `/system/outsourceOrder/complete/{outsource_order_id}` | 完成委外工单接口 |
| `GET` | `/system/outsourceOrder/list` | 获取委外工单分页列表接口 |
| `POST` | `/system/outsourceOrder/send/{outsource_order_id}` | 发单接口 |
| `POST` | `/system/outsourceOrder/tracking` | 新增委外跟踪记录接口 |
| `GET` | `/system/outsourceOrder/tracking/{outsource_order_id}` | 获取委外跟踪记录接口 |

### 生产管理-零件齐套检查

源码：`module_admin/controller/part_check_controller.py`

| 方法 | 路径 | 摘要 |
| --- | --- | --- |
| `DELETE` | `/part/check/{record_ids}` | 删除零件齐套检查记录接口 |
| `GET` | `/part/check/detail/list` | 获取零件齐套检查明细列表接口 |
| `POST` | `/part/check/execute/{mold_id}` | 执行零件齐套检查接口 |
| `GET` | `/part/check/record/{record_id}` | 获取零件齐套检查记录详情接口 |
| `GET` | `/part/check/record/list` | 获取零件齐套检查记录分页列表接口 |

### 系统管理-零件管理

源码：`module_admin/controller/part_controller.py`

| 方法 | 路径 | 摘要 |
| --- | --- | --- |
| `POST` | `/system/part` | 新增零件 |
| `PUT` | `/system/part` | 修改零件 |
| `GET` | `/system/part/{part_id}` | 查询零件详情 |
| `GET` | `/system/part/{part_id}/operations` | 查询零件工艺工序 |
| `DELETE` | `/system/part/{part_ids}` | 删除零件 |
| `POST` | `/system/part/import` | 导入零件 Excel 接口 |
| `POST` | `/system/part/import-json` | 导入零件 JSON 接口 |
| `GET` | `/system/part/list` | 分页查询零件列表 |

### system-partner

源码：`module_admin/controller/partner_controller.py`

| 方法 | 路径 | 摘要 |
| --- | --- | --- |
| `POST` | `/system/partner` | Add partner |
| `PUT` | `/system/partner` | Edit partner |
| `GET` | `/system/partner/{partner_id}` | Get partner detail |
| `DELETE` | `/system/partner/{partner_ids}` | Delete partner |
| `GET` | `/system/partner/list` | Get partner list |

### 系统管理-PDF导入

源码：`module_admin/controller/pdf_import_controller.py`

| 方法 | 路径 | 摘要 |
| --- | --- | --- |
| `POST` | `/system/contract/pdf/analyze` | LLM分析PDF内容 |
| `GET` | `/system/contract/pdf/excel/{filename}` | 下载Excel文件 |
| `POST` | `/system/contract/pdf/excel/import` | 导入解析后的Excel数据 |
| `GET` | `/system/contract/pdf/excel/list` | 获取Excel文件列表 |
| `POST` | `/system/contract/pdf/excel/prepare-chat-attachment` | 准备聊天附件中的Excel文件 |
| `GET` | `/system/contract/pdf/excel/preview/{filename}` | 预览Excel文件内容 |
| `POST` | `/system/contract/pdf/excel/upload` | 上传Excel文件 |
| `POST` | `/system/contract/pdf/extract` | OCR提取PDF内容 |
| `GET` | `/system/contract/pdf/files` | 获取已上传的PDF文件列表 |
| `POST` | `/system/contract/pdf/process` | 完整处理PDF（OCR+LLM+Excel） |
| `GET` | `/system/contract/pdf/source/{filename}` | 下载PDF源文件 |
| `POST` | `/system/contract/pdf/upload` | 上传PDF文件 |

### 系统管理-岗位管理

源码：`module_admin/controller/post_controller.py`

| 方法 | 路径 | 摘要 |
| --- | --- | --- |
| `POST` | `/system/post` | 新增岗位接口 |
| `PUT` | `/system/post` | 编辑岗位接口 |
| `GET` | `/system/post/{post_id}` | 获取岗位详情接口 |
| `DELETE` | `/system/post/{post_ids}` | 删除岗位接口 |
| `POST` | `/system/post/export` | 导出岗位列表接口 |
| `GET` | `/system/post/list` | 获取岗位分页列表接口 |

### 生产管理-工序报工

源码：`module_admin/controller/procedure_work_report_controller.py`

| 方法 | 路径 | 摘要 |
| --- | --- | --- |
| `POST` | `/production/procedureWorkReport` | 新增工序报工接口 |
| `GET` | `/production/procedureWorkReport/{report_id}` | 获取工序报工详情接口 |
| `DELETE` | `/production/procedureWorkReport/{report_ids}` | 删除工序报工接口 |
| `GET` | `/production/procedureWorkReport/list` | 获取工序报工列表接口 |
| `GET` | `/production/procedureWorkReport/orders` | 获取工序报工订单候选列表接口 |

### production-procedure-work-report-mobile

源码：`module_admin/controller/procedure_work_report_mobile_controller.py`

| 方法 | 路径 | 摘要 |
| --- | --- | --- |
| `GET` | `/production/workReport/mobile/list` | 兼容旧移动端工序报工列表接口 |
| `GET` | `/production/workReport/mobile/orders` | 兼容旧移动端工序报工订单候选接口 |
| `POST` | `/production/workReport/mobile/save` | 兼容旧移动端工序报工保存接口 |

### 工艺管理

源码：`module_admin/controller/process_controller.py`

| 方法 | 路径 | 摘要 |
| --- | --- | --- |
| `POST` | `/system/process` |  |
| `PUT` | `/system/process` |  |
| `GET` | `/system/process/{process_id}` |  |
| `GET` | `/system/process/{process_id}/operations` |  |
| `PUT` | `/system/process/{process_id}/operations` |  |
| `DELETE` | `/system/process/{process_ids}` |  |
| `GET` | `/system/process/list` |  |
| `GET` | `/system/process/numbers/all` |  |

### 生产管理-异常管理

源码：`module_admin/controller/production_exception_controller.py`

| 方法 | 路径 | 摘要 |
| --- | --- | --- |
| `POST` | `/production/exception` | 新增生产异常接口 |
| `GET` | `/production/exception/{exception_id}` | 获取生产异常详情接口 |
| `GET` | `/production/exception/list` | 获取生产异常列表接口 |
| `POST` | `/production/exception/update` | 处理生产异常接口 |

### 排产管理

源码：`module_admin/controller/production_schedule_controller.py`

| 方法 | 路径 | 摘要 |
| --- | --- | --- |
| `POST` | `/system/productionSchedule` |  |
| `PUT` | `/system/productionSchedule` |  |
| `GET` | `/system/productionSchedule/{id}` |  |
| `PUT` | `/system/productionSchedule/{id}/cancel` |  |
| `PUT` | `/system/productionSchedule/{id}/confirm` |  |
| `DELETE` | `/system/productionSchedule/{ids}` |  |
| `GET` | `/system/productionSchedule/{schedule_id}/details` |  |
| `POST` | `/system/productionSchedule/algorithm/auto` |  |
| `POST` | `/system/productionSchedule/algorithm/backward` |  |
| `POST` | `/system/productionSchedule/algorithm/gantt` |  |
| `POST` | `/system/productionSchedule/details` |  |
| `PUT` | `/system/productionSchedule/details` |  |
| `PUT` | `/system/productionSchedule/details/{detail_id}/complete` |  |
| `PUT` | `/system/productionSchedule/details/{detail_id}/start` |  |
| `DELETE` | `/system/productionSchedule/details/{ids}` |  |
| `POST` | `/system/productionSchedule/details/batch` |  |
| `GET` | `/system/productionSchedule/list` |  |
| `GET` | `/system/productionSchedule/molds/available` |  |

### 系统管理-项目管理

源码：`module_admin/controller/project_controller.py`

| 方法 | 路径 | 摘要 |
| --- | --- | --- |
| `POST` | `/system/project` | 新增项目接口 |
| `PUT` | `/system/project` | 编辑项目接口 |
| `GET` | `/system/project/{project_id}` | 获取项目详情接口 |
| `GET` | `/system/project/{project_id}/delayAgreements` | 获取项目延期协议 |
| `POST` | `/system/project/{project_id}/delayAgreements` | 新增项目延期协议 |
| `PUT` | `/system/project/{project_id}/delayAgreements` | 修改项目延期协议 |
| `GET` | `/system/project/{project_id}/designChanges` | 获取项目设变记录 |
| `POST` | `/system/project/{project_id}/designChanges` | 新增项目设变记录 |
| `GET` | `/system/project/{project_id}/outsourcePackage` | 获取项目外部整套承接记录 |
| `PUT` | `/system/project/{project_id}/outsourcePackage` | 保存项目外部整套承接记录 |
| `GET` | `/system/project/{project_id}/outsourcePackage/trace` | 获取项目外部整套承接节点跟踪 |
| `GET` | `/system/project/{project_id}/qualityAgreements` | 获取项目质量协议 |
| `POST` | `/system/project/{project_id}/qualityAgreements` | 新增项目质量协议 |
| `PUT` | `/system/project/{project_id}/qualityAgreements` | 修改项目质量协议 |
| `DELETE` | `/system/project/{project_ids}` | 删除项目接口 |
| `POST` | `/system/project/designChanges/{design_change_id}/submit` | 提交项目设变记录 |
| `POST` | `/system/project/designChanges/confirm` | 确认项目设变记录 |
| `POST` | `/system/project/designChanges/review` | 评审项目设变记录 |
| `POST` | `/system/project/export` | 导出项目列表接口 |
| `POST` | `/system/project/import` | 导入项目Excel接口 |
| `GET` | `/system/project/list` | 获取项目分页列表接口 |

### 系统管理-项目流程节点

源码：`module_admin/controller/project_node_controller.py`

| 方法 | 路径 | 摘要 |
| --- | --- | --- |
| `POST` | `/system/projectNode` | 新增项目流程节点接口 |
| `PUT` | `/system/projectNode` | 编辑项目流程节点接口 |
| `GET` | `/system/projectNode/{project_node_id}` | 获取项目流程节点详情接口 |
| `DELETE` | `/system/projectNode/{project_node_ids}` | 删除项目流程节点接口 |
| `POST` | `/system/projectNode/batch` | 批量新增项目流程节点接口 |
| `GET` | `/system/projectNode/list` | 获取项目流程节点分页列表接口 |
| `PUT` | `/system/projectNode/progress` | 更新节点进度接口 |
| `GET` | `/system/projectNode/progress/{project_id}` | 获取项目进度接口 |
| `GET` | `/system/projectNode/project/{project_id}` | 根据项目ID获取节点列表接口 |

### Purchase Management - Direct Delivery

源码：`module_admin/controller/purchase_direct_delivery_controller.py`

| 方法 | 路径 | 摘要 |
| --- | --- | --- |
| `POST` | `/purchase/direct-delivery` | Create purchase direct delivery |
| `PUT` | `/purchase/direct-delivery` | Update purchase direct delivery |
| `GET` | `/purchase/direct-delivery/{direct_delivery_id}` | Get purchase direct delivery detail |
| `PUT` | `/purchase/direct-delivery/{direct_delivery_id}/cancel` | Cancel purchase direct delivery |
| `PUT` | `/purchase/direct-delivery/{direct_delivery_id}/company-confirm` | Company confirms purchase direct delivery |
| `PUT` | `/purchase/direct-delivery/{direct_delivery_id}/processor-confirm` | Processor confirms purchase direct delivery |
| `PUT` | `/purchase/direct-delivery/{direct_delivery_id}/supplier-ship` | Supplier shipment for purchase direct delivery |
| `DELETE` | `/purchase/direct-delivery/{direct_delivery_ids}` | Delete purchase direct delivery |
| `GET` | `/purchase/direct-delivery/list` | Get purchase direct delivery list |

### Purchase Management - Purchase Order

源码：`module_admin/controller/purchase_order_controller.py`

| 方法 | 路径 | 摘要 |
| --- | --- | --- |
| `POST` | `/purchase/order` | Create purchase order |
| `PUT` | `/purchase/order` | Update purchase order |
| `GET` | `/purchase/order/{purchase_order_id}` | Get purchase order detail |
| `PUT` | `/purchase/order/{purchase_order_id}/confirm` | Confirm purchase order |
| `DELETE` | `/purchase/order/{purchase_order_ids}` | Delete purchase order |
| `GET` | `/purchase/order/detail/list/{order_id}` | Get purchase order detail list |
| `GET` | `/purchase/order/list` | Get purchase order list |
| `POST` | `/purchase/order/split/create` | Create grouped purchase orders from purchase requests |
| `POST` | `/purchase/order/split/preview` | Preview grouped purchase orders from purchase requests |

### Purchase Management - Purchase Request

源码：`module_admin/controller/purchase_request_controller.py`

| 方法 | 路径 | 摘要 |
| --- | --- | --- |
| `POST` | `/purchase/request` | Add purchase request |
| `PUT` | `/purchase/request` | Edit purchase request |
| `GET` | `/purchase/request/{purchase_request_id}` | Get purchase request detail |
| `POST` | `/purchase/request/{purchase_request_id}/supplier-match` | Match supplier candidates for purchase request |
| `DELETE` | `/purchase/request/{purchase_request_ids}` | Delete purchase request |
| `PUT` | `/purchase/request/approve/{purchase_request_id}` | Approve purchase request |
| `PUT` | `/purchase/request/cancel/{purchase_request_id}` | Cancel purchase request |
| `GET` | `/purchase/request/list` | Get purchase request list |

### Purchase Management - Purchase Request Detail

源码：`module_admin/controller/purchase_request_detail_controller.py`

| 方法 | 路径 | 摘要 |
| --- | --- | --- |
| `POST` | `/purchase/request/detail` | Add purchase request detail |
| `PUT` | `/purchase/request/detail` | Edit purchase request detail |
| `GET` | `/purchase/request/detail/{purchase_request_detail_id}` | Get purchase request detail |
| `GET` | `/purchase/request/detail/{purchase_request_detail_id}/supplier-candidate/list` | Get supplier candidate list for purchase request detail |
| `POST` | `/purchase/request/detail/{purchase_request_detail_id}/supplier-confirm` | Confirm final supplier for purchase request detail |
| `GET` | `/purchase/request/detail/{purchase_request_detail_id}/supplier-decision/list` | Get supplier decision history for purchase request detail |
| `POST` | `/purchase/request/detail/{purchase_request_detail_id}/supplier-match` | Match supplier candidates for purchase request detail |
| `DELETE` | `/purchase/request/detail/{purchase_request_detail_ids}` | Delete purchase request detail |
| `GET` | `/purchase/request/detail/list` | Get purchase request detail list |

### Purchase Management - Supplier Delivery

源码：`module_admin/controller/purchase_supplier_delivery_controller.py`

| 方法 | 路径 | 摘要 |
| --- | --- | --- |
| `GET` | `/purchase/supplier-delivery/{delivery_id}` | Get supplier delivery detail |
| `PUT` | `/purchase/supplier-delivery/{delivery_id}/cancel` | Cancel supplier delivery |
| `POST` | `/purchase/supplier-delivery/{delivery_id}/inbound` | Create inbound from supplier delivery |
| `POST` | `/purchase/supplier-delivery/{delivery_id}/process` | Process supplier delivery |
| `DELETE` | `/purchase/supplier-delivery/{delivery_ids}` | Delete supplier delivery |
| `PUT` | `/purchase/supplier-delivery/exception/{exception_id}/action` | Update supplier delivery exception status |
| `GET` | `/purchase/supplier-delivery/exception/list` | Get supplier delivery exception list |
| `GET` | `/purchase/supplier-delivery/list` | Get supplier delivery list |

### 异常管理-整修单管理

源码：`module_admin/controller/repair_order_controller.py`

| 方法 | 路径 | 摘要 |
| --- | --- | --- |
| `POST` | `/system/repair` | 新增整修单接口 |
| `PUT` | `/system/repair` | 编辑整修单接口 |
| `GET` | `/system/repair/{repair_order_id}` | 获取整修单详情接口 |
| `POST` | `/system/repair/{repair_order_id}/acceptance/review` | 执行验收 |
| `POST` | `/system/repair/{repair_order_id}/acceptance/submit` | 提交验收 |
| `POST` | `/system/repair/{repair_order_id}/approve` | 审批整修单 |
| `POST` | `/system/repair/{repair_order_id}/close` | 关闭整修单 |
| `POST` | `/system/repair/{repair_order_id}/complete` | 闭环完成 |
| `GET` | `/system/repair/{repair_order_id}/flow` | 获取整修单流程详情接口 |
| `POST` | `/system/repair/{repair_order_id}/plan` | 提交整改方案 |
| `POST` | `/system/repair/{repair_order_id}/plan/review` | 评审整改方案 |
| `POST` | `/system/repair/{repair_order_id}/progress` | 上报整改进度 |
| `POST` | `/system/repair/{repair_order_id}/submit` | 提交整修单审批 |
| `DELETE` | `/system/repair/{repair_order_ids}` | 删除整修单接口 |
| `GET` | `/system/repair/attachment/preview` | 预览整修单附件 |
| `GET` | `/system/repair/list` | 获取整修单分页列表接口 |

### 系统管理-角色管理

源码：`module_admin/controller/role_controller.py`

| 方法 | 路径 | 摘要 |
| --- | --- | --- |
| `POST` | `/system/role` | 新增角色接口 |
| `PUT` | `/system/role` | 编辑角色接口 |
| `GET` | `/system/role/{role_id}` | 获取角色详情接口 |
| `DELETE` | `/system/role/{role_ids}` | 删除角色接口 |
| `GET` | `/system/role/authUser/allocatedList` | 获取已分配用户分页列表接口 |
| `PUT` | `/system/role/authUser/cancel` | 取消分配用户给角色接口 |
| `PUT` | `/system/role/authUser/cancelAll` | 批量取消分配用户给角色接口 |
| `PUT` | `/system/role/authUser/selectAll` | 分配用户给角色接口 |
| `GET` | `/system/role/authUser/unallocatedList` | 获取未分配用户分页列表接口 |
| `PUT` | `/system/role/changeStatus` | 修改角色状态接口 |
| `PUT` | `/system/role/dataScope` | 编辑角色数据权限接口 |
| `GET` | `/system/role/deptTree/{role_id}` | 获取自定义数据权限时可见的部门树接口 |
| `POST` | `/system/role/export` | 导出角色列表接口 |
| `GET` | `/system/role/list` | 获取角色分页列表接口 |

### Production Management - Schedule Trigger Event

源码：`module_admin/controller/schedule_trigger_event_controller.py`

| 方法 | 路径 | 摘要 |
| --- | --- | --- |
| `GET` | `/schedule/triggerEvent/{event_id}` | Get schedule trigger event detail |
| `PUT` | `/schedule/triggerEvent/{event_id}/handle` | Handle schedule trigger event |
| `PUT` | `/schedule/triggerEvent/{event_id}/ignore` | Ignore schedule trigger event |
| `GET` | `/schedule/triggerEvent/list` | Get schedule trigger event list |

### scheduling-dashboard

源码：`module_admin/controller/scheduling_dashboard_controller.py`

| 方法 | 路径 | 摘要 |
| --- | --- | --- |
| `POST` | `/scheduling/api/dashboard/order-action/` |  |
| `GET` | `/scheduling/api/dashboard/orders/` |  |
| `POST` | `/scheduling/api/machine-schedule/outsource/` |  |

### 系统监控-服务监控

源码：`module_admin/controller/server_controller.py`

| 方法 | 路径 | 摘要 |
| --- | --- | --- |
| `GET` | `/monitor/server` | 获取服务器监控信息接口 |

### 主数据-技能管理

源码：`module_admin/controller/skill_controller.py`

| 方法 | 路径 | 摘要 |
| --- | --- | --- |
| `POST` | `/system/skill` | 新增技能 |
| `PUT` | `/system/skill` | 修改技能 |
| `DELETE` | `/system/skill/{ids}` | 删除技能 |
| `GET` | `/system/skill/{name}` | 获取技能详情 |
| `GET` | `/system/skill/list` | 获取技能列表 |

### Supplier Portal

源码：`module_admin/controller/supplier_portal_controller.py`

| 方法 | 路径 | 摘要 |
| --- | --- | --- |
| `POST` | `/supplier/delivery` | Supplier creates delivery |
| `DELETE` | `/supplier/delivery/{delivery_id}` | Supplier deletes delivery |
| `GET` | `/supplier/delivery/{delivery_id}` | Supplier delivery detail |
| `PUT` | `/supplier/delivery/{delivery_id}/cancel` | Supplier cancels delivery |
| `GET` | `/supplier/delivery/available-details` | Supplier available delivery details |
| `GET` | `/supplier/delivery/list` | Supplier delivery list |
| `GET` | `/supplier/delivery-exception/list` | Supplier delivery exception list |
| `GET` | `/supplier/inbound/list` | Supplier inbound result list |
| `GET` | `/supplier/purchase-order/{order_id}` | Supplier purchase order detail |
| `PUT` | `/supplier/purchase-order/{order_id}/accept` | Supplier accepts purchase order |
| `PUT` | `/supplier/purchase-order/{order_id}/reject` | Supplier rejects purchase order |
| `PUT` | `/supplier/purchase-order/detail/{detail_id}/progress` | Supplier updates purchase order detail progress |
| `GET` | `/supplier/purchase-order/list` | Supplier purchase order list |

### 交付管理-交付记录

源码：`module_admin/controller/trial_mold_controller.py`

| 方法 | 路径 | 摘要 |
| --- | --- | --- |
| `POST` | `/delivery` | 新增交付记录接口 |
| `PUT` | `/delivery` | 修改交付记录接口 |
| `GET` | `/delivery/{delivery_id}` | 获取交付记录详情接口 |
| `PUT` | `/delivery/{delivery_id}/deliver` | 发货接口 |
| `PUT` | `/delivery/{delivery_id}/receive` | 签收接口 |
| `DELETE` | `/delivery/{delivery_ids}` | 删除交付记录接口 |
| `GET` | `/delivery/list` | 获取交付记录分页列表接口 |
| `POST` | `/trialMold` | 新增试模记录接口 |
| `PUT` | `/trialMold` | 修改试模记录接口 |
| `GET` | `/trialMold/{trial_id}` | 获取试模记录详情接口 |
| `PUT` | `/trialMold/{trial_id}/complete` | 完成试模接口 |
| `PUT` | `/trialMold/{trial_id}/start` | 开始试模接口 |
| `DELETE` | `/trialMold/{trial_ids}` | 删除试模记录接口 |
| `GET` | `/trialMold/list` | 获取试模记录分页列表接口 |

### 往来单位管理

源码：`module_admin/controller/unit_controller.py`

| 方法 | 路径 | 摘要 |
| --- | --- | --- |
| `POST` | `/system/unit` | 新增往来单位 |
| `PUT` | `/system/unit` | 修改往来单位 |
| `GET` | `/system/unit/{unit_id}` | 获取往来单位详情 |
| `DELETE` | `/system/unit/{unit_ids}` | 删除往来单位 |
| `GET` | `/system/unit/list` | 获取往来单位列表 |

### 系统管理-用户管理

源码：`module_admin/controller/user_controller.py`

| 方法 | 路径 | 摘要 |
| --- | --- | --- |
| `POST` | `/system/user` | 新增用户接口 |
| `PUT` | `/system/user` | 编辑用户接口 |
| `GET` | `/system/user/` | 获取用户岗位和角色列表接口 |
| `GET` | `/system/user/{user_id}` | 获取用户详情接口 |
| `DELETE` | `/system/user/{user_ids}` | 删除用户接口 |
| `PUT` | `/system/user/authRole` | 给用户分配角色接口 |
| `GET` | `/system/user/authRole/{user_id}` | 获取用户已分配角色列表接口 |
| `PUT` | `/system/user/changeStatus` | 修改用户状态接口 |
| `GET` | `/system/user/deptTree` | 获取部门树接口 |
| `POST` | `/system/user/export` | 导出用户列表接口 |
| `POST` | `/system/user/importData` | 批量导入用户接口 |
| `POST` | `/system/user/importTemplate` | 获取用户导入模板接口 |
| `GET` | `/system/user/list` | 获取用户分页列表接口 |
| `GET` | `/system/user/profile` | 获取用户个人信息接口 |
| `PUT` | `/system/user/profile` | 修改用户个人信息接口 |
| `POST` | `/system/user/profile/avatar` | 修改用户头像接口 |
| `PUT` | `/system/user/profile/updatePwd` | 修改用户密码接口 |
| `PUT` | `/system/user/resetPwd` | 重置用户密码接口 |

### 系统管理-人员工作时间

源码：`module_admin/controller/user_work_time_controller.py`

| 方法 | 路径 | 摘要 |
| --- | --- | --- |
| `POST` | `/system/userWorkTime` | 新增人员工作时间接口 |
| `PUT` | `/system/userWorkTime` | 编辑人员工作时间接口 |
| `GET` | `/system/userWorkTime/{work_time_id}` | 获取人员工作时间详情接口 |
| `DELETE` | `/system/userWorkTime/{work_time_ids}` | 删除人员工作时间接口 |
| `GET` | `/system/userWorkTime/byUser/{user_id}` | 根据用户ID获取人员工作时间列表 |
| `GET` | `/system/userWorkTime/list` | 获取人员工作时间列表接口 |

### 主数据-仓库管理

源码：`module_admin/controller/warehouse_controller.py`

| 方法 | 路径 | 摘要 |
| --- | --- | --- |
| `POST` | `/system/warehouse` | 新增仓库接口 |
| `PUT` | `/system/warehouse` | 编辑仓库接口 |
| `GET` | `/system/warehouse/{warehouse_id}` | 获取仓库详情接口 |
| `DELETE` | `/system/warehouse/{warehouse_ids}` | 删除仓库接口 |
| `GET` | `/system/warehouse/list` | 获取仓库分页列表接口 |

### 生产管理-工单管理

源码：`module_admin/controller/work_order_controller.py`

| 方法 | 路径 | 摘要 |
| --- | --- | --- |
| `POST` | `/production/workOrder` | 新增工单接口 |
| `PUT` | `/production/workOrder` | 编辑工单接口 |
| `GET` | `/production/workOrder/{work_order_id}` | 获取工单详情接口 |
| `GET` | `/production/workOrder/{work_order_id}/design-impact` | 工单设变影响分析接口 |
| `GET` | `/production/workOrder/{work_order_id}/material-reservations` | 获取工单物料预占明细接口 |
| `DELETE` | `/production/workOrder/{work_order_ids}` | 删除工单接口 |
| `POST` | `/production/workOrder/abnormal/repair` | 工单发起整修单接口 |
| `GET` | `/production/workOrder/bom-overview` | 获取工单管理齐套概览接口 |
| `GET` | `/production/workOrder/candidates` | 获取可生成工单零件列表接口 |
| `POST` | `/production/workOrder/design-impact/mark` | 标记工单设变影响接口 |
| `POST` | `/production/workOrder/generate` | 批量生成工单接口 |
| `GET` | `/production/workOrder/list` | 获取工单分页列表接口 |
| `GET` | `/production/workOrder/overview` | 获取工单管理概览接口 |
| `GET` | `/production/workOrder/pending/list` | 获取待排产工单分页列表接口 |
| `POST` | `/production/workOrder/reschedule/handle` | 处理工单重排申请接口 |
| `POST` | `/production/workOrder/reschedule/request` | 提交工单重排申请接口 |
| `POST` | `/production/workOrder/rework/create` | 工单派生返工工单接口 |
| `POST` | `/production/workOrder/schedule/fail` | 排产失败回写接口 |
| `POST` | `/production/workOrder/schedule/writeback` | 排产结果回写接口 |
| `GET` | `/production/workOrder/workspace/focus-details` | 获取生成工单工作台焦点联动详情接口 |

### 生产管理-工单报工

源码：`module_admin/controller/work_report_controller.py`

| 方法 | 路径 | 摘要 |
| --- | --- | --- |
| `POST` | `/production/workReport` | 新增报工记录接口 |
| `GET` | `/production/workReport/{work_report_id}` | 获取报工记录详情接口 |
| `DELETE` | `/production/workReport/{work_report_ids}` | 删除报工记录接口 |
| `GET` | `/production/workReport/list` | 获取报工记录分页列表接口 |

### 审批管理

源码：`module_admin/controller/workflow_controller.py`

| 方法 | 路径 | 摘要 |
| --- | --- | --- |
| `POST` | `/workflow/approve` |  |
| `POST` | `/workflow/cancel/{instance_id}` |  |
| `GET` | `/workflow/instance/{instance_id}` |  |
| `GET` | `/workflow/myApplication` |  |
| `GET` | `/workflow/myTodo` |  |
| `DELETE` | `/workflow/process` |  |
| `POST` | `/workflow/process` |  |
| `PUT` | `/workflow/process` |  |
| `GET` | `/workflow/process/{process_id}` |  |
| `GET` | `/workflow/process/list` |  |
| `GET` | `/workflow/records/{instance_id}` |  |
| `POST` | `/workflow/start` |  |

### AI管理-AI对话

源码：`module_ai/controller/ai_chat_controller.py`

| 方法 | 路径 | 摘要 |
| --- | --- | --- |
| `POST` | `/ai/chat/attachment/upload` | AI 聊天附件上传 |
| `POST` | `/ai/chat/cancel` | 取消对话 |
| `GET` | `/ai/chat/config` | 获取用户对话配置 |
| `PUT` | `/ai/chat/config` | 保存用户对话配置 |
| `POST` | `/ai/chat/send` | 发送对话消息 |
| `DELETE` | `/ai/chat/session/{session_id}` | 删除会话 |
| `GET` | `/ai/chat/session/{session_id}` | 获取会话消息详情 |
| `POST` | `/ai/chat/session/{session_id}/interaction/complete` | 持久化交互完成状态 |
| `DELETE` | `/ai/chat/session/{session_id}/message/{message_id}` | é’çŠ»æ«Žå¨‘å Ÿä¼… |
| `GET` | `/ai/chat/session/list` | 获取会话列表 |

### AI管理-模型管理

源码：`module_ai/controller/ai_model_controller.py`

| 方法 | 路径 | 摘要 |
| --- | --- | --- |
| `POST` | `/ai/model` | 新增AI模型接口 |
| `PUT` | `/ai/model` | 编辑AI模型接口 |
| `GET` | `/ai/model/{model_id}` | 获取AI模型详情接口 |
| `DELETE` | `/ai/model/{model_ids}` | 删除AI模型接口 |
| `GET` | `/ai/model/all` | 获取AI模型不分页列表接口 |
| `GET` | `/ai/model/list` | 获取AI模型分页列表接口 |

### AI管理-技能管理

源码：`module_ai/controller/ai_skill_controller.py`

| 方法 | 路径 | 摘要 |
| --- | --- | --- |
| `POST` | `/ai/skill` | 新增AI技能 |
| `PUT` | `/ai/skill` | 修改AI技能 |
| `GET` | `/ai/skill/{skill_id}` | 获取AI技能详情 |
| `DELETE` | `/ai/skill/{skill_ids}` | 删除AI技能 |
| `GET` | `/ai/skill/all` | 获取AI技能全部启用数据 |
| `GET` | `/ai/skill/list` | 获取AI技能列表 |

### 代码生成

源码：`module_generator/controller/gen_controller.py`

| 方法 | 路径 | 摘要 |
| --- | --- | --- |
| `PUT` | `/tool/gen` | 编辑代码生成表接口 |
| `GET` | `/tool/gen/{table_id}` | 获取代码生成表详情接口 |
| `DELETE` | `/tool/gen/{table_ids}` | 删除代码生成表接口 |
| `GET` | `/tool/gen/batchGenCode` | 生成代码文件接口 |
| `POST` | `/tool/gen/createTable` | 创建数据库表接口 |
| `GET` | `/tool/gen/db/list` | 获取数据库表分页列表接口 |
| `GET` | `/tool/gen/genCode/{table_name}` | 生成代码文件到本地接口 |
| `POST` | `/tool/gen/importTable` | 导入数据库表接口 |
| `GET` | `/tool/gen/list` | 获取代码生成表分页列表接口 |
| `GET` | `/tool/gen/preview/{table_id}` | 预览生成的代码接口 |
| `GET` | `/tool/gen/synchDb/{table_name}` | 同步数据库接口 |
