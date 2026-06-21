"""采购查询关键词与文本路由规则。"""

from __future__ import annotations

import re

PROCUREMENT_KEYWORDS = {
    "采购",
    "下单",
    "请购",
    "申购",
    "供应商",
    "到货",
    "入库",
    "设计上传",
    "钢板",
    "物料",
    "purchase",
    "procurement",
    "order",
}
PROCUREMENT_QUERY_ACTION_KEYWORDS = {
    "查询",
    "查一下",
    "查",
    "查看",
    "看一下",
    "看看",
    "有哪些",
    "列表",
    "我的",
    "当前",
    "关联的",
    "关联",
    "有关的",
    "有关",
    "相关的",
    "相关",
    "负责的",
    "负责",
    "最近",
    "状态",
    "进度",
    "跟单",
    "是否",
    "还有多少",
    "多少",
    "未完成",
    "没干完",
    "待交付",
    "待交货",
    "未发货",
    "没交完",
    "发货",
    "交货",
    "交了",
    "交完",
    "到哪",
    "到哪里",
    "谁在处理",
}
PROCUREMENT_QUERY_OBJECT_KEYWORDS = {
    "采购申请",
    "零件",
    "物料",
    "订单",
    "采购单",
    "采购订单",
    "送货",
    "入库",
    "供应商",
    "询价",
    "报价",
    "接单",
    "协同",
    "执行",
    "未完成",
    "没干完",
    "待交付",
    "待交货",
    "未发货",
    "没交完",
    "发货",
    "交货",
    "交完",
}
PROCUREMENT_QUERY_STOPWORDS = (
    "查询",
    "查一下",
    "查看",
    "查",
    "看一下",
    "看看",
    "有哪些",
    "列表",
    "我的",
    "我",
    "当前",
    "关联的",
    "关联",
    "有关的",
    "有关",
    "相关的",
    "相关",
    "负责的",
    "负责",
    "最近",
    "所有",
    "所有的",
    "全部",
    "全部的",
    "帮我",
    "请",
    "零件",
    "物料",
    "采购订单",
    "采购单",
    "订单",
    "状态",
    "进度",
    "跟单",
    "还有多少",
    "多少",
    "未完成",
    "没干完",
    "待交付",
    "待交货",
    "未发货",
    "没交完",
    "发货",
    "交货",
    "交了",
    "交完",
    "到哪了",
    "到哪里了",
    "到哪",
    "到哪里",
    "谁在处理",
    "采购申请",
    "供应商",
    "询价",
    "报价",
    "接单",
    "协同",
)
PROCUREMENT_CODE_RE = re.compile(
    r"(?<![A-Za-z0-9_.-])(?:PO|PR|M)[A-Za-z0-9_.-]{2,}(?![A-Za-z0-9_.-])",
    re.I,
)
PROCUREMENT_ORDER_CODE_RE = re.compile(
    r"(?<![A-Za-z0-9_.-])PO[A-Za-z0-9_.-]{2,}(?![A-Za-z0-9_.-])",
    re.I,
)
PROCUREMENT_DETAIL_CONTENT_KEYWORDS = ("明细", "详情", "物料", "零件", "规格", "数量")
PROCUREMENT_DELIVERY_CONTENT_KEYWORDS = ("送货", "发货", "交货", "交付")
PROCUREMENT_ARRIVAL_CONTENT_KEYWORDS = ("到货", "到达")
PROCUREMENT_INBOUND_CONTENT_KEYWORDS = ("入库", "仓库")


def has_procurement_intent(content: str) -> bool:
    normalized = content.lower()
    return any(keyword.lower() in normalized for keyword in PROCUREMENT_KEYWORDS)


def fallback_has_procurement_query_intent(
    content: str,
    *,
    scheduling_order_code_re: re.Pattern[str] | None = None,
) -> bool:
    if scheduling_order_code_re is not None and scheduling_order_code_re.search(content):
        return False
    normalized = content.lower()
    has_action = any(
        keyword.lower() in normalized for keyword in PROCUREMENT_QUERY_ACTION_KEYWORDS
    )
    has_object = any(
        keyword.lower() in normalized for keyword in PROCUREMENT_QUERY_OBJECT_KEYWORDS
    )
    has_order_like_code = bool(PROCUREMENT_CODE_RE.search(normalized))
    return has_action and (has_object or has_order_like_code)


def extract_procurement_query(content: str) -> str:
    code_candidates = PROCUREMENT_CODE_RE.findall(content)
    if code_candidates:
        return code_candidates[0]

    query = content.strip()
    for keyword in PROCUREMENT_QUERY_STOPWORDS:
        query = query.replace(keyword, " ")
    query = re.sub(r"[，,。？?！!：:；;（）()\[\]{}]", " ", query)
    query = " ".join(query.split())
    return query[:80]


def has_procurement_query_action(content: str) -> bool:
    normalized = content.lower()
    return any(keyword.lower() in normalized for keyword in PROCUREMENT_QUERY_ACTION_KEYWORDS)


def detail_content_requested(content: str) -> bool:
    return any(keyword in content for keyword in PROCUREMENT_DETAIL_CONTENT_KEYWORDS)


def delivery_content_requested(content: str) -> bool:
    return any(keyword in content for keyword in PROCUREMENT_DELIVERY_CONTENT_KEYWORDS)


def arrival_content_requested(content: str) -> bool:
    return any(keyword in content for keyword in PROCUREMENT_ARRIVAL_CONTENT_KEYWORDS)


def inbound_content_requested(content: str) -> bool:
    return any(keyword in content for keyword in PROCUREMENT_INBOUND_CONTENT_KEYWORDS)
