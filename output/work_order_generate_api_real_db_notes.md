# 生成工单接口对接说明

更新时间：2026-04-22

说明：本文档内容基于项目代码与真实数据库配置 `ruoyi-fastapi-backend/.env.dev` 所连接的 PostgreSQL 实库核对得出，未参考 SQL 导出文件。

## 1. 数据库与核对范围

- 后端默认环境文件：`ruoyi-fastapi-backend/.env.dev`
- 当前默认数据库：
  - `DB_TYPE=postgresql`
  - `DB_HOST=192.168.3.178`
  - `DB_PORT=5432`
  - `DB_DATABASE=postgres`
  - `DB_USERNAME=postgres`

本次已核对：

- `/production/workOrder/generate` 真实请求日志
- `mold`、`part` 表中的 `M250238` 相关真实数据
- 前后端代码中的接口定义与入参模型

## 2. 生成工单接口

接口：

- `POST /production/workOrder/generate`

后端入参模型定义：

```json
{
  "partIds": [921105],
  "targets": [
    {
      "targetType": "part",
      "partId": 921105
    }
  ],
  "candidateQuery": {
    "moldNo": "M250238.P3",
    "partNo": "B2-02",
    "partName": "上模板"
  }
}
```

字段说明：

- `partIds`: 零件 ID 数组，最直接、最推荐
- `targets`: 可选，支持按项目、模具、零件描述生成范围
- `candidateQuery`: 可选，主要用于和候选列表上下文保持一致

`targets` 支持三种格式：

```json
{ "targetType": "project", "projectNo": "M250238" }
{ "targetType": "mold", "moldId": 921003 }
{ "targetType": "part", "partId": 921105 }
```

注意：

- 只要 `partIds` 非空，后端会优先使用 `partIds`
- `targets` 更像是补充上下文或按范围自动解析零件
- 你传空对象 `{}` 时，后端会报：`请选择需要生成工单的零件`

## 3. 真实数据库中的 generate 请求示例

### 3.1 空请求失败示例

真实日志时间：

- `2026-04-22 17:16:16`

返回：

```json
{
  "code": 500,
  "msg": "请选择需要生成工单的零件",
  "success": false
}
```

结论：

- 空对象不能用
- 至少要传 `partIds` 或可解析出零件的 `targets`

### 3.2 单零件成功示例

真实日志时间：

- `2026-04-22 16:04:58`

真实请求体：

```json
{
  "partIds": [921105],
  "targets": [
    {
      "targetType": "part",
      "partId": 921105
    }
  ],
  "candidateQuery": {}
}
```

真实返回核心数据：

```json
{
  "code": 200,
  "msg": "生成成功",
  "data": {
    "generatedPartCount": 1,
    "generatedWorkOrderCount": 1,
    "partialGeneratedPartCount": 1,
    "skippedPartCount": 0,
    "generatedDetails": [
      {
        "partId": 921105,
        "partNo": "B2-02",
        "partName": "上模板",
        "remainingQuantity": 5,
        "planQuantity": 4,
        "partial": true,
        "pendingQuantity": 1,
        "orderNo": "WO202604220001"
      }
    ],
    "skippedDetails": []
  },
  "success": true
}
```

说明：

- 该接口可能会部分生成
- 即使零件剩余数量是 5，也可能因为物料等条件只生成 4

### 3.3 带项目/模具/零件上下文的成功示例

真实日志时间：

- `2026-04-21 10:41:15`

真实请求体：

```json
{
  "partIds": [921105],
  "targets": [
    {
      "targetType": "project",
      "projectNo": "M250238"
    },
    {
      "targetType": "mold",
      "moldId": 921003
    },
    {
      "targetType": "part",
      "partId": 921105
    }
  ],
  "candidateQuery": {}
}
```

这说明：

- 项目、模具、零件三层目标都可以传
- 但如果 `partIds` 已传，真正起决定作用的仍然是 `partIds`

## 4. 生成前的候选零件列表接口

不是：

- `/system/part/list`

而是单独接口：

- `GET /production/workOrder/candidates`

支持查询参数：

- `moldNo`
- `partNo`
- `partName`

