from pydantic import BaseModel
from typing import Optional, Any
from datetime import datetime


class Call(BaseModel):
    id: str
    priority: str  # "P0" | "P1" | "P2" | "P3"
    issue_type: str
    summary: str
    caller_number: str
    timestamp: datetime
    manually_reordered: bool = False


# ── ElevenLabs webhook payload ────────────────────────────────────────────────

class ElevenLabsPhoneCall(BaseModel):
    direction: Optional[str] = None
    phone_number_id: Optional[str] = None
    agent_number: Optional[str] = None
    external_number: Optional[str] = None  # caller's phone number
    type: Optional[str] = None
    stream_sid: Optional[str] = None
    call_sid: Optional[str] = None


class ElevenLabsDeletionSettings(BaseModel):
    deletion_time_unix_secs: Optional[int] = None
    deleted_logs_at_time_unix_secs: Optional[int] = None
    deleted_audio_at_time_unix_secs: Optional[int] = None
    deleted_transcript_at_time_unix_secs: Optional[int] = None
    delete_transcript_and_pii: Optional[bool] = None
    delete_audio: Optional[bool] = None


class ElevenLabsFeedback(BaseModel):
    type: Optional[str] = None
    overall_score: Optional[float] = None
    likes: Optional[int] = None
    dislikes: Optional[int] = None
    rating: Optional[float] = None
    comment: Optional[str] = None


class ElevenLabsMetadata(BaseModel):
    start_time_unix_secs: Optional[int] = None
    accepted_time_unix_secs: Optional[int] = None
    call_duration_secs: Optional[float] = None
    cost: Optional[float] = None
    phone_number: Optional[str] = None          # legacy field
    phone_call: Optional[ElevenLabsPhoneCall] = None
    deletion_settings: Optional[ElevenLabsDeletionSettings] = None
    feedback: Optional[ElevenLabsFeedback] = None
    authorization_method: Optional[str] = None
    charging: Optional[Any] = None
    batch_call: Optional[Any] = None
    termination_reason: Optional[str] = None
    error: Optional[Any] = None
    warnings: Optional[list] = []
    main_language: Optional[str] = None
    rag_usage: Optional[Any] = None
    text_only: Optional[bool] = None
    features_usage: Optional[Any] = None
    eleven_assistant: Optional[Any] = None
    initiator_id: Optional[str] = None
    conversation_initiation_source: Optional[str] = None
    conversation_initiation_source_version: Optional[str] = None
    timezone: Optional[str] = None
    async_metadata: Optional[Any] = None
    whatsapp: Optional[Any] = None
    agent_created_from: Optional[str] = None
    agent_last_updated_from: Optional[str] = None


class ElevenLabsAnalysis(BaseModel):
    evaluation_criteria_results: Optional[Any] = None
    data_collection_results: Optional[Any] = None
    evaluation_criteria_results_list: Optional[list] = []
    data_collection_results_list: Optional[list] = []
    call_successful: Optional[str] = None
    transcript_summary: Optional[str] = None
    call_summary_title: Optional[str] = None


class ElevenLabsAgentMetadata(BaseModel):
    agent_id: Optional[str] = None
    branch_id: Optional[str] = None
    workflow_node_id: Optional[str] = None


class ElevenLabsTranscriptEntry(BaseModel):
    role: str
    message: str
    time_in_call_secs: Optional[float] = None
    agent_metadata: Optional[ElevenLabsAgentMetadata] = None
    multivoice_message: Optional[Any] = None
    tool_calls: Optional[list] = []
    tool_results: Optional[list] = []
    feedback: Optional[Any] = None
    llm_override: Optional[Any] = None
    conversation_turn_metrics: Optional[Any] = None
    rag_retrieval_info: Optional[Any] = None
    llm_usage: Optional[Any] = None
    interrupted: Optional[bool] = None
    original_message: Optional[str] = None
    source_medium: Optional[Any] = None
    file_input: Optional[Any] = None


class ElevenLabsData(BaseModel):
    agent_id: Optional[str] = None
    agent_name: Optional[str] = None
    conversation_id: str
    status: Optional[str] = None
    user_id: Optional[str] = None              # may contain caller phone number
    branch_id: Optional[str] = None
    version_id: Optional[str] = None
    transcript: Optional[list[ElevenLabsTranscriptEntry]] = []
    metadata: Optional[ElevenLabsMetadata] = None
    analysis: Optional[ElevenLabsAnalysis] = None
    conversation_initiation_client_data: Optional[Any] = None
    hiding_reason: Optional[Any] = None
    has_audio: Optional[bool] = None
    has_user_audio: Optional[bool] = None
    has_response_audio: Optional[bool] = None


class ElevenLabsWebhookPayload(BaseModel):
    type: Optional[str] = None
    event_timestamp: Optional[int] = None
    data: Optional[ElevenLabsData] = None
