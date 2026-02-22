from fastapi import APIRouter, HTTPException, Request
from datetime import datetime, timezone
from bson import ObjectId
import hmac
import hashlib
import logging
import json
from pathlib import Path

WEBHOOK_LOG_FILE = Path(__file__).parent.parent / "logs" / "webhook_data.txt"
WEBHOOK_LOG_FILE.parent.mkdir(exist_ok=True)

def log_raw_data(data):
    from datetime import timedelta
    est = timezone(timedelta(hours=-5))
    timestamp = datetime.now(est).strftime("%Y-%m-%d %H:%M:%S EST")
    with open(WEBHOOK_LOG_FILE, "a", encoding="utf-8") as f:
        f.write(f"\n{'='*60}\n")
        f.write(f"TIMESTAMP: {timestamp}\n")
        f.write(f"{'='*60}\n")
        f.write(json.dumps(data.model_dump(), indent=2, default=str))
        f.write("\n")

from models import ElevenLabsWebhookPayload, ElevenLabsData
from database import get_db
from classifier import classify_call
from websocket_manager import manager
from config import ELEVENLABS_WEBHOOK_SECRET

log = logging.getLogger("webhook")
router = APIRouter()


def serialize_call(doc: dict) -> dict:
    """Convert a MongoDB document to a JSON-serializable dict."""
    doc = dict(doc)
    doc["id"] = str(doc.pop("_id", doc.get("id", "")))
    if isinstance(doc.get("timestamp"), datetime):
        doc["timestamp"] = doc["timestamp"].isoformat()
    return doc


@router.post("/webhook/elevenlabs")
async def elevenlabs_webhook(request: Request, payload: ElevenLabsWebhookPayload):
    """
    Receive ElevenLabs post-call summary, classify with Gemini Flash,
    save to MongoDB, and broadcast to dashboard via WebSocket.
    Accepts both wrapped (real ElevenLabs) and unwrapped (Postman testing) formats.
    """

    # Handle both formats:
    # Wrapped:   {"type": "...", "data": {...}}  ← real ElevenLabs
    # Unwrapped: {"agent_id": ..., "conversation_id": ...}  ← Postman testing
    if payload.data is not None:
        data = payload.data
    else:
        raw = await request.json()
        data = ElevenLabsData(**raw)

    log.info(f"Webhook received — conversation_id: {data.conversation_id}")

    # Signature verification skipped for hackathon demo (trusted ElevenLabs source)
    log.info("Webhook signature check skipped (demo mode).")
    log_raw_data(data)
    log.info(f"Raw webhook data written to {WEBHOOK_LOG_FILE}")
    # Extract caller number — check all possible locations in order
    caller_number = "+10000000000"
    try:
        dynamic_vars = data.conversation_initiation_client_data.get("dynamic_variables", {})
        systemcaller_id = dynamic_vars.get("systemcaller_id", "")
        if systemcaller_id and systemcaller_id.startswith("+"):
            caller_number = systemcaller_id
    except Exception:
        pass
    if caller_number == "+10000000000":
        if data.metadata and data.metadata.phone_call and data.metadata.phone_call.external_number:
            caller_number = data.metadata.phone_call.external_number
        elif data.user_id and data.user_id.startswith("+"):
            caller_number = data.user_id
        elif data.metadata and data.metadata.phone_number:
            caller_number = data.metadata.phone_number
    log.info(f"Caller number: {caller_number}")

    # Extract summary
    summary = ""
    if data.analysis and data.analysis.transcript_summary:
        summary = data.analysis.transcript_summary
    log.info(f"Summary extracted ({len(summary)} chars): {summary[:120]}{'...' if len(summary) > 120 else ''}")

    # Build transcript list for classifier
    transcript = []
    if data.transcript:
        transcript = [{"role": t.role, "message": t.message} for t in data.transcript]
    log.info(f"Transcript has {len(transcript)} lines.")

    # Classify with Gemini Flash
    log.info("Classifying call with Gemini Flash...")
    classification = await classify_call(summary, transcript)

    # Build call document
    now = datetime.now(timezone.utc)
    call_doc = {
        "_id": ObjectId(),
        "priority": classification["priority"],
        "issue_type": classification["issue_type"],
        "summary": classification.get("summary") or summary or "No summary available.",
        "caller_number": caller_number,
        "timestamp": now,
        "manually_reordered": False,
    }

    # Save to MongoDB
    log.info("Saving call to MongoDB...")
    db = get_db()
    await db.calls.insert_one(call_doc)
    call_data = serialize_call(dict(call_doc))
    log.info(f"Call saved — id: {call_data['id']}")

    # Broadcast to all connected dashboard clients
    log.info("Broadcasting new call to dashboard...")
    await manager.broadcast({"type": "new_call", "data": call_data})

    log.info(f"Done — {classification['priority']} | {classification['issue_type']} | {caller_number}")
    return {"status": "ok", "call_id": call_data["id"]}
