from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


class AiChatRequestModel(BaseModel):
    """
    AI chat request model.
    """

    model_config = ConfigDict(alias_generator=to_camel)

    session_id: str | None = Field(default=None, description='session id')
    model_id: int = Field(description='model id')
    message: str = Field(description='user message')
    skill_code: str | None = Field(default=None, description='skill code')
    is_reasoning: bool | None = Field(default=None, description='reasoning switch')
    images: list[str] | None = Field(default=None, description='image urls')
    attachment_paths: list[str] | None = Field(default=None, description='attachment local paths')


class AiChatAttachmentUploadModel(BaseModel):
    """
    AI chat attachment upload response model.
    """

    model_config = ConfigDict(alias_generator=to_camel)

    local_path: str | None = Field(default=None, description='absolute local path')
    relative_path: str | None = Field(default=None, description='project relative path')
    new_file_name: str | None = Field(default=None, description='stored file name')
    original_filename: str | None = Field(default=None, description='original file name')
    file_size: int | None = Field(default=None, description='file size')


class AiChatConfigModel(BaseModel):
    """
    AI chat config model.
    """

    model_config = ConfigDict(alias_generator=to_camel)

    chat_config_id: int | None = Field(default=None, description='config id')
    user_id: int | None = Field(default=None, description='user id')
    temperature: float | None = Field(default=None, description='temperature')
    add_history_to_context: Literal['0', '1'] | None = Field(default=None, description='history switch')
    num_history_runs: int | None = Field(default=3, description='history runs')
    system_prompt: str | None = Field(default=None, description='system prompt')
    metrics_default_visible: Literal['0', '1'] | None = Field(default=None, description='metrics visibility')
    vision_enabled: Literal['0', '1'] | None = Field(default=None, description='vision switch')
    image_max_size_mb: int | None = Field(default=None, description='image max size')
    create_time: datetime | None = Field(default=None, description='create time')
    update_time: datetime | None = Field(default=None, description='update time')


class AiChatSessionBaseModel(BaseModel):
    """
    AI chat session base model.
    """

    model_config = ConfigDict(alias_generator=to_camel)

    session_id: str = Field(description='session id')
    session_title: str | None = Field(default=None, description='session title')
    session_type: str | None = Field(default=None, description='session type')
    user_id: str | None = Field(default=None, description='user id')
    created_at: datetime | None = Field(default=None, description='create time')
    updated_at: datetime | None = Field(default=None, description='update time')


class ModelInfoModel(BaseModel):
    """
    Model info for a chat session.
    """

    model_config = ConfigDict(alias_generator=to_camel)

    id: str | None = Field(default=None, description='model id')
    name: str | None = Field(default=None, description='model name')
    provider: str | None = Field(default=None, description='provider')
    temperature: float | None = Field(default=None, description='temperature')


class AgentDataModel(BaseModel):
    """
    Agent data for a chat session.
    """

    model_config = ConfigDict(alias_generator=to_camel)

    model: ModelInfoModel | None = Field(default=None, description='model info')
    agent_id: str | None = Field(default=None, description='agent id')


class SessionMetricsModel(BaseModel):
    """
    Session metrics model.
    """

    model_config = ConfigDict(alias_generator=to_camel)

    cost: float | None = Field(default=None, description='cost')
    timer: float | None = Field(default=None, description='timer')
    duration: float | None = Field(default=None, description='duration')
    input_tokens: int | None = Field(default=None, description='input tokens')
    total_tokens: int | None = Field(default=None, description='total tokens')
    output_tokens: int | None = Field(default=None, description='output tokens')
    provider_metrics: dict | None = Field(default=None, description='provider metrics')
    reasoning_tokens: int | None = Field(default=None, description='reasoning tokens')
    cache_read_tokens: int | None = Field(default=None, description='cache read tokens')
    additional_metrics: dict | None = Field(default=None, description='additional metrics')
    audio_input_tokens: int | None = Field(default=None, description='audio input tokens')
    audio_total_tokens: int | None = Field(default=None, description='audio total tokens')
    cache_write_tokens: int | None = Field(default=None, description='cache write tokens')
    audio_output_tokens: int | None = Field(default=None, description='audio output tokens')
    time_to_first_token: float | None = Field(default=None, description='time to first token')


class SessionDataModel(BaseModel):
    """
    Session data model.
    """

    model_config = ConfigDict(alias_generator=to_camel)

    session_state: dict | None = Field(default=None, description='session state')
    session_metrics: SessionMetricsModel | None = Field(default=None, description='session metrics')


class MessageMetrics(BaseModel):
    """
    Message metrics model.
    """

    model_config = ConfigDict(alias_generator=to_camel)

    input_tokens: int | None = Field(default=None, description='input tokens')
    total_tokens: int | None = Field(default=None, description='total tokens')
    output_tokens: int | None = Field(default=None, description='output tokens')
    reasoning_tokens: int | None = Field(default=None, description='reasoning tokens')
    duration: float | None = Field(default=None, description='duration')
    time_to_first_token: float | None = Field(default=None, description='time to first token')


class ChatMessageModel(BaseModel):
    """
    Chat message model.
    """

    model_config = ConfigDict(alias_generator=to_camel)

    id: str | None = Field(default=None, description='message id')
    run_id: str | None = Field(default=None, description='run id')
    role: str | None = Field(default=None, description='role')
    content: str | None = Field(default=None, description='content')
    images: list[str] | None = Field(default=None, description='images')
    attachments: list[dict] | None = Field(default=None, description='attachments')
    metrics: MessageMetrics | None = Field(default=None, description='metrics')
    created_at: datetime | None = Field(default=None, description='create time')
    from_history: bool | None = Field(default=None, description='from history')
    reasoning_content: str | None = Field(default=None, description='reasoning content')
    stop_after_tool_call: bool | None = Field(default=None, description='stop after tool call')
    ui_actions: list[dict] | None = Field(default=None, description='ui actions')
    interaction: dict | None = Field(default=None, description='interaction payload')


class AiChatInteractionCompleteRequestModel(BaseModel):
    """
    Persisted interaction completion payload.
    """

    model_config = ConfigDict(alias_generator=to_camel)

    source_message_id: str | None = Field(default=None, description='source message id')
    source_run_id: str | None = Field(default=None, description='source run id')
    interaction: dict = Field(description='updated interaction payload')
    assistant_content: str = Field(description='assistant message content')
    assistant_ui_actions: list[dict] | None = Field(default=None, description='assistant ui actions')


class AiChatInteractionCompleteResultModel(BaseModel):
    """
    Persisted interaction completion result.
    """

    model_config = ConfigDict(alias_generator=to_camel)

    source_message: ChatMessageModel = Field(description='updated source message')
    appended_message: ChatMessageModel = Field(description='appended assistant message')


class AiChatSessionModel(AiChatSessionBaseModel):
    """
    AI chat session model.
    """

    model_config = ConfigDict(alias_generator=to_camel)

    agent_id: str | None = Field(default=None, description='agent id')
    session_data: SessionDataModel | None = Field(default=None, description='session data')
    agent_data: AgentDataModel | None = Field(default=None, description='agent data')
    messages: list[ChatMessageModel] | None = Field(default=None, description='messages')
