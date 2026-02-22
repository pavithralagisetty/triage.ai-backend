from google import genai
import re
import logging
from config import GEMINI_API_KEY

log = logging.getLogger("classifier")

client = genai.Client(api_key=GEMINI_API_KEY)


async def classify_call(summary: str, transcript: list[dict]) -> dict:
    """
    Classify a call using Gemini Flash.
    Returns: {"priority": "P0"|"P1"|"P2"|"P3", "issue_type": "short label", "summary": "brief summary"}
    """
    prompt = f"""
You are an airline emergency triage classifier.

You MUST strictly determine urgency using the rules below.
Do NOT default to P2 unless no urgency indicators are present.

STEP 1 — Identify urgency signals:
- Is the flight within 2 hours?
- Is the passenger stranded?
- Is there a safety risk?
- Is travel today?
- Is this a refund/complaint only?
- Is this future planning?

STEP 2 — Map to priority:

P0 = Flight in next 2 hours OR safety risk OR stranded passenger
P1 = Same-day travel disruption OR missed connection OR urgent booking issue
P2 = Non-urgent cancellations, rebooking, baggage, seat/date changes
P3 = General information, feedback, future travel planning, enquiry

STRICT RULES:
- If travel is TODAY → minimum P1
- If within 2 hours → P0
- If cancellation but travel >24h away → P2
- When between two levels → choose HIGHER urgency
- Assign ONLY one priority: P0, P1, P2, or P3

CONVERSATION SUMMARY:
{summary}

OUTPUT FORMAT (no extra text):
Title: <clear specific issue, not generic>
Priority: <P0|P1|P2|P3>
Summary: brief summary of the issue (1-2 sentences)
"""

    log.info(f"Sending call to Gemini Flash for classification (summary: {len(summary)} chars)...")
    try:
        response = client.models.generate_content(model="gemini-2.5-flash", contents=prompt)
        text = response.text.strip()
        log.debug(f"Gemini raw response: {text}")

        # Parse structured text output
        title_match    = re.search(r"^Title:\s*(.+)$", text, re.MULTILINE)
        priority_match = re.search(r"^Priority:\s*(P[0-3])$", text, re.MULTILINE)
        summary_match  = re.search(r"^Summary:\s*(.+)$", text, re.MULTILINE | re.DOTALL)

        issue_type = title_match.group(1).strip() if title_match else "General Inquiry"
        priority   = priority_match.group(1).strip() if priority_match else "P2"
        ai_summary = summary_match.group(1).strip() if summary_match else summary

        # Clamp issue_type to 60 chars
        if len(issue_type) > 60:
            issue_type = issue_type[:57] + "..."

        if priority not in ("P0", "P1", "P2", "P3"):
            log.warning(f"Invalid priority from Gemini: '{priority}', defaulting to P2.")
            priority = "P2"

        log.info(f"Classification — Priority: {priority} | Title: {issue_type}")
        return {"priority": priority, "issue_type": issue_type, "summary": ai_summary}

    except Exception as e:
        log.error(f"Classifier error: {e}. Defaulting to P2 / General Inquiry.")
        return {"priority": "P2", "issue_type": "General Inquiry", "summary": summary}
