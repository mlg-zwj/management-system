"""把统一任务平台任务投影成角色待办提醒。"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass

from backend.app.platform.tasks.schemas import AgentTaskRead
from backend.app.platform.tasks.service import AgentTaskAccessContext, AgentTaskService

ACTIVE_QUEUE_STATUSES = ("pending", "in_progress", "waiting_external")


@dataclass(frozen=True, slots=True)
class RoleQueueTaskItem:
    id: str | None
    kind: str
    title: str
    subtitle: str | None = None
    dedupe_key: str | None = None


def extend_queue_items(
    items: list[RoleQueueTaskItem],
    task_items: Iterable[RoleQueueTaskItem],
) -> None:
    seen = {_role_queue_item_key(item) for item in items}
    for task_item in task_items:
        key = _role_queue_item_key(task_item)
        if key in seen:
            continue
        seen.add(key)
        items.append(task_item)


async def role_queue_items_from_agent_tasks(
    *,
    service: AgentTaskService,
    access: AgentTaskAccessContext,
    role_keys: tuple[str, ...],
    kind_aliases: Mapping[str, str] | None = None,
    limit: int = 20,
) -> list[RoleQueueTaskItem]:
    """读取当前角色的未完成统一任务，供侧边栏/待办入口预加载。"""

    items: list[RoleQueueTaskItem] = []
    seen_task_ids: set[str] = set()
    normalized_role_keys = tuple(
        key.strip().lower() for key in role_keys if key and key.strip()
    )
    for role_key in normalized_role_keys:
        for status in ACTIVE_QUEUE_STATUSES:
            tasks = await service.list_tasks(
                access=access,
                role_key=role_key,
                status=status,
                limit=limit,
            )
            for task in tasks:
                if task.id in seen_task_ids:
                    continue
                seen_task_ids.add(task.id)
                items.append(
                    role_queue_item_from_agent_task(
                        task,
                        kind_aliases=kind_aliases,
                    )
                )
                if len(items) >= limit:
                    return items
    return items


def role_queue_item_from_agent_task(
    task: AgentTaskRead,
    *,
    kind_aliases: Mapping[str, str] | None = None,
) -> RoleQueueTaskItem:
    aliases = kind_aliases or {}
    kind = aliases.get(task.task_type, task.task_type)
    return RoleQueueTaskItem(
        id=task.source_biz_id or task.id,
        kind=kind,
        title=task.title or task.source_biz_id or task.task_type,
        subtitle=task.summary or _status_subtitle(task.status),
        dedupe_key=_agent_task_dedupe_key(task),
    )


def _status_subtitle(status: str) -> str | None:
    return {
        "pending": "待处理",
        "in_progress": "处理中",
        "waiting_external": "等待外部处理",
    }.get(status)


def _role_queue_item_key(item: RoleQueueTaskItem) -> tuple[str, str]:
    dedupe_key = (item.dedupe_key or "").strip()
    if dedupe_key:
        return (item.kind, dedupe_key)
    stable_id = (item.id or "").strip()
    if stable_id:
        return (item.kind, stable_id)
    return (item.kind, item.title.strip())


def _agent_task_dedupe_key(task: AgentTaskRead) -> str | None:
    if task.source_biz_id:
        return task.source_biz_id
    payload = task.payload if isinstance(task.payload, dict) else {}
    return _first_non_empty_str(
        payload,
        "sourceBizId",
        "source_biz_id",
        "taskId",
        "id",
    )


def _first_non_empty_str(source: object, *keys: str) -> str | None:
    if not isinstance(source, Mapping):
        return None
    for key in keys:
        value = source.get(key)
        if value is not None and str(value).strip():
            return str(value).strip()
    return None
