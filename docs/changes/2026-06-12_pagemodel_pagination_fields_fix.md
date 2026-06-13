# PageModel 分页字段校验修复

作者：鲁统林

日期：2026-06-12

## 问题现象

后端接口返回分页数据时出现 Pydantic 校验错误：

```text
3 validation errors for PageModel
pageNum Field required
pageSize Field required
hasNext Field required
```

实际传入 `PageModel` 的数据只有：

```json
{
  "rows": [],
  "total": 0
}
```

但当前 `PageModel` 已要求完整分页字段：

```json
{
  "rows": [],
  "pageNum": 1,
  "pageSize": 10,
  "total": 0,
  "hasNext": false
}
```

## 原因分析

`ruoyi-fastapi-backend/common/vo.py` 中的 `PageModel` 定义包含 `rows`、`page_num`、`page_size`、`total`、`has_next` 五个字段，并通过 `alias_generator=to_camel` 对外使用驼峰字段名。

部分 DAO 仍按旧分页结构构造 `PageModel(rows=..., total=...)`，缺少 `pageNum`、`pageSize`、`hasNext`，因此触发校验失败。

## 修改方案

本次没有放宽 `PageModel` 的字段要求，而是在具体 DAO 中补齐分页返回结构，保持接口响应格式一致。

## 修改范围

1. `ruoyi-fastapi-backend/module_admin/dao/project_node_dao.py`

   将项目节点分页查询改为直接复用 `PageUtil.paginate(..., is_page=True)`，由统一分页工具返回完整 `PageModel`，避免手动拼接遗漏字段。

2. `ruoyi-fastapi-backend/module_admin/dao/purchase_delivery_plan_dao.py`

   在采购交付计划分页返回中补齐：

   - `pageNum`
   - `pageSize`
   - `hasNext`

## 验证结果

已执行轻量语法检查：

```text
python -m compileall -q ruoyi-fastapi-backend\module_admin\dao\project_node_dao.py ruoyi-fastapi-backend\module_admin\dao\purchase_delivery_plan_dao.py
```

检查通过。

同时扫描同类旧写法 `PageModel(rows=..., total=...)`，未发现其他遗漏位置。
