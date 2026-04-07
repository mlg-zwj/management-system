import base64
import mimetypes
import os
from typing import Any, TYPE_CHECKING

from exceptions.exception import ServiceException
from module_ai.entity.vo.ai_model_vo import AiModelModel
from utils.crypto_util import CryptoUtil

if TYPE_CHECKING:
    from langchain_core.language_models.chat_models import BaseChatModel


class LangGraphUtil:
    """
    LangGraph/LangChain helpers for the AI chat module.
    """

    _OPENAI_COMPATIBLE_PROVIDERS = {
        'AIMLAPI',
        'CerebrasOpenAI',
        'CometAPI',
        'DashScope',
        'DeepInfra',
        'DeepSeek',
        'Fireworks',
        'Groq',
        'LangDB',
        'LiteLLM',
        'LiteLLMOpenAI',
        'LMStudio',
        'Nebius',
        'Nexus',
        'Nvidia',
        'OpenAI',
        'OpenAIResponses',
        'OpenRouter',
        'Perplexity',
        'Portkey',
        'Requesty',
        'Sambanova',
        'SiliconFlow',
        'Together',
        'VLLM',
        'xAI',
    }

    @classmethod
    def build_chat_model(
        cls, model_config: AiModelModel, temperature: float | None, reasoning: bool | str | None = None
    ) -> 'BaseChatModel':
        provider = model_config.provider or 'OpenAI'
        api_key = CryptoUtil.decrypt(model_config.api_key) if model_config.api_key else None
        max_tokens = model_config.max_tokens
        model_code = model_config.model_code
        model_name = model_config.model_name
        base_url = cls._resolve_base_url(provider, model_config.base_url)

        if provider in cls._OPENAI_COMPATIBLE_PROVIDERS:
            try:
                from langchain_openai import ChatOpenAI
            except ImportError as exc:
                raise ServiceException(message='缺少 langchain-openai 依赖，请先安装 LangGraph 相关依赖') from exc

            kwargs = {
                'model': model_code,
                'api_key': api_key,
                'temperature': temperature,
                'max_tokens': max_tokens,
                'stream_usage': True,
            }
            if base_url:
                kwargs['base_url'] = base_url
            return ChatOpenAI(**{k: v for k, v in kwargs.items() if v is not None})

        if provider == 'Anthropic':
            try:
                from langchain_anthropic import ChatAnthropic
            except ImportError as exc:
                raise ServiceException(message='缺少 langchain-anthropic 依赖，请先安装 LangGraph 相关依赖') from exc

            kwargs = {
                'model': model_code,
                'api_key': api_key,
                'temperature': temperature,
                'max_tokens': max_tokens,
            }
            return ChatAnthropic(**{k: v for k, v in kwargs.items() if v is not None})

        if provider == 'Google':
            try:
                from langchain_google_genai import ChatGoogleGenerativeAI
            except ImportError as exc:
                raise ServiceException(message='缺少 langchain-google-genai 依赖，请先安装 LangGraph 相关依赖') from exc

            kwargs = {
                'model': model_code,
                'google_api_key': api_key,
                'temperature': temperature,
                'max_output_tokens': max_tokens,
            }
            return ChatGoogleGenerativeAI(**{k: v for k, v in kwargs.items() if v is not None})

        if provider == 'Ollama':
            try:
                from langchain_ollama import ChatOllama
            except ImportError as exc:
                raise ServiceException(message='缺少 langchain-ollama 依赖，请先安装 LangGraph 相关依赖') from exc

            kwargs = {
                'model': model_code,
                'temperature': temperature,
                'base_url': base_url,
                'reasoning': reasoning,
            }
            return ChatOllama(**{k: v for k, v in kwargs.items() if v is not None})

        raise ServiceException(message=f'当前 LangGraph 迁移版暂不支持提供商: {provider}')

    @classmethod
    def build_single_agent_graph(cls, model: 'BaseChatModel'):
        try:
            from langgraph.graph import END, START, MessagesState, StateGraph
        except ImportError as exc:
            try:
                from langgraph.graph import END, START, StateGraph
                from langgraph.graph.message import MessagesState
            except ImportError:
                raise ServiceException(message='缺少 langgraph 依赖，请先安装 LangGraph 相关依赖') from exc

        async def chat_node(state: MessagesState) -> dict[str, Any]:
            response = await model.ainvoke(state['messages'])
            return {'messages': [response]}

        builder = StateGraph(MessagesState)
        builder.add_node('chat_model', chat_node)
        builder.add_edge(START, 'chat_model')
        builder.add_edge('chat_model', END)
        return builder.compile()

    @classmethod
    def build_tool_agent_graph(cls, model: 'BaseChatModel', tools: list[Any]):
        if not tools:
            return cls.build_single_agent_graph(model)

        try:
            from langgraph.graph import START, MessagesState, StateGraph
        except ImportError as exc:
            try:
                from langgraph.graph import START, StateGraph
                from langgraph.graph.message import MessagesState
            except ImportError:
                raise ServiceException(message='ç¼‚å“„çš¯ langgraph æ¸šæ¿Šç¦†é”›å²ƒî‡¬éå ç•¨ç‘?LangGraph é©ç¨¿å§æ¸šæ¿Šç¦†') from exc

        try:
            from langgraph.prebuilt import ToolNode, tools_condition
        except ImportError as exc:
            raise ServiceException(message='ç¼‚å“„çš¯ langgraph prebuilt æ¸šæ¿Šç¦†é”›å²ƒî‡¬éå ç•¨ç‘?') from exc

        try:
            tool_enabled_model = model.bind_tools(tools)
        except AttributeError as exc:
            raise ServiceException(message='当前模型不支持工具调用，请更换支持 function calling 的模型') from exc

        async def assistant_node(state: MessagesState) -> dict[str, Any]:
            response = await tool_enabled_model.ainvoke(state['messages'])
            return {'messages': [response]}

        builder = StateGraph(MessagesState)
        builder.add_node('assistant', assistant_node)
        builder.add_node('tools', ToolNode(tools))
        builder.add_edge(START, 'assistant')
        builder.add_conditional_edges('assistant', tools_condition)
        builder.add_edge('tools', 'assistant')
        return builder.compile()

    @classmethod
    def build_conversation_messages(
        cls,
        system_prompt: str | None,
        history_messages: list[dict[str, Any]],
        user_message: str,
        images: list[str] | None,
    ) -> list[Any]:
        try:
            from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
        except ImportError as exc:
            raise ServiceException(message='缺少 langchain-core 依赖，请先安装 LangGraph 相关依赖') from exc

        result: list[Any] = []
        if system_prompt:
            result.append(SystemMessage(content=system_prompt))

        for item in history_messages:
            role = item.get('role')
            content = item.get('content') or ''
            msg_images = item.get('images')
            if role == 'assistant':
                result.append(AIMessage(content=content))
            elif role == 'user':
                result.append(HumanMessage(content=cls._build_human_content(content, msg_images)))

        result.append(HumanMessage(content=cls._build_human_content(user_message, images)))
        return result

    @classmethod
    def extract_chunk_content(cls, chunk: Any) -> str:
        if chunk is None:
            return ''
        content = getattr(chunk, 'content', '')
        return cls._coerce_content_to_text(content)

    @classmethod
    def extract_chunk_reasoning(cls, chunk: Any) -> str:
        if chunk is None:
            return ''

        parts = []
        content = getattr(chunk, 'content', None)
        if isinstance(content, list):
            for item in content:
                if isinstance(item, dict) and item.get('type') in {'reasoning', 'thinking'}:
                    text = item.get('text') or item.get('reasoning') or ''
                    if text:
                        parts.append(text)

        additional_kwargs = getattr(chunk, 'additional_kwargs', {}) or {}
        for key in ('reasoning_content', 'reasoning', 'thinking'):
            value = additional_kwargs.get(key)
            if isinstance(value, str) and value:
                parts.append(value)
            elif isinstance(value, list):
                for item in value:
                    if isinstance(item, dict):
                        text = item.get('text') or item.get('reasoning') or ''
                        if text:
                            parts.append(text)

        return ''.join(parts)

    @classmethod
    def extract_output_message(cls, output: Any) -> Any | None:
        if output is None:
            return None
        if hasattr(output, 'content'):
            return output

        generations = getattr(output, 'generations', None)
        if generations and generations[0]:
            first = generations[0][0]
            return getattr(first, 'message', None)

        if isinstance(output, dict):
            generations = output.get('generations')
            if generations and generations[0]:
                first = generations[0][0]
                if isinstance(first, dict):
                    return first.get('message')

        return None

    @classmethod
    def extract_usage_metrics(cls, message: Any | None) -> dict[str, Any] | None:
        if message is None:
            return None

        usage = getattr(message, 'usage_metadata', None) or {}
        response_metadata = getattr(message, 'response_metadata', None) or {}
        token_usage = response_metadata.get('token_usage') or response_metadata.get('usage') or {}

        input_tokens = usage.get('input_tokens') or token_usage.get('prompt_tokens')
        output_tokens = usage.get('output_tokens') or token_usage.get('completion_tokens')
        total_tokens = usage.get('total_tokens') or token_usage.get('total_tokens')

        reasoning_tokens = None
        completion_details = token_usage.get('completion_tokens_details') or {}
        if isinstance(completion_details, dict):
            reasoning_tokens = completion_details.get('reasoning_tokens')

        metrics = {
            'inputTokens': input_tokens,
            'outputTokens': output_tokens,
            'totalTokens': total_tokens,
            'reasoningTokens': reasoning_tokens,
        }
        if response_metadata.get('model_name'):
            metrics['modelName'] = response_metadata['model_name']
        return {k: v for k, v in metrics.items() if v is not None} or None

    @classmethod
    def extract_message_content(cls, message: Any | None) -> str:
        if message is None:
            return ''
        return cls._coerce_content_to_text(getattr(message, 'content', ''))

    @classmethod
    def _resolve_base_url(cls, provider: str, base_url: str | None) -> str | None:
        if provider == 'DashScope' and not base_url:
            return 'https://dashscope.aliyuncs.com/compatible-mode/v1'
        return base_url

    @classmethod
    def _build_human_content(cls, text: str, images: list[str] | None) -> Any:
        if not images:
            return text

        content: list[dict[str, Any]] = []
        if text:
            content.append({'type': 'text', 'text': text})

        for image in images:
            content.append({'type': 'image_url', 'image_url': {'url': cls._to_data_url(image)}})
        return content

    @classmethod
    def _to_data_url(cls, image_path: str) -> str:
        if not image_path:
            return image_path
        if image_path.startswith('http://') or image_path.startswith('https://') or image_path.startswith('data:'):
            return image_path

        mime_type = mimetypes.guess_type(image_path)[0] or 'image/png'
        with open(os.path.abspath(image_path), 'rb') as image_file:
            encoded = base64.b64encode(image_file.read()).decode('utf-8')
        return f'data:{mime_type};base64,{encoded}'

    @classmethod
    def _coerce_content_to_text(cls, content: Any) -> str:
        if isinstance(content, str):
            return content
        if isinstance(content, list):
            parts = []
            for item in content:
                if isinstance(item, str):
                    parts.append(item)
                elif isinstance(item, dict):
                    if item.get('type') in {'text', 'output_text'}:
                        text = item.get('text') or item.get('content') or ''
                        if text:
                            parts.append(text)
            return ''.join(parts)
        return str(content) if content else ''
