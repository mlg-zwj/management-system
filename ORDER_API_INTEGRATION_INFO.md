# 订单管理系统联调信息

联调信息已核对并实测通过（时间：**2026-04-16 19:08:26 +08:00**）。

## 1) 基础地址与鉴权

- 基础地址：是的，当前应使用 `http://192.168.3.52:80/dev-api`
- 鉴权：统一 `Authorization: Bearer <token>`
- 无 token 访问受保护接口会返回 `401`（已实测）

登录说明：

1. 标准方式（生产建议）：先 `GET /captchaImage` 拿 `uuid`，再 `POST /login` 带 `username/password/code/uuid`
2. 当前 dev 环境可用方式（已实测）：`POST /login` 时带 `Referer: http://192.168.3.52:80/dev-api/docs`，可跳过验证码校验

可联调账号（当前可用）：

- 用户名：`admin`
- 密码：`admin123`

可直接用的 token（我刚生成并验证过）：

- `eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJ1c2VyX2lkIjoiMSIsInVzZXJfbmFtZSI6ImFkbWluIiwiZGVwdF9uYW1lIjoiXHU5NzUyXHU1YzliXHU1MjA2XHU1MTZjXHU1M2Y4Iiwic2Vzc2lvbl9pZCI6IjhjZjNmYTYwLTgxNTQtNDdiOS1hZmYxLTc4YTI0ZjEyOTc2MCIsImxvZ2luX2luZm8iOnsiaXBhZGRyIjpudWxsLCJsb2dpbkxvY2F0aW9uIjoiXHU2NzJhXHU3N2U1IiwiYnJvd3NlciI6IldpbmRvd3NQb3dlclNoZWxsIDUiLCJvcyI6IldpbmRvd3MgMTAiLCJsb2dpblRpbWUiOiIyMDI2LTA0LTE2IDE5OjA4OjEzIn0sImV4cCI6MTc3NjQyNDA5M30.EwDtzOFFFA3vNoa88G5HIWHHXhpkVSQLIeKVudv2l00`

注意：

- JWT 过期 14400000 分钟（约 10000 天），Redis 会话也同步延长到 14400000 分钟

## 2) 工单接口清单（你要的3个）

- 工单列表：`GET /production/workOrder/list`
- 待排产工单列表：`GET /production/workOrder/pending/list`
- 工单详情：`GET /production/workOrder/{work_order_id}`

请求参数（核心）：

- 列表/待排产：`pageNum`、`pageSize`、`orderNo`、`moldId`、`moldNo`、`partId`、`partNo`、`partName`、`processId`、`operationId`、`equipmentId`、`workerId`、`status`、`scheduleStatus`
- 待排产接口会强制 `scheduleStatus=0`（即使你传别的值）
- 详情：路径参数 `work_order_id`（必填）

## 3) 关键字段映射（重点）

- 工单号：`orderNo`（列表） / `order_no`（详情）
- 项目号：这3个工单接口**不直接返回**；需用 `moldId` 调 `GET /system/mold/{mold_id}` 取 `projectNo` / `project_no`
- 模具号：`moldNo` / `mold_no`
- 零件号：`partNo` / `part_no`
- 工序/工艺：`operationName` / `operation_name`（工序），`processName` / `process_name`（工艺）
- 状态：`status`（执行状态）、`scheduleStatus`（排产状态）、`abnormalStatus`（异常状态）
- 数量：`planQuantity`、`completedQuantity`、`qualifiedQuantity`、`unqualifiedQuantity`（详情对应 snake_case）
- 资源：`equipmentId/equipmentNo/equipmentName`（设备资源），`workerId/workerName`（人员资源）

状态值（前端实际显示口径）：

- `status`: `0待开工 1进行中 2已关闭 3已完成 4已取消`
- `scheduleStatus`: `0待排产 1已排产 2排产失败`
- `abnormalStatus`: `0正常 1异常挂起 2返工中 3设变影响`

## 4) 真实返回样例（实测）

`GET /production/workOrder/list?pageNum=1&pageSize=1`

```json
{
  "code": 200,
  "msg": "操作成功",
  "rows": [
    {
      "id": 61,
      "orderNo": "WO202604160001",
      "moldId": 921003,
      "moldNo": "M260040.P3",
      "moldName": "M260040.P3 JSON导入测试模具",
      "partId": 921105,
      "partNo": "DIE2-10",
      "partName": "DIE2-10",
      "processId": 920617,
      "processName": "CNC开粗->CNC钻孔->热处理->小磨床->中丝->CNC精铣->质检",
      "status": 0,
      "scheduleStatus": 0,
      "planQuantity": 1.0,
      "completedQuantity": 0.0,
      "qualifiedQuantity": 0.0,
      "unqualifiedQuantity": 0.0,
      "equipmentId": null,
      "equipmentNo": null,
      "equipmentName": null,
      "workerId": null,
      "workerName": null,
      "partQuantity": 1
    }
  ],
  "pageNum": 1,
  "pageSize": 1,
  "total": 1,
  "hasNext": false,
  "success": true
}
```

`GET /production/workOrder/pending/list?pageNum=1&pageSize=1`

```json
{
  "code": 200,
  "msg": "操作成功",
  "rows": [
    {
      "id": 61,
      "orderNo": "WO202604160001",
      "scheduleStatus": 0,
      "status": 0,
      "moldNo": "M260040.P3",
      "partNo": "DIE2-10",
      "planQuantity": 1.0,
      "completedQuantity": 0.0
    }
  ],
  "pageNum": 1,
  "pageSize": 1,
  "total": 1,
  "hasNext": false,
  "success": true
}
```

`GET /production/workOrder/61`

```json
{
  "code": 200,
  "msg": "操作成功",
  "data": {
    "id": 61,
    "order_no": "WO202604160001",
    "mold_id": 921003,
    "mold_no": "M260040.P3",
    "part_id": 921105,
    "part_no": "DIE2-10",
    "process_id": 920617,
    "process_name": "CNC开粗->CNC钻孔->热处理->小磨床->中丝->CNC精铣->质检",
    "status": 0,
    "schedule_status": 0,
    "plan_quantity": 1.0,
    "completed_quantity": 0.0,
    "qualified_quantity": 0.0,
    "unqualified_quantity": 0.0,
    "equipment_id": null,
    "equipment_no": null,
    "equipment_name": null,
    "worker_id": null,
    "worker_name": null
  },
  "success": true
}
```
