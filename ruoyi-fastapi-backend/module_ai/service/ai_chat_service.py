import asyncio
import json
import re
import time
import uuid
from collections.abc import AsyncGenerator
from collections.abc import Callable
from datetime import datetime
from pathlib import Path
from typing import Any

import aiofiles
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import UploadFile

from common.vo import CrudResponseModel
from config.env import UploadConfig
from exceptions.exception import ServiceException
from module_ai.dao.ai_chat_dao import AiChatConfigDao
from module_ai.dao.ai_chat_runtime_dao import AiChatRuntimeDao
from module_ai.dao.ai_model_dao import AiModelDao
from module_ai.entity.do.ai_chat_session_do import AiChatMessage, AiChatSession
from module_ai.entity.vo.ai_chat_vo import (
    AgentDataModel,
    AiChatAttachmentUploadModel,
    AiChatConfigModel,
    AiChatInteractionCompleteRequestModel,
    AiChatInteractionCompleteResultModel,
    AiChatRequestModel,
    AiChatSessionBaseModel,
    AiChatSessionModel,
    ChatMessageModel,
    MessageMetrics,
    ModelInfoModel,
    SessionDataModel,
    SessionMetricsModel,
)
from module_ai.entity.vo.ai_model_vo import AiModelModel
from module_ai.entity.vo.ai_skill_vo import AiSkillModel
from module_ai.service.ai_skill_service import AiSkillService
from module_ai.service.entity_runtime.entity_action_runtime_service import EntityActionRuntimeService
from module_ai.service.interaction_runtime import InteractionBuilder
from module_ai.service.workflow_runtime.contract_data_skill import ContractDataSkillService
from module_ai.service.workflow_runtime.contract_import_skill import ContractImportWorkflowSkillService
from module_ai.service.workflow_runtime.contract_import_skill.actions import build_import_result_action
from module_ai.service.workflow_runtime.contract_import_skill.executor import ContractImportExecutor
from module_ai.service.workflow_runtime.risk_warning_skill import RiskWarningSkillService
from utils.common_util import CamelCaseUtil, SnakeCaseUtil
from utils.langgraph_util import LangGraphUtil
from utils.upload_util import UploadUtil


