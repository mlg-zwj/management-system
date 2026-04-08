# Work Order DB Bridge Usage

这个临时脚本用于把本地 `ruoyi_fastapi` 的工单同步到远端排产库。

脚本路径：

`ruoyi-fastapi-backend/scripts/work_order_db_bridge.py`

## 1. 手动同步

按本地工单 `id` 同步：

```powershell
python .\ruoyi-fastapi-backend\scripts\work_order_db_bridge.py sync --order-id 28
```

按工单号同步：

```powershell
python .\ruoyi-fastapi-backend\scripts\work_order_db_bridge.py sync --order-no WO202604080001
```

同步最近 N 张工单：

```powershell
python .\ruoyi-fastapi-backend\scripts\work_order_db_bridge.py sync --latest 3
```

只看结果、不真正写远端：

```powershell
python .\ruoyi-fastapi-backend\scripts\work_order_db_bridge.py sync --order-id 28 --dry-run
```

## 2. 自动监听

启动监听后，本地新建工单会自动同步到远端：

```powershell
python .\ruoyi-fastapi-backend\scripts\work_order_db_bridge.py listen
```

当前使用的是 PostgreSQL `NOTIFY` 触发。

## 3. 当前同步内容

每次同步会写远端这几张表：

- `public.work_order`
- `public.order_operation`
- `public.operationplan`

其中 `operationplan` 的每道工序时长，会强制按本地 `process_operation.hours` 对齐。

## 4. 日志文件

可查看这些日志：

- `ruoyi-fastapi-backend/logs/work_order_db_bridge_v3.out.log`
- `ruoyi-fastapi-backend/logs/work_order_db_bridge_v3.err.log`

## 5. 说明

- 默认本地库连接已经写在脚本里，一般不需要额外传数据库参数。
- 这是临时桥接方案，后续库打通后可以删除。
