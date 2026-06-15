# scheduling_action

Confirmed high-risk writes to the LAN scheduling system. Use only for `production_planner` sessions and only after the backend has a real user confirmation.

Allowed actions:

- `formal_schedule_part`: write a single order/part into formal scheduling through `POST /scheduling/api/order-scheduling/action/`.
- `formal_schedule_batch`: write a batch of order/part scheduling actions through `POST /scheduling/api/order-scheduling/batch-action/`.
- `outsource_operation`: write an operation outsource decision through `POST /scheduling/api/machine-schedule/outsource/`.
- `apply_route_adjustment`: apply a previously previewed route/resource adjustment through `POST /scheduling/api/route-adjustment/apply/`.
- `move_gantt_item`: move a Gantt schedule item through `POST /scheduling/api/gantt/move/`.
- `create_exception`: report a production exception through `POST /scheduling/api/exceptions/`.
- `schedule_urgent_order`: execute a confirmed urgent insertion through `POST /scheduling/api/urgent-order/schedule/`.

Hard rules:

- Never call this skill for unconfirmed user intent.
- `confirmed` must be `true` and must come from a confirmation interaction or equivalent backend-confirmed user action.
- `idempotencyKey` is required for every write.
- A business scope is required. Formal scheduling must include order, part and action/operation. Batch writes must include selected orders/parts plus the action. Outsource writes must include operation and supplier scope. Route adjustment must include operation and target resource. Gantt move must include the schedule item and target start. Exception reporting must include machine/resource. Urgent insertion must include order. `preplanSessionId` or another stable reference may be included when the action is launched from a preplan card, but it is not required for formal scheduling.
- Do not invent scheduling results. Display only what the scheduling API returns.
- On failure, return the interface, status and reason; do not guess root causes.

Tool call examples:

```json
{
  "name": "scheduling_action",
  "arguments": {
    "action": "formal_schedule_part",
    "payload": {
      "order": "WO202606110001",
      "part": "M250238-P4-UB-07",
      "action": "run",
      "confirmed": true,
      "idempotencyKey": "scheduling:formal:..."
    }
  }
}
```

```json
{
  "name": "scheduling_action",
  "arguments": {
    "action": "schedule_urgent_order",
    "payload": {
      "order": "WO202606120001",
      "reason": "客户急单",
      "confirmed": true,
      "idempotencyKey": "scheduling:urgent:..."
    }
  }
}
```

```json
{
  "name": "scheduling_action",
  "arguments": {
    "action": "create_exception",
    "payload": {
      "machine": "CNC04",
      "durationHours": 2,
      "reason": "故障",
      "confirmed": true,
      "idempotencyKey": "scheduling:exception:..."
    }
  }
}
```

```json
{
  "name": "scheduling_action",
  "arguments": {
    "action": "formal_schedule_batch",
    "payload": {
      "orders": [
        {"order": "WO202606110001", "part": "M250238-P4-UB-07"}
      ],
      "action": "run",
      "confirmed": true,
      "idempotencyKey": "scheduling:batch:..."
    }
  }
}
```

```json
{
  "name": "scheduling_action",
  "arguments": {
    "action": "outsource_operation",
    "payload": {
      "order": "WO202606110001",
      "part": "M250238-P4-UB-07",
      "operation": "OP-10",
      "supplierId": "SUP-001",
      "confirmed": true,
      "idempotencyKey": "scheduling:outsource:..."
    }
  }
}
```