class AiChatService:
    """
    LangGraph-based AI chat service.
    """

    AGENT_ID = 'langgraph-chat'
    _RUN_CANCEL_EVENTS: dict[str, asyncio.Event] = {}
    _THINK_OPEN_TAG = '<think>'
    _THINK_CLOSE_TAG = '</think>'
    _PROJECT_ROOT = Path(__file__).resolve().parents[3]
    _UPLOAD_ROOT = (_PROJECT_ROOT / UploadConfig.UPLOAD_PATH).resolve()
    _INPUT_ROOT = (_PROJECT_ROOT / 'input').resolve()
    _ATTACHMENT_MAX_CHARS_PER_FILE = 12000
    _ATTACHMENT_MAX_CHARS_TOTAL = 24000
    _ATTACHMENT_MAX_EXCEL_ROWS = 30
    _ATTACHMENT_MAX_EXCEL_COLS = 12

    @classmethod
    def _resolve_temperature(cls, user_config: AiChatConfigModel, model_config: AiModelModel) -> float | None:
        return user_config.temperature or model_config.temperature

    @classmethod
    def _resolve_is_reasoning(cls, chat_req: AiChatRequestModel, model_config: AiModelModel) -> bool:
        if model_config.support_reasoning != 'Y':
            return False
        return bool(chat_req.is_reasoning)

    @classmethod
    def _resolve_history_config(cls, user_config: AiChatConfigModel) -> tuple[bool, int]:
        add_history = user_config.add_history_to_context == '0'
        num_history = user_config.num_history_runs or 3
        return bool(add_history), int(num_history)

    @classmethod
    def _build_session_title(cls, message: str | None) -> str:
        text = (message or '').strip()
        if not text:
            return '新对话'
        limit = 20
        return text[:limit] + ('...' if len(text) > limit else '')

    @classmethod
    def _merge_system_prompt(cls, user_prompt: str | None, skill_prompt: str | None) -> str | None:
        prompts = [item.strip() for item in [user_prompt, skill_prompt] if item and item.strip()]
        return '\n\n'.join(prompts) if prompts else None

    @classmethod
    def _sanitize_filename(cls, filename: str | None) -> tuple[str, str]:
        raw_name = Path(filename or 'attachment').name
        suffix = Path(raw_name).suffix.lower()
        stem = Path(raw_name).stem
        safe_stem = re.sub(r'[<>:"/\\|?*\x00-\x1f]+', '_', stem).strip(' .') or 'attachment'
        safe_stem = safe_stem[:80]
        return safe_stem, suffix

    @classmethod
    def _format_file_size(cls, file_size: int | float | None) -> str:
        if not file_size:
            return '0KB'
        if file_size < 1024 * 1024:
            return f'{max(1, round(file_size / 1024))}KB'
        return f'{file_size / (1024 * 1024):.1f}MB'

    @classmethod
    def _truncate_text(cls, text: str, limit: int) -> str:
        if len(text) <= limit:
            return text
        return text[:limit] + '\n\n[内容已截断]'

    @classmethod
    def _is_inside_root(cls, file_path: Path, root_path: Path) -> bool:
        try:
            file_path.resolve().relative_to(root_path.resolve())
            return True
        except ValueError:
            return False

    @classmethod
    def _resolve_upload_path(cls, relative_path: str) -> Path:
        return (cls._UPLOAD_ROOT / relative_path).resolve()

    @classmethod
    def _resolve_input_attachment_path(cls, raw_path: str) -> Path:
        candidate = Path(raw_path)
        if not candidate.is_absolute():
            candidate = cls._PROJECT_ROOT / candidate
        resolved = candidate.resolve()
        if not cls._is_inside_root(resolved, cls._INPUT_ROOT):
            raise ServiceException(message='附件路径必须位于项目根目录 input 文件夹内')
        if not resolved.exists() or not resolved.is_file():
            raise ServiceException(message=f'附件不存在: {resolved.name}')
        return resolved

    @classmethod
    def _build_attachment_records(cls, attachment_paths: list[Path]) -> list[dict[str, Any]]:
        records: list[dict[str, Any]] = []
        for item in attachment_paths:
            file_size = item.stat().st_size if item.exists() else 0
            records.append(
                {
                    'name': item.name,
                    'relative_path': item.relative_to(cls._PROJECT_ROOT).as_posix(),
                    'size_label': cls._format_file_size(file_size),
                    'type_label': item.suffix[1:].upper() if item.suffix else '文件',
                }
            )
        return records

    @classmethod
    def _build_attachment_summary_context(cls, attachment_paths: list[Path]) -> str:
        records = cls._build_attachment_records(attachment_paths)
        if not records:
            return ''
        lines = [
            f'附件{index}: {item["name"]} ({item["type_label"]}, {item["size_label"]})'
            for index, item in enumerate(records, start=1)
        ]
        return '以下是用户本轮上传的附件信息，请结合附件类型判断后续流程：\n\n' + '\n'.join(lines)

    @classmethod
    def _should_auto_execute_contract_import(
        cls,
        skill: AiSkillModel | None,
        attachment_paths: list[Path],
    ) -> bool:
        if not ContractImportWorkflowSkillService.supports_skill(skill):
            return False
        return any(item.suffix.lower() in {'.pdf', '.xlsx', '.xls'} for item in attachment_paths)

    @classmethod
    def _format_contract_import_progress(cls, message: str) -> str:
        text = str(message or '').strip()
        if not text:
            return ''
        return f'{text}\n\n'

    @classmethod
    async def _execute_contract_import_workflow(
        cls,
        query_db: AsyncSession,
        attachment_paths: list[Path],
        user_id: int,
        current_user_name: str,
        progress_callback: Callable[[str], None] | None = None,
    ) -> tuple[str, list[dict[str, Any]]]:
        result = await ContractImportExecutor.import_from_attachments(
            query_db=query_db,
            attachment_paths=attachment_paths,
            current_user_id=user_id,
            current_user_name=current_user_name,
            progress_callback=progress_callback,
        )
        contract_no = str(result.get('contractNo') or '-')
        contract_id = result.get('contractId')
        attachment_type = 'PDF' if result.get('attachmentType') == 'pdf' else 'Excel'
        content = (
            f'已完成合同{attachment_type}导入。\n\n'
            f'合同编号：{contract_no}\n'
            f'项目数量：{result.get("projectCount", 0)}\n'
            f'模具数量：{result.get("moldCount", 0)}\n'
            f'零件数量：{result.get("partCount", 0)}\n\n'
            '你可以点击下方按钮打开合同管理查看导入结果。'
        )
        ui_actions = [build_import_result_action(contract_no=contract_no, contract_id=contract_id)]
        return content, ui_actions

    @classmethod
    def _read_text_file(cls, file_path: Path) -> str:
        for encoding in ('utf-8', 'gbk', 'utf-8-sig', 'latin-1'):
            try:
                return file_path.read_text(encoding=encoding)
            except UnicodeDecodeError:
                continue
        return file_path.read_text(errors='ignore')

    @classmethod
    def _extract_pdf_text(cls, file_path: Path) -> str:
        import pdfplumber

        parts: list[str] = []
        with pdfplumber.open(file_path) as pdf:
            for page_index, page in enumerate(pdf.pages, start=1):
                page_text = (page.extract_text() or '').strip()
                if page_text:
                    parts.append(f'[第{page_index}页]\n{page_text}')
                if len('\n\n'.join(parts)) >= cls._ATTACHMENT_MAX_CHARS_PER_FILE * 2:
                    break
        return '\n\n'.join(parts)

    @classmethod
    def _extract_docx_text(cls, file_path: Path) -> str:
        from docx import Document

        document = Document(str(file_path))
        paragraphs = [paragraph.text.strip() for paragraph in document.paragraphs if paragraph.text and paragraph.text.strip()]
        return '\n'.join(paragraphs)

    @classmethod
    def _extract_excel_text(cls, file_path: Path) -> str:
        import pandas as pd

        sheets = pd.read_excel(str(file_path), sheet_name=None, dtype=str)
        sections: list[str] = []
        for sheet_name, dataframe in sheets.items():
            preview = dataframe.fillna('').iloc[: cls._ATTACHMENT_MAX_EXCEL_ROWS, : cls._ATTACHMENT_MAX_EXCEL_COLS]
            csv_text = preview.to_csv(index=False).strip()
            if csv_text:
                sections.append(f'[工作表] {sheet_name}\n{csv_text}')
        return '\n\n'.join(sections)

    @classmethod
    def _extract_attachment_text(cls, file_path: Path) -> str:
        suffix = file_path.suffix.lower()
        if suffix in {
            '.txt',
            '.md',
            '.csv',
            '.json',
            '.log',
            '.sql',
            '.yaml',
            '.yml',
            '.xml',
            '.html',
            '.htm',
            '.py',
            '.js',
            '.ts',
            '.tsx',
            '.jsx',
            '.java',
            '.go',
            '.rs',
            '.bat',
            '.sh',
        }:
            return cls._read_text_file(file_path)
        if suffix == '.pdf':
            return cls._extract_pdf_text(file_path)
        if suffix == '.docx':
            return cls._extract_docx_text(file_path)
        if suffix in {'.xlsx', '.xls'}:
            return cls._extract_excel_text(file_path)
        return ''

    @classmethod
    def _build_attachment_context(cls, attachment_paths: list[Path]) -> str:
        sections: list[str] = []
        remaining_chars = cls._ATTACHMENT_MAX_CHARS_TOTAL

        for index, file_path in enumerate(attachment_paths, start=1):
            if remaining_chars <= 0:
                break

            try:
                extracted_text = cls._extract_attachment_text(file_path).strip()
            except Exception as exc:
                extracted_text = f'[系统提示] 附件解析失败：{exc}'

            if not extracted_text:
                extracted_text = '[系统提示] 该附件已上传，但当前暂不支持直接解析此格式。'

            extracted_text = cls._truncate_text(extracted_text, cls._ATTACHMENT_MAX_CHARS_PER_FILE)
            section = f'附件{index}: {file_path.name}\n{extracted_text}'
            section = cls._truncate_text(section, remaining_chars)
            sections.append(section)
            remaining_chars -= len(section)

        return '\n\n'.join(sections).strip()

    @classmethod
    def _merge_user_message_with_attachments(cls, user_message: str | None, attachment_context: str | None) -> str:
        message = (user_message or '').strip()
        attachment_block = (attachment_context or '').strip()
        if not attachment_block:
            return message
        if message:
            return f'{message}\n\n以下是用户本轮上传的附件内容，请结合附件内容回答：\n\n{attachment_block}'
        return f'请先阅读以下附件内容，并基于附件内容回答用户问题：\n\n{attachment_block}'

    @classmethod
    def _convert_images_to_local_paths(cls, images: list[str] | None) -> list[str]:
        if not images:
            return []

        result: list[str] = []
        for image in images:
            if not image:
                continue
            if image.startswith(UploadConfig.UPLOAD_PREFIX):
                relative_path = image[len(UploadConfig.UPLOAD_PREFIX) :]
                if relative_path.startswith('/'):
                    relative_path = relative_path[1:]
                file_path = cls._resolve_upload_path(relative_path)
                if file_path.exists():
                    result.append(str(file_path))
            else:
                result.append(image)
        return result

    @classmethod
    async def upload_attachment_service(cls, file: UploadFile) -> CrudResponseModel:
        if not file.filename:
            raise ServiceException(message='附件名称不能为空')
        if not UploadUtil.check_file_extension(file):
            raise ServiceException(message='文件类型不合法')

        input_dir = cls._INPUT_ROOT
        input_dir.mkdir(parents=True, exist_ok=True)

        safe_stem, suffix = cls._sanitize_filename(file.filename)
        stored_name = f'{safe_stem}_{datetime.now().strftime("%Y%m%d%H%M%S")}_{uuid.uuid4().hex[:8]}{suffix}'
        target_path = input_dir / stored_name

        file_size = 0
        async with aiofiles.open(target_path, 'wb') as output_file:
            while True:
                chunk = await file.read(1024 * 1024 * 10)
                if not chunk:
                    break
                file_size += len(chunk)
                await output_file.write(chunk)

        return CrudResponseModel(
            is_success=True,
            result=AiChatAttachmentUploadModel(
                localPath=str(target_path),
                relativePath=target_path.relative_to(cls._PROJECT_ROOT).as_posix(),
                newFileName=stored_name,
                originalFilename=file.filename,
                fileSize=file_size,
            ),
            message='上传成功',
        )

    @classmethod
    def _model_supports_images(cls, model_config: AiModelModel) -> bool:
        capability_text = ' '.join(
            [
                str(model_config.model_type or ''),
                str(model_config.model_code or ''),
                str(model_config.model_name or ''),
            ]
        ).lower()

        looks_multimodal = bool(
            re.search(
                r'(vision|image|multi[\s-]?modal|multimodal|omni|vl|4v|多模态|视觉|图像|图片|gpt-4o|gpt-4\.1|claude-3|claude-4|gemini|glm-4v|minicpm-v|llama-3\.2-vision|qwen.*vl)',
                capability_text,
            )
        )
        return model_config.support_images == 'Y' or looks_multimodal

    @classmethod
    def _build_multimodal_model_message(cls, model_config: AiModelModel) -> str:
        model_code = model_config.model_code or '当前模型'
        if model_config.provider == 'DashScope':
            return (
                f'模型 [{model_code}] 不是可识别的多模态模型，请改用视觉模型，'
                '例如 qwen-vl-max、qwen-vl-plus 或 qwen2.5-vl 系列。'
            )
        return f'模型 [{model_code}] 不是可识别的多模态模型，请切换到支持图片输入的视觉模型。'

    @classmethod
    async def _resolve_skill_selection(
        cls, query_db: AsyncSession, chat_req: AiChatRequestModel
    ) -> tuple[AiSkillModel | None, str]:
        message = (chat_req.message or '').strip()
        requested_skill_code = (chat_req.skill_code or '').strip()
        effective_message = chat_req.message

        if requested_skill_code:
            skill = await cls._load_enabled_skill(query_db, requested_skill_code, strict=True)
            return skill, effective_message

        if message.startswith('/db'):
            requested_skill_code = EntityActionRuntimeService.SUPPORTED_SKILL_CODE
            effective_message = message[3:].strip() or '请根据我的数据库需求执行操作'
            skill = await cls._load_enabled_skill(query_db, requested_skill_code, strict=True)
            return skill, effective_message

        skill = await cls._auto_route_skill(query_db, effective_message, chat_req.attachment_paths or [])
        return skill, effective_message

    @classmethod
    async def _load_enabled_skill(
        cls, query_db: AsyncSession, skill_code: str, strict: bool = False
    ) -> AiSkillModel | None:
        if not skill_code:
            return None
        skill = await AiSkillService.ai_skill_detail_by_code_services(query_db, skill_code)
        if skill.skill_id and skill.status == '0':
            return skill
        if strict:
            raise ServiceException(message=f'技能[{skill_code}]不存在或未启用')
        return None

    @classmethod
    async def _auto_route_skill(
        cls, query_db: AsyncSession, user_message: str | None, attachment_paths: list[str] | None
    ) -> AiSkillModel | None:
        if ContractImportWorkflowSkillService.should_route(user_message, attachment_paths):
            skill = await cls._load_enabled_skill(
                query_db,
                ContractImportWorkflowSkillService.SUPPORTED_SKILL_CODE,
                strict=False,
            )
            if skill:
                return skill

        if ContractDataSkillService.should_route(user_message, attachment_paths):
            skill = await cls._load_enabled_skill(
                query_db,
                ContractDataSkillService.SUPPORTED_SKILL_CODE,
                strict=False,
            )
            if skill:
                return skill

        if RiskWarningSkillService.should_route(user_message, attachment_paths):
            skill = await cls._load_enabled_skill(
                query_db,
                RiskWarningSkillService.SUPPORTED_SKILL_CODE,
                strict=False,
            )
            if skill:
                return skill

        db_skill = await cls._load_enabled_skill(
            query_db,
            EntityActionRuntimeService.SUPPORTED_SKILL_CODE,
            strict=False,
        )
        if not db_skill:
            return None

        allowed_tables = set(EntityActionRuntimeService.parse_allowed_tables(db_skill.allowed_tables))
        message = (user_message or '').strip()
        if not message or not allowed_tables:
            return None

        if not any(
            (
                cls._looks_like_query_intent(message),
                cls._looks_like_create_intent(message),
                cls._looks_like_update_intent(message),
                cls._looks_like_delete_intent(message),
            )
        ):
            return None

        table_name = cls._match_entity_table(message, allowed_tables)
        if not table_name:
            return None

        return db_skill

    @classmethod
    async def _get_history_messages(
        cls,
        query_db: AsyncSession,
        session_id: str,
        add_history: bool,
        num_history: int,
    ) -> list[dict[str, Any]]:
        if not add_history:
            return []

        messages = await AiChatRuntimeDao.list_messages_by_session_id(query_db, session_id)
        serializable_messages = [
            {
                'role': item.role,
                'content': cls._merge_user_message_with_attachments(
                    item.content,
                    item.metrics.get('attachment_context') if item.role == 'user' and isinstance(item.metrics, dict) else None,
                ),
                'images': item.images,
            }
            for item in messages
            if item.role in {'user', 'assistant'}
        ]
        if not serializable_messages:
            return []

        return serializable_messages[-(num_history * 2) :]

    @classmethod
    async def _ensure_session(
        cls,
        query_db: AsyncSession,
        session_id: str,
        user_id: int,
        model_config: AiModelModel,
        temperature: float | None,
        session_title: str,
        run_id: str,
        skill: AiSkillModel | None,
        is_reasoning: bool,
    ) -> None:
        session = await AiChatRuntimeDao.get_session_by_id(query_db, session_id)
        session_updates = {
            'session_title': session_title if not session or not session.session_title else session.session_title,
            'agent_id': cls.AGENT_ID,
            'model_id': model_config.model_id,
            'model_code': model_config.model_code,
            'model_name': model_config.model_name,
            'provider': model_config.provider,
            'temperature': temperature,
            'last_run_id': run_id,
            'session_state': cls._build_session_state('running', run_id, model_config, is_reasoning, None, skill),
            'updated_at': datetime.now(),
        }
        if session:
            await AiChatRuntimeDao.update_session(query_db, session_id, session_updates)
            return

        await AiChatRuntimeDao.add_session(
            query_db,
            AiChatSession(
                session_id=session_id,
                user_id=user_id,
                session_title=session_title,
                agent_id=cls.AGENT_ID,
                model_id=model_config.model_id,
                model_code=model_config.model_code,
                model_name=model_config.model_name,
                provider=model_config.provider,
                temperature=temperature,
                last_run_id=run_id,
                session_state=cls._build_session_state('running', run_id, model_config, is_reasoning, None, skill),
                created_at=datetime.now(),
                updated_at=datetime.now(),
            ),
        )

    @classmethod
    async def _add_message(
        cls,
        query_db: AsyncSession,
        session_id: str,
        user_id: int,
        role: str,
        content: str,
        images: list[str] | None,
        reasoning_content: str | None,
        metrics: dict[str, Any] | None,
        model_config: AiModelModel,
        run_id: str | None,
        created_at: datetime | None = None,
    ) -> None:
        message_count = await AiChatRuntimeDao.get_message_count_by_session_id(query_db, session_id)
        await AiChatRuntimeDao.add_message(
            query_db,
            AiChatMessage(
                message_id=str(uuid.uuid4()),
                session_id=session_id,
                user_id=user_id,
                run_id=run_id,
                role=role,
                content=content,
                images=images,
                reasoning_content=reasoning_content,
                metrics=SnakeCaseUtil.transform_result(metrics) if metrics else None,
                model_id=model_config.model_id,
                model_code=model_config.model_code,
                provider=model_config.provider,
                created_at=created_at or datetime.now(),
                sequence_no=message_count + 1,
            ),
        )

    @classmethod
    def _build_session_state(
        cls,
        status: str,
        run_id: str,
        model_config: AiModelModel,
        is_reasoning: bool,
        error: str | None = None,
        skill: AiSkillModel | None = None,
    ) -> dict[str, Any]:
        state = {
            'last_run_status': status,
            'last_run_id': run_id,
            'provider': model_config.provider,
            'model_code': model_config.model_code,
            'is_reasoning': is_reasoning,
        }
        if skill and skill.skill_code:
            state['skill_code'] = skill.skill_code
            state['skill_name'] = skill.skill_name
        if error:
            state['last_error'] = error
        return state

    @classmethod
    def _build_session_metrics(cls, metrics: dict[str, Any] | None, duration: float) -> dict[str, Any]:
        session_metrics = SnakeCaseUtil.transform_result(metrics or {})
        session_metrics['duration'] = duration
        return session_metrics

    @classmethod
    def _format_execution_trace(cls, message: str) -> str:
        text = (message or '').strip()
        return f'{text}\n' if text else ''

    @classmethod
    def _tool_display_name(cls, tool: Any) -> str:
        return str(getattr(tool, 'name', None) or getattr(tool, '__name__', None) or tool.__class__.__name__)

    @classmethod
    def _format_loaded_tools_trace(cls, tools: list[Any]) -> str:
        tool_names = [cls._tool_display_name(item) for item in tools if item]
        if not tool_names:
            return ''
        return cls._format_execution_trace(f'已加载工具：{" / ".join(tool_names)}')

    @classmethod
    def _extract_event_tool_name(cls, event: dict[str, Any]) -> str:
        return str(event.get('name') or event.get('metadata', {}).get('name') or 'unknown_tool')

    @classmethod
    def _extract_tool_output_payload(cls, output: Any) -> Any:
        if output is None:
            return None
        content = getattr(output, 'content', None)
        if content is not None:
            output = content
        if isinstance(output, str):
            text = output.strip()
            if not text:
                return ''
            try:
                return json.loads(text)
            except json.JSONDecodeError:
                return text
        return output

    @classmethod
    def _format_business_object_summary(cls, item: dict[str, Any] | None) -> str:
        if not isinstance(item, dict):
            return ''
        object_type = item.get('type') or ''
        object_no = item.get('no') or item.get('code') or item.get('id') or ''
        if object_type and object_no:
            return f'{object_type} {object_no}'
        return str(object_no or object_type or '')

    @classmethod
    def _format_risk_result_summary(cls, payload: dict[str, Any]) -> str | None:
        risk = payload.get('risk')
        if not isinstance(risk, dict):
            return None
        parts = []
        level = risk.get('level')
        domain = risk.get('mainBlockingDomain') or risk.get('main_blocking_domain')
        point = risk.get('mainBlockingPoint') or risk.get('main_blocking_point')
        blocking = risk.get('blocking')
        if level:
            parts.append(f'风险等级 {level}')
        if blocking is not None:
            parts.append('存在阻塞' if blocking else '未发现阻塞')
        if domain:
            parts.append(f'阻塞域 {domain}')
        if point:
            parts.append(f'阻塞点 {point}')
        return '，'.join(parts) if parts else None

    @classmethod
    def _format_context_summary(cls, payload: dict[str, Any]) -> str | None:
        context = payload.get('context') if isinstance(payload.get('context'), dict) else payload
        if not isinstance(context, dict):
            return None
        objects = []
        for key in ('workOrder', 'part', 'mold', 'project', 'contract'):
            summary = cls._format_business_object_summary(context.get(key))
            if summary:
                objects.append(summary)
        if not objects:
            return None
        return '已解析业务对象：' + ' / '.join(objects)

    @classmethod
    def _format_domain_findings_summary(cls, payload: dict[str, Any]) -> str | None:
        findings = payload.get('findings')
        if not isinstance(findings, list) or not findings:
            return None
        summaries = []
        for item in findings[:3]:
            if not isinstance(item, dict):
                continue
            domain = item.get('domain')
            point = item.get('blockingPoint') or item.get('blocking_point')
            blocking = item.get('blocking')
            level = item.get('level')
            fragment = ' / '.join(str(value) for value in [domain, level, point] if value)
            if fragment:
                summaries.append(f'{fragment} / {"阻塞" if blocking else "非阻塞"}')
        if not summaries:
            return None
        suffix = ' 等' if len(findings) > 3 else ''
        return '诊断结果：' + '；'.join(summaries) + suffix

    @classmethod
    def _format_tool_feedback_trace(cls, tool_name: str, output: Any) -> str:
        payload = cls._extract_tool_output_payload(output)
        summary = None
        if isinstance(payload, dict):
            summary = (
                cls._format_risk_result_summary(payload)
                or cls._format_domain_findings_summary(payload)
                or cls._format_context_summary(payload)
            )
        elif isinstance(payload, str):
            summary = payload.replace('\n', ' ').strip()
            if len(summary) > 120:
                summary = summary[:120] + '...'

        if not summary:
            summary = '工具已返回结果，正在继续分析。'
        return cls._format_execution_trace(f'工具反馈：{tool_name}，{summary}')

    @classmethod
    def _format_tool_error_trace(cls, tool_name: str, error: Any) -> str:
        text = str(error or '').replace('\n', ' ').strip()
        if len(text) > 120:
            text = text[:120] + '...'
        return cls._format_execution_trace(f'工具异常：{tool_name}，{text or "调用失败"}')

    @classmethod
    def _split_tagged_reasoning(
        cls,
        text: str,
        inside_reasoning: bool,
        flush_all: bool = False,
    ) -> tuple[str, str, str, bool]:
        if not text:
            return '', '', '', inside_reasoning

        max_tag_len = max(len(cls._THINK_OPEN_TAG), len(cls._THINK_CLOSE_TAG))
        process_until = len(text) if flush_all else max(0, len(text) - max_tag_len + 1)
        segment = text[:process_until]
        remainder = text[process_until:]

        content_parts: list[str] = []
        reasoning_parts: list[str] = []
        cursor = 0

        while cursor < len(segment):
            if inside_reasoning:
                close_index = segment.find(cls._THINK_CLOSE_TAG, cursor)
                if close_index == -1:
                    reasoning_parts.append(segment[cursor:])
                    cursor = len(segment)
                else:
                    reasoning_parts.append(segment[cursor:close_index])
                    cursor = close_index + len(cls._THINK_CLOSE_TAG)
                    inside_reasoning = False
            else:
                open_index = segment.find(cls._THINK_OPEN_TAG, cursor)
                if open_index == -1:
                    content_parts.append(segment[cursor:])
                    cursor = len(segment)
                else:
                    content_parts.append(segment[cursor:open_index])
                    cursor = open_index + len(cls._THINK_OPEN_TAG)
                    inside_reasoning = True

        return ''.join(content_parts), ''.join(reasoning_parts), remainder, inside_reasoning

    @classmethod
    def _build_session_title_from_messages(cls, messages: list[AiChatMessage]) -> str:
        for item in messages:
            if item.role == 'user' and (item.content or '').strip():
                return cls._build_session_title(item.content)

        for item in messages:
            if (item.content or '').strip():
                return cls._build_session_title(item.content)

        return cls._build_session_title(None)

    @classmethod
    async def _refresh_session_after_message_delete(
        cls, query_db: AsyncSession, session_id: str
    ) -> bool:
        remaining_messages = await AiChatRuntimeDao.list_messages_by_session_id(query_db, session_id)
        if not remaining_messages:
            await AiChatRuntimeDao.delete_session(query_db, session_id)
            return False

        for sequence_no, item in enumerate(remaining_messages, start=1):
            if item.sequence_no != sequence_no:
                await AiChatRuntimeDao.update_message(query_db, item.message_pk, {'sequence_no': sequence_no})

        await AiChatRuntimeDao.update_session(
            query_db,
            session_id,
            {
                'session_title': cls._build_session_title_from_messages(remaining_messages),
                'updated_at': datetime.now(),
            },
        )
        return True

    @classmethod
    async def _build_fallback_ui_actions(
        cls,
        query_db: AsyncSession,
        skill: AiSkillModel | None,
        session_id: str | None,
        user_message: str,
        attachment_paths: list[str] | None = None,
    ) -> list[dict[str, Any]]:
        message = (user_message or '').strip()
        if not message:
            return []

        if cls._supports_entity_runtime_skill(skill) and cls._looks_like_update_intent(message):
            update_action = await cls._build_update_followup_action(query_db, skill, session_id, message)
            if update_action:
                return [update_action]

        if ContractImportWorkflowSkillService.supports_skill(skill):
            return ContractImportWorkflowSkillService.build_fallback_ui_actions(user_message, attachment_paths)

        if ContractDataSkillService.supports_skill(skill):
            return ContractDataSkillService.build_fallback_ui_actions(user_message, attachment_paths)

        if not cls._supports_entity_runtime_skill(skill):
            return []

        allowed_tables = set(EntityActionRuntimeService.parse_allowed_tables(skill.allowed_tables))
        if not allowed_tables:
            return []

        table_name = cls._match_entity_table(message, allowed_tables)
        if table_name and cls._looks_like_create_intent(message):
            return [EntityActionRuntimeService.build_create_action(table_name, {})]

        delete_action = await cls._build_delete_followup_action(
            query_db, skill, session_id, message, allowed_tables
        )
        if delete_action:
            return [delete_action]

        if not cls._looks_like_query_intent(message) or not table_name:
            return []

        limit = cls._extract_query_limit(message)
        return [EntityActionRuntimeService.build_query_action(table_name, [], {}, limit, None)]

    @classmethod
    def _enhance_ui_actions(
        cls, skill: AiSkillModel | None, user_message: str, ui_actions: list[dict[str, Any]] | None
    ) -> list[dict[str, Any]]:
        if not cls._supports_entity_runtime_skill(skill) or not ui_actions:
            return ui_actions or []

        message = (user_message or '').strip()
        if not cls._looks_like_update_intent(message):
            return ui_actions

        has_update_action = any(
            (
                item.get('type') == 'entity_update_preview'
                or item.get('actionKind') == 'update'
                or item.get('action_kind') == 'update'
            )
            for item in ui_actions
            if isinstance(item, dict)
        )
        if has_update_action:
            return ui_actions

        for item in ui_actions:
            if not isinstance(item, dict):
                continue
            if item.get('type') != 'entity_query_result' and item.get('actionKind') != 'query':
                continue
            update_action = EntityActionRuntimeService.build_update_action_from_query_action(item)
            if update_action:
                return [update_action, *ui_actions]

        return ui_actions

    @classmethod
    def _looks_like_query_intent(cls, message: str) -> bool:
        query_tokens = ('查看', '查询', '查找', '列出', '显示', '看下', '查下')
        write_tokens = ('新增', '创建', '录入', '添加', '修改', '更新', '删除')
        return any(token in message for token in query_tokens) and not any(token in message for token in write_tokens)

    @classmethod
    def _looks_like_create_intent(cls, message: str) -> bool:
        create_tokens = ('新增', '创建', '录入', '添加', '增加')
        return any(token in message for token in create_tokens)

    @classmethod
    def _looks_like_delete_intent(cls, message: str) -> bool:
        delete_tokens = ('删除', '删掉', '移除', '去掉')
        return any(token in message for token in delete_tokens)

    @classmethod
    def _looks_like_update_intent(cls, message: str) -> bool:
        update_tokens = ('修改', '更新', '编辑', '改一下', '改成', '改为')
        return any(token in message for token in update_tokens)

    @classmethod
    def _supports_entity_runtime_skill(cls, skill: AiSkillModel | None) -> bool:
        return bool(
            skill
            and (
                skill.skill_code == EntityActionRuntimeService.SUPPORTED_SKILL_CODE
                or ContractDataSkillService.supports_skill(skill)
            )
        )

    @classmethod
    def _match_entity_table(cls, message: str, allowed_tables: set[str]) -> str | None:
        for table_name in allowed_tables:
            entity_meta = EntityActionRuntimeService.find_entity_meta(table_name) or {}
            entity_title = str(entity_meta.get('entity_title') or '')
            if entity_title and entity_title in message:
                return table_name
            if table_name in message:
                return table_name
        return None

    @classmethod
    def _extract_query_limit(cls, message: str) -> int:
        matched = re.search(r'前\s*(\d+)\s*条', message)
        if matched:
            return max(1, min(int(matched.group(1)), 100))
        if any(token in message for token in ('å…¨éƒ¨', 'æ‰€æœ‰', 'å…¨é‡')):
            return 100
        return 10

    @classmethod
    def _extract_query_limit(cls, message: str) -> int:
        matched = re.search(r'前\s*(\d+)\s*条', message)
        if matched:
            return max(1, min(int(matched.group(1)), 100))
        if any(token in message for token in ('全部', '所有', '全量')):
            return 100
        return 10

    @classmethod
    def _extract_identifier_value(cls, message: str) -> str:
        text = (message or '').strip()
        if not text:
            return ''

        explicit_match = re.search(
            r'(?:合同编号|合同ID|contract_no|contractNo|contract_id|contractId|id)\s*[：:]\s*([A-Za-z0-9_-]+)',
            text,
            re.IGNORECASE,
        )
        if explicit_match:
            return explicit_match.group(1).strip()

        if re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]*', text):
            return text

        trailing_match = re.search(r'([A-Za-z0-9][A-Za-z0-9_-]{3,})', text)
        return trailing_match.group(1).strip() if trailing_match else ''

    @classmethod
    def _resolve_delete_filter_key(cls, table_name: str, message: str, identifier: str) -> str:
        entity_meta = EntityActionRuntimeService.find_entity_meta(table_name) or {}
        primary_key = entity_meta.get('primary_key') or 'id'
        identifier_columns = entity_meta.get('identifier_columns', [])
        normalized_message = (message or '').lower()
        if any(token in normalized_message for token in ('contract_no', 'contractno', '合同编号')):
            return identifier_columns[0] if identifier_columns else primary_key
        if any(token in normalized_message for token in ('contract_id', 'contractid', '合同id', ' id', 'id：', 'id:')):
            return primary_key
        if identifier.isdigit():
            return primary_key
        return identifier_columns[0] if identifier_columns else primary_key

    @classmethod
    async def _build_delete_followup_action(
        cls,
        query_db: AsyncSession,
        skill: AiSkillModel | None,
        session_id: str | None,
        user_message: str,
        allowed_tables: set[str],
    ) -> dict[str, Any] | None:
        if not session_id or not skill or skill.skill_code != 'db_assistant':
            return None

        identifier = cls._extract_identifier_value(user_message)
        if not identifier:
            return None

        messages = await AiChatRuntimeDao.list_messages_by_session_id(query_db, session_id)
        if not messages:
            return None

        recent_messages = messages[-8:]
        recent_text = '\n'.join(
            str(item.content or '') for item in recent_messages[:-1] if getattr(item, 'content', None)
        )
        if not cls._looks_like_delete_intent(recent_text):
            return None

        table_name = cls._match_entity_table(recent_text, allowed_tables) or cls._match_entity_table(user_message, allowed_tables)
        if not table_name:
            return None

        filter_key = cls._resolve_delete_filter_key(table_name, user_message, identifier)
        filters = EntityActionRuntimeService.validate_payload_dict({filter_key: identifier}, 'filters', table_name)
        matched_count = await EntityActionRuntimeService.count_rows(query_db, table_name, filters)
        preview_rows = await EntityActionRuntimeService.preview_rows(query_db, table_name, filters)
        return EntityActionRuntimeService.build_delete_action(table_name, filters, matched_count, preview_rows)

    @classmethod
    async def _build_update_followup_action(
        cls,
        query_db: AsyncSession,
        skill: AiSkillModel | None,
        session_id: str | None,
        user_message: str,
    ) -> dict[str, Any] | None:
        if not session_id or not skill or not cls._supports_entity_runtime_skill(skill):
            return None

        allowed_tables = set(EntityActionRuntimeService.parse_allowed_tables(skill.allowed_tables))
        if not allowed_tables:
            return None

        messages = await AiChatRuntimeDao.list_messages_by_session_id(query_db, session_id)
        if not messages:
            return None

        for message in reversed(messages[-8:]):
            metrics = getattr(message, 'metrics', None)
            if not isinstance(metrics, dict):
                continue

            raw_ui_actions = cls._read_metric_list(metrics, 'ui_actions', 'uiActions')
            if not isinstance(raw_ui_actions, list):
                continue

            for item in raw_ui_actions:
                if not isinstance(item, dict):
                    continue
                table_name = str(item.get('table_name') or item.get('tableName') or '').strip()
                if not table_name or table_name not in allowed_tables:
                    continue
                if item.get('action_kind') not in (None, 'query') and item.get('actionKind') not in (None, 'query'):
                    continue
                update_action = EntityActionRuntimeService.build_update_action_from_query_action(item)
                if update_action:
                    return update_action

        return None

    @classmethod
    def _read_metric_list(cls, metrics: dict[str, Any] | None, *keys: str) -> list[dict[str, Any]] | None:
        if not isinstance(metrics, dict):
            return None
        for key in keys:
            value = metrics.get(key)
            if isinstance(value, list):
                return value
        return None

    @classmethod
    def _read_metric_object(cls, metrics: dict[str, Any] | None, *keys: str) -> dict[str, Any] | None:
        if not isinstance(metrics, dict):
            return None
        for key in keys:
            value = metrics.get(key)
            if isinstance(value, dict):
                return value
        return None

    @classmethod
    async def _persist_completion(
        cls,
        query_db: AsyncSession,
        session_id: str,
        user_id: int,
        model_config: AiModelModel,
        run_id: str,
        full_response: str,
        full_reasoning: str,
        metrics: dict[str, Any] | None,
        duration: float,
        is_reasoning: bool,
        status: str,
        error: str | None = None,
        skill: AiSkillModel | None = None,
        ui_actions: list[dict[str, Any]] | None = None,
        interaction: dict[str, Any] | None = None,
    ) -> None:
        persisted_metrics = dict(metrics or {})
        if ui_actions:
            persisted_metrics['uiActions'] = ui_actions
        if interaction:
            persisted_metrics['interaction'] = interaction

        if full_response or full_reasoning:
            await cls._add_message(
                query_db=query_db,
                session_id=session_id,
                user_id=user_id,
                role='assistant',
                content=full_response,
                images=None,
                reasoning_content=full_reasoning or None,
                metrics={**persisted_metrics, 'duration': duration},
                model_config=model_config,
                run_id=run_id,
            )

        await AiChatRuntimeDao.update_session(
            query_db,
            session_id,
            {
                'session_state': cls._build_session_state(status, run_id, model_config, is_reasoning, error, skill),
                'session_metrics': cls._build_session_metrics(metrics, duration),
                'updated_at': datetime.now(),
            },
        )
        await query_db.commit()

    @classmethod
    async def chat_services(
        cls, query_db: AsyncSession, chat_req: AiChatRequestModel, user_id: int, user_name: str = 'AI助手'
    ) -> AsyncGenerator[str, None]:
        ai_model = await AiModelDao.get_ai_model_detail_by_id(query_db, chat_req.model_id)
        if not ai_model:
            raise ServiceException(message='模型不存在')
        model_config = AiModelModel(**CamelCaseUtil.transform_result(ai_model))

        user_config = await cls.ai_chat_config_detail_services(query_db, user_id)
        session_id = chat_req.session_id or str(uuid.uuid4())
        run_id = str(uuid.uuid4())
        cancel_event = asyncio.Event()
        cls._RUN_CANCEL_EVENTS[run_id] = cancel_event

        selected_skill, effective_message = await cls._resolve_skill_selection(query_db, chat_req)
        temperature = cls._resolve_temperature(user_config, model_config)
        is_reasoning = cls._resolve_is_reasoning(chat_req, model_config)
        add_history, num_history = cls._resolve_history_config(user_config)
        attachment_paths = [cls._resolve_input_attachment_path(item) for item in (chat_req.attachment_paths or []) if item]
        attachment_records = cls._build_attachment_records(attachment_paths)
        attachment_context = (
            await asyncio.to_thread(cls._build_attachment_context, attachment_paths) if attachment_paths else ''
        )
        conversation_attachment_context = attachment_context
        if attachment_paths and ContractImportWorkflowSkillService.supports_skill(selected_skill):
            conversation_attachment_context = cls._build_attachment_summary_context(attachment_paths)
        effective_conversation_message = cls._merge_user_message_with_attachments(
            effective_message, conversation_attachment_context
        )
        session_title = cls._build_session_title(
            effective_message or (f'Attachment: {attachment_records[0]["name"]}' if attachment_records else '')
        )
        if chat_req.images and not cls._model_supports_images(model_config):
            raise ServiceException(message=cls._build_multimodal_model_message(model_config))

        history_messages = await cls._get_history_messages(query_db, session_id, add_history, num_history)
        await cls._ensure_session(
            query_db,
            session_id,
            user_id,
            model_config,
            temperature,
            session_title,
            run_id,
            selected_skill,
            is_reasoning,
        )
        await cls._add_message(
            query_db=query_db,
            session_id=session_id,
            user_id=user_id,
            role='user',
            content=chat_req.message,
            images=chat_req.images,
            reasoning_content=None,
            metrics={
                'attachment_context': attachment_context or None,
                'attachments': attachment_records or None,
            }
            if attachment_paths
            else None,
            model_config=model_config,
            run_id=run_id,
        )
        await query_db.commit()

        full_response = ''
        full_reasoning = ''
        final_metrics: dict[str, Any] | None = None
        final_message = None
        error_message: str | None = None
        status = 'completed'
        started_at = time.perf_counter()
        ui_actions: list[dict[str, Any]] = []
        interaction: dict[str, Any] | None = None
        tagged_reasoning_buffer = ''
        inside_tagged_reasoning = False
        query_db.info['ai_ui_actions'] = []

        try:
            yield json.dumps({'session_id': session_id, 'type': 'meta'}) + '\n'
            yield json.dumps({'run_id': run_id, 'type': 'run_info'}) + '\n'
            if selected_skill:
                skill_trace = cls._format_execution_trace(
                    f'已识别技能：{selected_skill.skill_name or selected_skill.skill_code}'
                )
                full_reasoning += skill_trace
                yield json.dumps({'content': skill_trace, 'type': 'reasoning'}) + '\n'

            if cls._should_auto_execute_contract_import(selected_skill, attachment_paths):
                progress_queue: asyncio.Queue[str] = asyncio.Queue()
                event_loop = asyncio.get_running_loop()

                def on_progress(message: str) -> None:
                    formatted_message = cls._format_contract_import_progress(message)
                    if not formatted_message:
                        return
                    event_loop.call_soon_threadsafe(progress_queue.put_nowait, formatted_message)

                workflow_task = asyncio.create_task(
                    cls._execute_contract_import_workflow(
                        query_db=query_db,
                        attachment_paths=attachment_paths,
                        user_id=user_id,
                        current_user_name=user_name,
                        progress_callback=on_progress,
                    )
                )

                while not workflow_task.done() or not progress_queue.empty():
                    try:
                        progress_message = await asyncio.wait_for(progress_queue.get(), timeout=0.2)
                    except asyncio.TimeoutError:
                        continue
                    full_reasoning += progress_message
                    yield json.dumps({'content': progress_message, 'type': 'reasoning'}) + '\n'

                workflow_response, ui_actions = await workflow_task
                full_response += workflow_response
                if workflow_response:
                    yield json.dumps({'content': workflow_response, 'type': 'content'}) + '\n'
                if ui_actions:
                    yield json.dumps({'uiActions': ui_actions, 'type': 'ui_actions'}) + '\n'
                duration = time.perf_counter() - started_at
                final_metrics = {'duration': duration}
                yield json.dumps({'metrics': final_metrics, 'type': 'metrics'}) + '\n'
                return

            chat_model = LangGraphUtil.build_chat_model(
                model_config,
                temperature,
                reasoning=is_reasoning if (model_config.provider or '') == 'Ollama' else None,
            )
            skill_prompt = None
            tools: list[Any] = []
            if selected_skill:
                if EntityActionRuntimeService.SUPPORTED_SKILL_CODE == selected_skill.skill_code:
                    tools = EntityActionRuntimeService.build_tools(query_db, selected_skill)
                    if not tools:
                        raise ServiceException(message=f'技能[{selected_skill.skill_code}]暂未实现运行时工具')
                    skill_prompt = EntityActionRuntimeService.build_skill_prompt(selected_skill)
                elif ContractDataSkillService.supports_skill(selected_skill):
                    tools = ContractDataSkillService.build_tools(query_db, selected_skill)
                    if not tools:
                        raise ServiceException(message=f'技能[{selected_skill.skill_code}]暂未实现运行时工具')
                    skill_prompt = ContractDataSkillService.build_skill_prompt(selected_skill)
                elif RiskWarningSkillService.supports_skill(selected_skill):
                    tools = RiskWarningSkillService.build_tools(query_db, selected_skill)
                    if not tools:
                        raise ServiceException(message=f'技能[{selected_skill.skill_code}]暂未实现运行时工具')
                    skill_prompt = RiskWarningSkillService.build_skill_prompt(selected_skill)
                elif ContractImportWorkflowSkillService.supports_skill(selected_skill):
                    tools = ContractImportWorkflowSkillService.build_tools(selected_skill)
                    skill_prompt = ContractImportWorkflowSkillService.build_skill_prompt(selected_skill)
                else:
                    raise ServiceException(message=f'技能[{selected_skill.skill_code}]暂未实现运行时工具')
                tools = await AiSkillService.filter_enabled_tools(query_db, selected_skill, tools)

            loaded_tools_trace = cls._format_loaded_tools_trace(tools)
            if loaded_tools_trace:
                full_reasoning += loaded_tools_trace
                yield json.dumps({'content': loaded_tools_trace, 'type': 'reasoning'}) + '\n'

            graph = (
                LangGraphUtil.build_tool_agent_graph(chat_model, tools)
                if tools
                else LangGraphUtil.build_single_agent_graph(chat_model)
            )
            local_image_paths = cls._convert_images_to_local_paths(chat_req.images)
            conversation_messages = LangGraphUtil.build_conversation_messages(
                system_prompt=cls._merge_system_prompt(user_config.system_prompt, skill_prompt),
                history_messages=history_messages,
                user_message=effective_conversation_message,
                images=local_image_paths,
            )

            completed_tool_calls = 0
            final_generation_trace_sent = False
            async for event in graph.astream_events({'messages': conversation_messages}, version='v2'):
                if cancel_event.is_set():
                    status = 'cancelled'
                    break

                if event.get('event') == 'on_tool_start':
                    tool_name = cls._extract_event_tool_name(event)
                    trace_message = cls._format_execution_trace(f'正在调用工具：{tool_name}')
                    full_reasoning += trace_message
                    yield json.dumps({'content': trace_message, 'type': 'reasoning'}) + '\n'

                if event.get('event') == 'on_tool_end':
                    tool_name = cls._extract_event_tool_name(event)
                    completed_tool_calls += 1
                    event_data = event.get('data', {}) or {}
                    if event_data.get('error'):
                        trace_message = cls._format_tool_error_trace(tool_name, event_data.get('error'))
                    else:
                        trace_message = cls._format_tool_feedback_trace(
                            tool_name,
                            event_data.get('output'),
                        )
                    full_reasoning += trace_message
                    yield json.dumps({'content': trace_message, 'type': 'reasoning'}) + '\n'

                if event.get('event') == 'on_chat_model_stream':
                    if completed_tool_calls > 0 and not final_generation_trace_sent:
                        final_generation_trace = cls._format_execution_trace('正在生成最终分析结论...')
                        full_reasoning += final_generation_trace
                        yield json.dumps({'content': final_generation_trace, 'type': 'reasoning'}) + '\n'
                        final_generation_trace_sent = True

                    chunk = event.get('data', {}).get('chunk')
                    reasoning_delta = LangGraphUtil.extract_chunk_reasoning(chunk)
                    if reasoning_delta and is_reasoning:
                        full_reasoning += reasoning_delta
                        yield json.dumps({'content': reasoning_delta, 'type': 'reasoning'}) + '\n'

                    content_delta = LangGraphUtil.extract_chunk_content(chunk)
                    if content_delta:
                        visible_delta, tagged_reasoning_delta, tagged_reasoning_buffer, inside_tagged_reasoning = (
                            cls._split_tagged_reasoning(
                                tagged_reasoning_buffer + content_delta,
                                inside_tagged_reasoning,
                            )
                        )
                        if tagged_reasoning_delta and is_reasoning:
                            full_reasoning += tagged_reasoning_delta
                            yield json.dumps({'content': tagged_reasoning_delta, 'type': 'reasoning'}) + '\n'

                        if visible_delta:
                            full_response += visible_delta
                            yield json.dumps({'content': visible_delta, 'type': 'content'}) + '\n'

                if event.get('event') == 'on_chat_model_end':
                    final_message = LangGraphUtil.extract_output_message(event.get('data', {}).get('output'))
                    final_metrics = LangGraphUtil.extract_usage_metrics(final_message)

            remaining_content, remaining_reasoning, _, inside_tagged_reasoning = cls._split_tagged_reasoning(
                tagged_reasoning_buffer,
                inside_tagged_reasoning,
                flush_all=True,
            )
            if remaining_reasoning and is_reasoning:
                full_reasoning += remaining_reasoning
                yield json.dumps({'content': remaining_reasoning, 'type': 'reasoning'}) + '\n'
            if remaining_content:
                full_response += remaining_content
                yield json.dumps({'content': remaining_content, 'type': 'content'}) + '\n'

            ui_actions = query_db.info.pop('ai_ui_actions', []) or []
            ui_actions = cls._enhance_ui_actions(selected_skill, effective_message, ui_actions)
            if not ui_actions:
                ui_actions = await cls._build_fallback_ui_actions(
                    query_db,
                    selected_skill,
                    session_id,
                    effective_message,
                    [str(item) for item in attachment_paths],
                )
            ui_actions = cls._enhance_ui_actions(selected_skill, effective_message, ui_actions)
            interaction = InteractionBuilder.build_from_ui_actions(ui_actions)
            if interaction:
                yield json.dumps({'interaction': interaction, 'type': 'interaction'}) + '\n'
            if ui_actions:
                yield json.dumps({'uiActions': ui_actions, 'type': 'ui_actions'}) + '\n'

            if not full_response and final_message is not None:
                raw_final_content = LangGraphUtil.extract_message_content(final_message)
                visible_content, tagged_reasoning, _, _ = cls._split_tagged_reasoning(
                    raw_final_content,
                    False,
                    flush_all=True,
                )
                full_response = visible_content
                if tagged_reasoning and is_reasoning and not full_reasoning:
                    full_reasoning = tagged_reasoning
            if not final_metrics and final_message is not None:
                final_metrics = LangGraphUtil.extract_usage_metrics(final_message)

            duration = time.perf_counter() - started_at
            metrics_payload = {**(final_metrics or {}), 'duration': duration}
            if ui_actions:
                metrics_payload['uiActions'] = ui_actions
            if interaction:
                metrics_payload['interaction'] = interaction
            yield json.dumps({'metrics': metrics_payload, 'type': 'metrics'}) + '\n'
        except Exception as exc:
            status = 'failed'
            error_message = str(exc)
            yield json.dumps({'error': error_message, 'type': 'error'}) + '\n'
        finally:
            duration = time.perf_counter() - started_at
            await cls._persist_completion(
                query_db=query_db,
                session_id=session_id,
                user_id=user_id,
                model_config=model_config,
                run_id=run_id,
                full_response=full_response,
                full_reasoning=full_reasoning,
                metrics=final_metrics,
                duration=duration,
                is_reasoning=is_reasoning,
                status=status,
                error=error_message,
                skill=selected_skill,
                ui_actions=ui_actions,
                interaction=interaction,
            )
            cls._RUN_CANCEL_EVENTS.pop(run_id, None)

    @classmethod
    async def ai_chat_config_detail_services(cls, query_db: AsyncSession, user_id: int) -> AiChatConfigModel:
        chat_config = await AiChatConfigDao.get_chat_config_detail_by_user_id(query_db, user_id)
        return AiChatConfigModel(**CamelCaseUtil.transform_result(chat_config)) if chat_config else AiChatConfigModel()

    @classmethod
    async def save_ai_chat_config_services(
        cls, query_db: AsyncSession, user_id: int, page_object: AiChatConfigModel
    ) -> CrudResponseModel:
        chat_config = await AiChatConfigDao.get_chat_config_detail_by_user_id(query_db, user_id)
        if page_object.user_id is None:
            page_object.user_id = user_id

        try:
            if chat_config:
                if chat_config.chat_config_id != page_object.chat_config_id:
                    raise ServiceException(message='聊天配置数据不匹配')
                page_object.update_time = datetime.now()
                await AiChatConfigDao.edit_chat_config_dao(query_db, page_object.model_dump(exclude_unset=True))
            else:
                page_object.create_time = datetime.now()
                await AiChatConfigDao.add_chat_config_dao(query_db, page_object)
            await query_db.commit()
        except Exception:
            await query_db.rollback()
            raise

        return CrudResponseModel(is_success=True, message='保存成功')

    @classmethod
    async def get_chat_session_list_services(
        cls, query_db: AsyncSession, user_id: int
    ) -> list[AiChatSessionBaseModel]:
        sessions = await AiChatRuntimeDao.list_sessions_by_user_id(query_db, user_id)
        return [
            AiChatSessionBaseModel(
                sessionId=item.session_id,
                sessionTitle=item.session_title,
                userId=str(item.user_id),
                createdAt=item.created_at,
                updatedAt=item.updated_at,
            )
            for item in sessions
        ]

    @classmethod
    async def delete_chat_session_services(cls, query_db: AsyncSession, session_id: str) -> CrudResponseModel:
        session = await AiChatRuntimeDao.get_session_by_id(query_db, session_id)
        if not session:
            raise ServiceException(message='会话不存在')

        await AiChatRuntimeDao.delete_session(query_db, session_id)
        await query_db.commit()
        return CrudResponseModel(is_success=True, message='删除成功')

    """
    @classmethod
    async def delete_chat_message_services(
        cls, query_db: AsyncSession, session_id: str, message_id: str
    ) -> CrudResponseModel:
        session = await AiChatRuntimeDao.get_session_by_id(query_db, session_id)
        if not session:
            raise ServiceException(message='æµ¼æ°³ç˜½æ¶“å¶…ç“¨é¦?)

        message = await AiChatRuntimeDao.get_message_by_id(query_db, message_id)
        if not message or message.session_id != session_id:
            raise ServiceException(message='å¨‘å Ÿä¼…æ¶“å¶…ç“¨é¦?)

        delete_message_ids = [message.message_id]
        if message.run_id:
            turn_messages = await AiChatRuntimeDao.list_messages_by_run_id(query_db, session_id, message.run_id)
            if turn_messages:
                delete_message_ids = [item.message_id for item in turn_messages]

        try:
            await AiChatRuntimeDao.delete_messages_by_ids(query_db, session_id, delete_message_ids)
            await cls._refresh_session_after_message_delete(query_db, session_id)
            await query_db.commit()
        except Exception:
            await query_db.rollback()
            raise

        return CrudResponseModel(is_success=True, message='é’çŠ»æ«ŽéŽ´æ„¬å§›')

    """

    @classmethod
    async def delete_chat_message_services(
        cls, query_db: AsyncSession, session_id: str, message_id: str
    ) -> CrudResponseModel:
        session = await AiChatRuntimeDao.get_session_by_id(query_db, session_id)
        if not session:
            raise ServiceException(message='Session not found')

        message = await AiChatRuntimeDao.get_message_by_id(query_db, message_id)
        if not message or message.session_id != session_id:
            raise ServiceException(message='Message not found')

        delete_message_ids = [message.message_id]
        if message.run_id:
            turn_messages = await AiChatRuntimeDao.list_messages_by_run_id(query_db, session_id, message.run_id)
            if turn_messages:
                delete_message_ids = [item.message_id for item in turn_messages]

        try:
            await AiChatRuntimeDao.delete_messages_by_ids(query_db, session_id, delete_message_ids)
            await cls._refresh_session_after_message_delete(query_db, session_id)
            await query_db.commit()
        except Exception:
            await query_db.rollback()
            raise

        return CrudResponseModel(is_success=True, message='Delete success')

    @classmethod
    async def get_chat_session_detail_services(cls, query_db: AsyncSession, session_id: str) -> AiChatSessionModel:
        session = await AiChatRuntimeDao.get_session_by_id(query_db, session_id)
        if not session:
            raise ServiceException(message='会话不存在')

        messages = await AiChatRuntimeDao.list_messages_by_session_id(query_db, session_id)
        chat_messages = []
        for item in messages:
            metrics_model = None
            ui_actions = None
            interaction = None
            attachments = None
            if item.metrics:
                metrics_model = MessageMetrics(**CamelCaseUtil.transform_result(item.metrics))
                raw_ui_actions = cls._read_metric_list(item.metrics, 'ui_actions', 'uiActions')
                if raw_ui_actions:
                    ui_actions = CamelCaseUtil.transform_result(raw_ui_actions)
                raw_interaction = cls._read_metric_object(item.metrics, 'interaction')
                if raw_interaction:
                    interaction = CamelCaseUtil.transform_result(raw_interaction)
                raw_attachments = cls._read_metric_list(item.metrics, 'attachments')
                if raw_attachments:
                    attachments = CamelCaseUtil.transform_result(raw_attachments)

            chat_messages.append(
                ChatMessageModel(
                    id=item.message_id,
                    runId=item.run_id,
                    role=item.role,
                    content=item.content,
                    images=item.images,
                    attachments=attachments,
                    metrics=metrics_model,
                    createdAt=item.created_at,
                    reasoningContent=item.reasoning_content,
                    fromHistory=item.from_history,
                    stopAfterToolCall=item.stop_after_tool_call,
                    uiActions=ui_actions,
                    interaction=interaction,
                )
            )

        session_metrics = None
        if session.session_metrics:
            session_metrics = SessionMetricsModel(**CamelCaseUtil.transform_result(session.session_metrics))

        return AiChatSessionModel(
            sessionId=session.session_id,
            sessionTitle=session.session_title,
            userId=str(session.user_id),
            createdAt=session.created_at,
            updatedAt=session.updated_at,
            agentId=session.agent_id,
            sessionData=SessionDataModel(
                sessionState=session.session_state,
                sessionMetrics=session_metrics,
            ),
            agentData=AgentDataModel(
                model=ModelInfoModel(
                    id=session.model_code,
                    name=session.model_name or session.model_code,
                    provider=session.provider,
                    temperature=session.temperature,
                ),
                agentId=session.agent_id,
            ),
            messages=chat_messages,
        )

    @classmethod
    def _build_chat_message_model(cls, item: AiChatMessage) -> ChatMessageModel:
        metrics_model = None
        ui_actions = None
        interaction = None
        attachments = None
        if item.metrics:
            metrics_model = MessageMetrics(**CamelCaseUtil.transform_result(item.metrics))
            raw_ui_actions = cls._read_metric_list(item.metrics, 'ui_actions', 'uiActions')
            if raw_ui_actions:
                ui_actions = CamelCaseUtil.transform_result(raw_ui_actions)
            raw_interaction = cls._read_metric_object(item.metrics, 'interaction')
            if raw_interaction:
                interaction = CamelCaseUtil.transform_result(raw_interaction)
            raw_attachments = cls._read_metric_list(item.metrics, 'attachments')
            if raw_attachments:
                attachments = CamelCaseUtil.transform_result(raw_attachments)

        return ChatMessageModel(
            id=item.message_id,
            runId=item.run_id,
            role=item.role,
            content=item.content,
            images=item.images,
            attachments=attachments,
            metrics=metrics_model,
            createdAt=item.created_at,
            reasoningContent=item.reasoning_content,
            fromHistory=item.from_history,
            stopAfterToolCall=item.stop_after_tool_call,
            uiActions=ui_actions,
            interaction=interaction,
        )

    @classmethod
    async def complete_chat_interaction_services(
        cls,
        query_db: AsyncSession,
        session_id: str,
        interaction_req: AiChatInteractionCompleteRequestModel,
    ) -> AiChatInteractionCompleteResultModel:
        session = await AiChatRuntimeDao.get_session_by_id(query_db, session_id)
        if not session:
            raise ServiceException(message='Session not found')

        source_message = None
        if interaction_req.source_message_id:
            source_message = await AiChatRuntimeDao.get_message_by_id(query_db, interaction_req.source_message_id)

        if not source_message and interaction_req.source_run_id:
            turn_messages = await AiChatRuntimeDao.list_messages_by_run_id(
                query_db, session_id, interaction_req.source_run_id
            )
            assistant_messages = [item for item in turn_messages if item.role == 'assistant']
            source_message = assistant_messages[-1] if assistant_messages else None

        if not source_message or source_message.session_id != session_id:
            raise ServiceException(message='Source message not found')

        metrics_payload = dict(source_message.metrics or {})
        metrics_payload['interaction'] = SnakeCaseUtil.transform_result(interaction_req.interaction)
        await AiChatRuntimeDao.update_message(
            query_db,
            source_message.message_pk,
            {'metrics': metrics_payload},
        )

        message_count = await AiChatRuntimeDao.get_message_count_by_session_id(query_db, session_id)
        appended_message = await AiChatRuntimeDao.add_message(
            query_db,
            AiChatMessage(
                message_id=str(uuid.uuid4()),
                session_id=session_id,
                user_id=session.user_id,
                run_id=source_message.run_id,
                role='assistant',
                content=interaction_req.assistant_content,
                images=None,
                reasoning_content=None,
                metrics=SnakeCaseUtil.transform_result(
                    {'uiActions': interaction_req.assistant_ui_actions or []}
                ),
                model_id=session.model_id,
                model_code=session.model_code,
                provider=session.provider,
                created_at=datetime.now(),
                sequence_no=message_count + 1,
            ),
        )
        await AiChatRuntimeDao.update_session(query_db, session_id, {'updated_at': datetime.now()})
        await query_db.commit()
        await query_db.refresh(source_message)
        await query_db.refresh(appended_message)

        return AiChatInteractionCompleteResultModel(
            sourceMessage=cls._build_chat_message_model(source_message),
            appendedMessage=cls._build_chat_message_model(appended_message),
        )

    @classmethod
    async def cancel_run_services(cls, run_id: str) -> CrudResponseModel:
        cancel_event = cls._RUN_CANCEL_EVENTS.get(run_id)
        if not cancel_event:
            raise ServiceException(message='运行任务不存在或已经结束')
        cancel_event.set()
        return CrudResponseModel(is_success=True, message='取消成功')
