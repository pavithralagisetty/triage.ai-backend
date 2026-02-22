from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from datetime import datetime
from bson import ObjectId
import json
import logging

from database import get_db
from websocket_manager import manager

log = logging.getLogger("websocket.router")
router = APIRouter()

PRIORITY_ORDER = {"P0": 0, "P1": 1, "P2": 2, "P3": 3}


def serialize_call(doc: dict) -> dict:
    doc = dict(doc)
    doc["id"] = str(doc.pop("_id", doc.get("id", "")))
    if isinstance(doc.get("timestamp"), datetime):
        doc["timestamp"] = doc["timestamp"].isoformat()
    return doc


@router.websocket("/ws/dashboard")
async def dashboard_websocket(websocket: WebSocket):
    await manager.connect(websocket)
    try:
        # Send full current queue as initial state
        log.info("Fetching current queue from MongoDB for new dashboard client...")
        db = get_db()
        calls = []
        async for doc in db.calls.find({}):
            calls.append(serialize_call(doc))

        calls.sort(key=lambda c: (
            PRIORITY_ORDER.get(c.get("priority", "P3"), 3),
            c.get("timestamp", ""),
        ))
        log.info(f"Sending initial state — {len(calls)} call(s) in queue.")

        await manager.send_personal_message(
            {"type": "initial_state", "data": calls},
            websocket,
        )

        # Handle incoming messages from the dashboard
        while True:
            raw = await websocket.receive_text()
            try:
                message = json.loads(raw)
                msg_type = message.get("type")
                data = message.get("data", {})

                if msg_type == "reorder":
                    call_id = data.get("id")
                    new_pos = data.get("new_position")
                    log.info(f"Reorder — call {call_id} moved to position {new_pos}.")
                    if call_id:
                        await db.calls.update_one(
                            {"_id": ObjectId(call_id)},
                            {"$set": {"manually_reordered": True}},
                        )

                elif msg_type == "priority_change":
                    call_id = data.get("id")
                    old_priority = data.get("old_priority")
                    new_priority = data.get("new_priority")
                    log.info(f"Priority change — call {call_id}: {old_priority} → {new_priority}.")
                    if call_id and new_priority in ("P0", "P1", "P2", "P3"):
                        await db.calls.update_one(
                            {"_id": ObjectId(call_id)},
                            {"$set": {"priority": new_priority}},
                        )
                        await manager.broadcast({"type": "priority_change", "data": data})

                else:
                    log.warning(f"Unknown message type received from dashboard: '{msg_type}'")

            except json.JSONDecodeError as e:
                log.error(f"Failed to parse dashboard message: {e}")
            except Exception as e:
                log.error(f"Error handling dashboard message: {e}")

    except WebSocketDisconnect:
        log.info("Dashboard client disconnected.")
        manager.disconnect(websocket)
