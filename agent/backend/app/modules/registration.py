"""后端默认模块注册 helper。"""

from __future__ import annotations

import logging
from collections.abc import Callable

ModuleRegistrar = Callable[[], None]


def register_default_module_extensions(
    registrars: tuple[ModuleRegistrar, ...],
    *,
    event_name: str,
    logger: logging.Logger,
) -> None:
    for register_module in registrars:
        try:
            register_module()
        except Exception:  # noqa: BLE001 - 单个模块注册失败不应阻断其它来源。
            logger.exception(
                event_name,
                extra={"registrar": getattr(register_module, "__name__", "unknown")},
            )
