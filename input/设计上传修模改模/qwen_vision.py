import json
import os
import re
from typing import Dict, List, Optional

import dashscope


def _extract_json_block(text: str) -> Optional[Dict]:
    if not text:
        return None
    match = re.search(r"\{[\s\S]*\}", text)
    if not match:
        return None
    try:
        return json.loads(match.group(0))
    except Exception:
        return None


def _normalize_comparison_result(raw_text: str) -> Dict:
    parsed = _extract_json_block(raw_text)
    if isinstance(parsed, dict):
        changes = parsed.get("changes")
        if isinstance(changes, str):
            changes = [changes]
        if not isinstance(changes, list):
            changes = []
        return {
            "summary": parsed.get("summary") or parsed.get("info") or "",
            "changes": [str(c) for c in changes if c],
            "material": parsed.get("material") or "未识别",
            "raw": raw_text,
        }
    return {
        "summary": raw_text or "无",
        "changes": [],
        "material": "未识别",
        "raw": raw_text or "",
    }


def _normalize_result(raw_text: str) -> Dict:
    parsed = _extract_json_block(raw_text)
    if isinstance(parsed, dict):
        return {
            "material": parsed.get("material") or "未识别",
            "info": parsed.get("info") or parsed.get("related_info") or raw_text,
            "raw": raw_text,
        }
    return {"material": "未识别", "info": raw_text or "无", "raw": raw_text or ""}


def _call_qwen(content: List[Dict], prompt: str) -> Dict:
    api_key = os.getenv("DASHSCOPE_API_KEY", "sk-b914a22f165e477396d760bbb0a6b25d")
    dashscope.api_key = api_key

    messages_content = list(content) + [{"text": prompt}]

    try:
        response = dashscope.MultiModalConversation.call(
            model=os.getenv("QWEN_VL_MODEL", "qwen-vl-max"),
            messages=[{"role": "user", "content": messages_content}],
        )

        status_code = getattr(response, "status_code", None)
        if status_code is not None and status_code != 200:
            message = getattr(response, "message", None) or str(response)
            return {"success": False, "text": "", "error": f"API {status_code}: {message}"}

        if isinstance(response, dict):
            code = response.get("code")
            if code and code not in ("Success", "success", None):
                return {
                    "success": False,
                    "text": "",
                    "error": response.get("message") or str(response),
                }

        text = ""
        output = getattr(response, "output", None)
        if isinstance(output, dict):
            choices = output.get("choices") or []
            if choices:
                message = choices[0].get("message", {})
                msg_content = message.get("content", [])
                if isinstance(msg_content, list) and msg_content:
                    first = msg_content[0]
                    if isinstance(first, dict):
                        text = first.get("text", "")
        if not text:
            text = str(response)
            if "AccessDenied" in text or "InvalidApiKey" in text:
                return {"success": False, "text": text, "error": text}

        return {"success": True, "text": text}
    except Exception as exc:
        return {"success": False, "text": "", "error": str(exc)}


def _image_content(image_path: str) -> Dict:
    abs_path = os.path.abspath(image_path)
    return {"image": f"file://{abs_path}"}


def analyze_image_with_qwen(image_path: str, prompt: Optional[str] = None) -> Dict:
    """调用千问视觉模型分析零件图片，返回结构化字段。"""
    default_prompt = (
        "请分析该机械零件图片，并严格返回JSON："
        '{"material":"材质","info":"关键特征、工艺或用途简述"}'
    )
    result = _call_qwen([_image_content(image_path)], prompt or default_prompt)
    if not result["success"]:
        return {
            "success": False,
            "material": "未识别",
            "info": f"视觉分析失败: {result.get('error', '未知错误')}",
            "raw": "",
        }
    normalized = _normalize_result(result["text"])
    normalized["success"] = True
    return normalized


def compare_drawing_changes(old_png: str, new_png: str, part_key: str = "") -> Dict:
    """对比新旧两张零件图，识别修改内容。"""
    prompt = (
        f"这是机械模具零件「{part_key}」的改模前后对比图。"
        "第一张是改模前（旧图），第二张是改模后（新图）。"
        "请仔细对比两图的尺寸标注、孔位、外形、加工说明等差异，"
        "严格返回JSON："
        '{"summary":"变更概述","changes":["具体变更1","具体变更2"],"material":"材质（如有）"}'
    )
    result = _call_qwen([_image_content(old_png), _image_content(new_png)], prompt)
    if not result["success"]:
        return {
            "success": False,
            "summary": f"对比分析失败: {result.get('error', '未知错误')}",
            "changes": [],
            "material": "未识别",
            "raw": "",
        }
    normalized = _normalize_comparison_result(result["text"])
    normalized["success"] = True
    return normalized


def analyze_added_part(new_png: str, part_key: str = "") -> Dict:
    """分析新增零件。"""
    prompt = (
        f"这是机械模具中新增的零件「{part_key}」。"
        "请描述其形状、尺寸标注、加工要求等关键信息，"
        "严格返回JSON："
        '{"summary":"零件概述","changes":["特征或要求1","特征或要求2"],"material":"材质（如有）"}'
    )
    result = _call_qwen([_image_content(new_png)], prompt)
    if not result["success"]:
        return {
            "success": False,
            "summary": f"分析失败: {result.get('error', '未知错误')}",
            "changes": [],
            "material": "未识别",
            "raw": "",
        }
    normalized = _normalize_comparison_result(result["text"])
    normalized["success"] = True
    return normalized


def analyze_deleted_part(old_png: str, part_key: str = "") -> Dict:
    """分析已删除零件。"""
    prompt = (
        f"该机械模具零件「{part_key}」已在改模中被删除。"
        "请根据图片描述原零件的关键信息（形状、尺寸、加工要求等），"
        "严格返回JSON："
        '{"summary":"原零件概述","changes":["原零件特征1","原零件特征2"],"material":"材质（如有）"}'
    )
    result = _call_qwen([_image_content(old_png)], prompt)
    if not result["success"]:
        return {
            "success": False,
            "summary": f"分析失败: {result.get('error', '未知错误')}",
            "changes": [],
            "material": "未识别",
            "raw": "",
        }
    normalized = _normalize_comparison_result(result["text"])
    normalized["success"] = True
    return normalized
