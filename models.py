from pydantic import BaseModel
from typing import Optional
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

class ElevenLabsMetadata(BaseModel):
    start_time_unix_secs: Optional[int] = None
    call_duration_secs: Optional[float] = None
    cost: Optional[float] = None
    phone_number: Optional[str] = None  # caller number from telephony


class ElevenLabsAnalysis(BaseModel):
    call_successful: Optional[str] = None
    transcript_summary: Optional[str] = None


class ElevenLabsTranscriptEntry(BaseModel):
    role: str
    message: str
    time_in_call_secs: Optional[float] = None


class ElevenLabsData(BaseModel):
    agent_id: Optional[str] = None
    conversation_id: str
    status: Optional[str] = None
    transcript: Optional[list[ElevenLabsTranscriptEntry]] = []
    metadata: Optional[ElevenLabsMetadata] = None
    analysis: Optional[ElevenLabsAnalysis] = None


class ElevenLabsWebhookPayload(BaseModel):
    type: str
    event_timestamp: Optional[int] = None
    data: ElevenLabsData
