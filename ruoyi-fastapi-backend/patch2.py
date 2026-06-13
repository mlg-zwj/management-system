import os

file_path = r'd:\management-system\ruoyi-fastapi-backend\agent\backend\app\agent\service.py'
with open(file_path, 'r', encoding='utf-8') as f:
    content = f.read()

target = """    def _fallback_has_scheduling_query_intent(self, content: str) -> bool:
        normalized = content.lower()
        return any(
            keyword.lower() in normalized for keyword in SCHEDULING_QUERY_KEYWORDS
        )"""

replacement = """    def _fallback_has_scheduling_query_intent(self, content: str) -> bool:
        normalized = content.lower()
        if any(keyword.lower() in normalized for keyword in SCHEDULING_QUERY_KEYWORDS):
            return True
        if SCHEDULING_ORDER_CODE_RE.search(content) or SCHEDULING_FULL_PART_CODE_RE.search(content) or SCHEDULING_MOLD_CODE_RE.search(content):
            return True
        if any(keyword in normalized for keyword in ("零件", "物料", "钢料", "工单", "清单")):
            return True
        return False"""

if target in content:
    content = content.replace(target, replacement)
    with open(file_path, 'w', encoding='utf-8') as f:
        f.write(content)
    print("Patch applied.")
else:
    print("Target not found.")
