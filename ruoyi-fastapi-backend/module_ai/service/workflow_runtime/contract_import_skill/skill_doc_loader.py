import json
from functools import lru_cache
from pathlib import Path
from typing import Any


class ContractImportSkillDocLoader:
    _SKILL_DOC_PATH = Path(__file__).with_name('SKILL.md')
    _META_HEADING = '## Meta'
    _PROMPT_HEADING = '## Prompt'

    @classmethod
    @lru_cache(maxsize=1)
    def load_doc(cls) -> dict[str, Any]:
        content = cls._SKILL_DOC_PATH.read_text(encoding='utf-8').strip()
        meta = cls._extract_meta(content)
        prompt = cls._extract_section(content, cls._PROMPT_HEADING)
        return {'meta': meta, 'prompt': prompt}

    @classmethod
    def load_manifest(cls) -> dict[str, Any]:
        return dict(cls.load_doc().get('meta') or {})

    @classmethod
    def load_prompt(cls) -> str:
        return str(cls.load_doc().get('prompt') or '').strip()

    @classmethod
    def _extract_meta(cls, content: str) -> dict[str, Any]:
        section = cls._extract_section(content, cls._META_HEADING)
        if not section:
            return {}

        start_token = '```json'
        end_token = '```'
        start = section.find(start_token)
        if start == -1:
            raise ValueError('SKILL.md 的 Meta 段缺少 ```json 代码块')

        payload = section[start + len(start_token) :].strip()
        end = payload.find(end_token)
        if end == -1:
            raise ValueError('SKILL.md 的 Meta 段缺少结束代码块 ```')

        return json.loads(payload[:end].strip())

    @classmethod
    def _extract_section(cls, content: str, heading: str) -> str:
        start = content.find(heading)
        if start == -1:
            return ''

        body = content[start + len(heading) :].lstrip('\r\n')
        next_heading_index = body.find('\n## ')
        if next_heading_index == -1:
            return body.strip()
        return body[:next_heading_index].strip()
