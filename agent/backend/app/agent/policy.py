"""Role based capability policy for the shared AgentService."""

from __future__ import annotations

from dataclasses import dataclass

CAPABILITY_CHAT = "chat"
CAPABILITY_PROCUREMENT = "procurement"
CAPABILITY_PROCUREMENT_QUERY = "procurement_query"
CAPABILITY_PROCUREMENT_RESUME = "procurement_resume"
CAPABILITY_SUPPLIER_REPLY = "supplier_reply"

VALID_AUTH_ROLES = frozenset({"admin", "buyer", "supplier", "user"})

ROLE_CAPABILITIES: dict[str, frozenset[str]] = {
    "admin": frozenset(
        {
            CAPABILITY_CHAT,
            CAPABILITY_PROCUREMENT,
            CAPABILITY_PROCUREMENT_QUERY,
            CAPABILITY_PROCUREMENT_RESUME,
            CAPABILITY_SUPPLIER_REPLY,
        }
    ),
    "buyer": frozenset(
        {
            CAPABILITY_CHAT,
            CAPABILITY_PROCUREMENT,
            CAPABILITY_PROCUREMENT_QUERY,
            CAPABILITY_PROCUREMENT_RESUME,
        }
    ),
    "supplier": frozenset(
        {
            CAPABILITY_CHAT,
            CAPABILITY_PROCUREMENT_QUERY,
            CAPABILITY_SUPPLIER_REPLY,
        }
    ),
    "user": frozenset({CAPABILITY_CHAT}),
    "dev": frozenset(
        {
            CAPABILITY_CHAT,
            CAPABILITY_PROCUREMENT,
            CAPABILITY_PROCUREMENT_QUERY,
            CAPABILITY_PROCUREMENT_RESUME,
            CAPABILITY_SUPPLIER_REPLY,
        }
    ),
}


@dataclass(frozen=True, slots=True)
class AgentPolicy:
    role: str
    capabilities: frozenset[str]

    def allows(self, capability: str) -> bool:
        return capability in self.capabilities


def normalize_role(role: str | None) -> str:
    value = (role or "user").strip().lower()
    return value if value in ROLE_CAPABILITIES else "user"


def policy_for_role(role: str | None) -> AgentPolicy:
    normalized = normalize_role(role)
    return AgentPolicy(role=normalized, capabilities=ROLE_CAPABILITIES[normalized])
