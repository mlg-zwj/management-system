# management-system CRUD runtime 与 workflow skill 说明

## 1. 这份文档是干什么的

这份文档用于回答两个常见问题：

1. `CRUD runtime` 到底是什么意思
2. 当前项目里的功能，到底应该走通用增删改查，还是走模块业务 skill

它是《management-system AI技能总架构方案》和《management-system AI技能业务型方案》的补充说明，偏落地判断，不替代那两份主方案。

## 2. 一句话解释

先用最直白的话解释：

- `CRUD runtime` = AI 的通用增删改查引擎
- `workflow skill` = AI 的业务流程动作包

如果再展开一点：

- `CRUD runtime` 负责标准实体操作
- `workflow skill` 负责带业务语义、带流程步骤、带风险控制的动作

## 3. 什么是 CRUD runtime

`CRUD runtime` 可以理解成一层“通用实体操作执行器”。

它不关心某个模块里复杂的业务流程细节，而是专门处理这类标准动作：

- `Create` 新增
- `Read` 查询、列表、详情查看
- `Update` 修改
- `Delete` 删除

它的典型处理链路是：

```text
用户自然语言
  -> AI 判断用户要操作哪个实体
  -> CRUD runtime 读取该实体的元数据
  -> 生成标准动作
  -> 前端统一渲染为查询弹窗、编辑弹窗、页面跳转或确认动作
```

所以它的重点不是“理解整条业务流程”，而是“把标准实体操作通用化”。

## 4. 什么是 workflow skill

`workflow skill` 可以理解成一个模块级的业务能力包。

它不是为了处理普通列表查询和简单表单编辑，而是为了处理这些场景：

- 上传文件
- 解析预览
- 确认导入
- 审批发起
- 审批通过/驳回
- 状态流转
- 批量处理
- 回写其他系统或其他业务域

它的典型处理链路是：

```text
用户自然语言
  -> AI 判断命中哪个模块级流程 skill
  -> skill 判断当前属于哪个 action
  -> workflow runtime 按流程步骤组织接口和前端动作
  -> 前端渲染上传、预览、确认、执行、结果跳转
```

所以它的重点不是“通用增删改查”，而是“把业务流程动作封装成可复用的 action 包”。

## 5. 两者的边界

可以用一句简单的话判断：

- 只是标准实体操作，优先走 `CRUD runtime`
- 一旦涉及流程编排，优先走 `workflow skill`

更具体一点：

适合 `CRUD runtime` 的特征：

- 目标对象明确，是某个实体
- 动作是查、看、改、删、新增
- 接口通常是标准列表、详情、保存、删除
- 前端通常是表格、详情页、表单弹窗、跳转页

适合 `workflow skill` 的特征：

- 一个请求里通常不止一步
- 需要上传、解析、预览、确认、执行
- 需要跨多个接口或多个实体联动
- 需要更强的权限、校验、审计、回跳和留痕
- 失败后通常需要明确的异常提示和流程恢复

## 6. text2sql 放在哪一层

`text2sql` 更适合做查询辅助能力，不适合做当前项目的主写入能力。

推荐判断如下：

- 查询类场景：可以在 `CRUD runtime` 内部受控使用 `text2sql`，或者使用查询构造器
- 新增、修改、删除：不要直接把自然语言转成 SQL 写库，应走实体接口和 `CRUD runtime`
- 导入、审批、状态流转、回写、批处理：不要走裸 SQL，应走 `workflow skill` + 业务接口

换句话说：

- `text2sql` 可以作为“查”的实现手段之一
- 但它不应该成为“改”的主路径

## 7. 当前项目里的推荐划分

### 7.1 适合归到 CRUD runtime 的动作

下面这些动作更适合由通用实体运行时承接：

| 用户意图 | 推荐归属 | 原因 |
| --- | --- | --- |
| 查最近 10 条合同 | `CRUD runtime` | 标准列表查询 |
| 打开这条合同 | `CRUD runtime` | 标准详情查看/页面跳转 |
| 新增一个项目 | `CRUD runtime` | 标准新增表单 |
| 修改这条模具信息 | `CRUD runtime` | 标准编辑表单 |
| 删除这条零件 | `CRUD runtime` | 标准删除确认 |
| 查某个项目下的模具 | `CRUD runtime` | 仍然是受筛选条件约束的实体查询 |

当前代码里，已经较接近这条线的实体包括：

- 项目 `project`
- 合同 `contract`
- 模具 `mold`
- 零件 `part`

对应原型实现位于：

- `ruoyi-fastapi-backend/module_ai/service/ai_skill_runtime_service.py`

### 7.2 适合归到 workflow skill 的动作

下面这些动作更适合由模块级业务 skill 承接：

| 用户意图 | 推荐归属 | 原因 |
| --- | --- | --- |
| 上传合同 PDF | `workflow skill` | 涉及上传、解析、预览、确认导入 |
| 导入合同 Excel | `workflow skill` | 不是普通表单新增，而是导入流程 |
| 导出当前合同列表 | `workflow skill` | 属于模块动作，不是标准 CRUD |
| 确认导入这次解析结果 | `workflow skill` | 需要流程上下文和确认步骤 |
| 发起审批 | `workflow skill` | 属于业务流程动作 |
| 审批通过/驳回 | `workflow skill` | 属于状态流转和留痕动作 |
| 工单回写 | `workflow skill` | 属于跨步骤、跨对象业务流程 |
| 批量确认或批量执行 | `workflow skill` | 需要额外校验、确认和结果反馈 |

对当前项目来说，比较典型的 `workflow skill` 方向包括：

- 合同导入 skill
- 审批动作 skill
- 工单回写 skill
- 批量处理 skill

## 8. 为什么 CRUD 不要继续拆成很多 skill

普通 CRUD 如果继续按菜单、页面、按钮拆 skill，后面会出现几个问题：

1. skill 数量会持续膨胀
2. 相似能力会重复建设
3. 边界会越来越模糊
4. 后端和前端都不容易统一动作协议
5. 一个实体新增字段后，可能要同步改很多 skill

所以更合适的方式是：

- 普通 CRUD 走一套通用 `CRUD runtime`
- 实体差异放在 `entity registry` 和元数据里
- 真正有业务流程含义的动作，再用模块级 `workflow skill` 承接

## 9. 当前项目可直接套用的判断规则

如果用户说的是下面这些话，优先按 `CRUD runtime` 理解：

- 查合同
- 打开项目
- 编辑模具
- 删除零件
- 新增项目

如果用户说的是下面这些话，优先按 `workflow skill` 理解：

- 上传合同 PDF
- 先解析再预览
- 确认导入
- 发起审批
- 审批通过
- 回写工单
- 批量执行

## 10. 最终建议

对于 management-system，推荐采用下面这套组合：

1. 保留统一 AI 主入口
2. 普通实体操作走 `CRUD runtime`
3. 查询场景可在 runtime 内部受控借助 `text2sql`
4. 新增、修改、删除不直接走裸 SQL
5. 导入、审批、流转、回写、批量动作走模块级 `workflow skill`

可以把这套原则再压缩成一句话：

- 查，可以受控借助 `text2sql`
- 改，走 `CRUD runtime` 和业务 API
- 流程，走 `workflow skill`