当前不支持：

- `projectNo`

因此如果你要展示 `M250238` 项目下可生成零件，实际可用方式是：

1. 按模具查：
   - `GET /production/workOrder/candidates?moldNo=M250238.P3`
   - `GET /production/workOrder/candidates?moldNo=M250238.P4`
2. 或先拉全量候选，再在前端按 `projectNo === 'M250238'` 过滤

## 5. 候选列表会返回哪些“可生成状态”字段

候选列表接口已经包含生成前校验结果，不需要再额外调 `/system/part/list` 补状态。

常用字段包括：

- `projectNo`
- `moldId`
- `moldNo`
- `partId`
- `partNo`
- `partName`
- `bomVersion`
- `bomCount`
- `shortageItemCount`
- `bomScope`
- `bomScopeLabel`
- `ncProgramStatus`
- `ncProgramStatusLabel`
- `selectable`
- `blockCode`
- `blockReason`
- `simulatedPlanQuantity`
- `simulatedBlockReason`

建议页面展示时至少使用：

- `selectable`
- `blockReason`
- `bomScopeLabel`
- `shortageItemCount`
- `ncProgramStatusLabel`
- `simulatedPlanQuantity`

## 6. M250238 在真实库中的实际数据

### 6.1 模具

当前查到两套模具：

- `moldId=921003`, `moldNo=M250238.P3`, `moldName=冰箱门后板`
- `moldId=921029`, `moldNo=M250238.P4`, `moldName=冰箱门夹板`

### 6.2 零件

当前查到以下零件：

- `partId=921105`, `moldId=921003`, `partNo=B2-02`, `partName=上模板`
- `partId=921139`, `moldId=921029`, `partNo=B2-02`, `partName=下垫脚`
- `partId=921163`, `moldId=921029`, `partNo=B2-03`, `partName=中夹板`

## 7. M250238 的完整调用示例

### 7.1 先查候选列表

查询 P3：

```http
GET /production/workOrder/candidates?moldNo=M250238.P3
```

查询 P4：

```http
GET /production/workOrder/candidates?moldNo=M250238.P4
```

返回结果里，前端拿：

- `partId`
- `partNo`
- `partName`
- `selectable`
- `blockReason`

供用户勾选。

### 7.2 生成单个零件工单

以 `M250238.P3` 下 `partId=921105` 为例：

```http
POST /production/workOrder/generate
Content-Type: application/json

{
  "partIds": [921105]
}
```

推荐最简写法就是上面这样。

如果你想把上下文也一并带上，可以传：

```http
POST /production/workOrder/generate
Content-Type: application/json

{
  "partIds": [921105],
  "targets": [
    { "targetType": "project", "projectNo": "M250238" },
    { "targetType": "mold", "moldId": 921003 },
    { "targetType": "part", "partId": 921105 }
  ],
  "candidateQuery": {}
}
```

### 7.3 按模具范围生成

如果前端想按模具整组勾选，可传：

```json
{
  "targets": [
    { "targetType": "mold", "moldId": 921029 }
  ],
  "candidateQuery": {}
}
```

但实践上更建议：

- 先调候选接口
- 让用户看到每个零件的 `selectable/blockReason`
- 再把用户最终勾选的 `partId` 组成 `partIds`

这样行为更可控，也更贴近现有前端实现。

## 8. 对接建议

- 候选列表统一使用 `/production/workOrder/candidates`
- 生成工单优先直接传 `partIds`
- 页面不要依赖 `/system/part/list` 来判断可生成状态
- 如果要按项目筛选，由于接口不支持 `projectNo` 参数，建议前端按返回结果中的 `projectNo` 再过滤
- 对返回中的 `partialGeneratedPartCount`、`skippedPartCount` 做提示，因为接口可能部分生成而不是全成功

## 9. 最小可用对接方案

### 候选列表

```http
GET /production/workOrder/candidates?moldNo=M250238.P3
```

### 生成

```http
POST /production/workOrder/generate
Content-Type: application/json

{
  "partIds": [921105]
}
```

以上是当前最稳、最贴近真实系统行为的接法。
