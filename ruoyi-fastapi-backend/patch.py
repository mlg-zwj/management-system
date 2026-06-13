import os
import re

file_path = r'd:\management-system\ruoyi-fastapi-backend\agent\backend\app\agent\skills\scheduling_query.py'
with open(file_path, 'r', encoding='utf-8') as f:
    content = f.read()

# Fix 1: item parameter
content = content.replace(
    'part = _first_non_empty(part_row, "name", "item_id", "part_code", "part")',
    'part = _first_non_empty(part_row, "name", "item", "item_id", "part_code", "part")'
)
content = content.replace(
    'operations_response = client.list_operations(order=order, part=part)',
    'operations_response = client.list_operations(order=order, part=part, item=part)'
)

# Fix 2: regex order extraction
new_dispatch = '''def _dispatch_query(client: SchedulingApiClient, request: dict[str, Any]) -> dict[str, Any]:
    intent = str(request.get("intent") or "list_orders")
    filters = request.get("filters") if isinstance(request.get("filters"), dict) else {}
    if not filters.get("order") and request.get("query"):
        import re
        match = re.search(r"([0-9A-Za-z]+-[0-9A-Za-z]+|WO\\d+)", str(request.get("query")))
        if match:
            filters["order"] = match.group(1)
'''
content = content.replace(
    '''def _dispatch_query(client: SchedulingApiClient, request: dict[str, Any]) -> dict[str, Any]:
    intent = str(request.get("intent") or "list_orders")
    filters = request.get("filters") if isinstance(request.get("filters"), dict) else {}''',
    new_dispatch
)

with open(file_path, 'w', encoding='utf-8') as f:
    f.write(content)
print("Patch applied successfully.")
