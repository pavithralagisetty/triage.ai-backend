import google.generativeai as genai
import json
import logging
from config import GEMINI_API_KEY

log = logging.getLogger("classifier")

genai.configure(api_key=GEMINI_API_KEY)
model = genai.GenerativeModel("gemini-1.5-flash")

PRIORITY_DEFINITIONS = """
P0 - Critical: Passenger in immediate distress or time-critical situation with no alternatives.
  Examples: Stranded at airport with flight leaving <2 hours, unaccompanied minor issue, medical emergency affecting travel.

P1 - High: Urgent issue requiring prompt attention but not immediate danger.
  Examples: Flight cancelled (departure tomorrow), lost baggage with essentials, missed connection needing rebooking, group booking (10+) disrupted.

P2 - Medium: Issue needs resolution but no immediate time pressure.
  Examples: Flight change request for next week, seat upgrade, refund status, name correction.

P3 - Low: General inquiry, no urgency.
  Examples: Flight status, baggage policy, loyalty program question, check-in help.
"""


async def classify_call(summary: str, transcript: list[dict]) -> dict:
    """
    Classify a call using Gemini Flash.
    Returns: {"priority": "P0"|"P1"|"P2"|"P3", "issue_type": "short label"}
    """
    transcript_text = "\n".join(
        f"{e.get('role', 'unknown').upper()}: {e.get('message', '')}"
        for e in transcript
    )

    prompt = f"""You are a call triage classifier for an airline customer support system.

Priority levels:
{PRIORITY_DEFINITIONS}

Call Summary: {summary}

Transcript:
{transcript_text}

Classify this call. Respond ONLY with valid JSON in this exact format:
{{"priority": "P0", "issue_type": "Flight Cancellation — Stranded at JFK"}}

Rules:
- priority must be exactly one of: P0, P1, P2, P3
- issue_type should be a short, descriptive label (max 60 chars)
- Do not include any other text, just the JSON object"""

    log.info(f"Sending call to Gemini Flash for classification (summary length: {len(summary)} chars, transcript lines: {len(transcript)})...")
    try:
        response = model.generate_content(prompt)
        text = response.text.strip()
        log.debug(f"Gemini raw response: {text}")

        # Strip markdown code fences if present
        if text.startswith("```"):
            parts = text.split("```")
            text = parts[1] if len(parts) > 1 else text
            if text.startswith("json"):
                text = text[4:]

        result = json.loads(text.strip())

        if result.get("priority") not in ["P0", "P1", "P2", "P3"]:
            log.warning(f"Invalid priority from Gemini: '{result.get('priority')}', defaulting to P2.")
            result["priority"] = "P2"
        if not result.get("issue_type"):
            result["issue_type"] = "General Inquiry"

        log.info(f"Classification result — Priority: {result['priority']} | Issue: {result['issue_type']}")
        return result

    except Exception as e:
        log.error(f"Classifier error: {e}. Defaulting to P2 / General Inquiry.")
        return {"priority": "P2", "issue_type": "General Inquiry"}
