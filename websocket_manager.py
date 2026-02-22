from fastapi import WebSocket
import json
import logging

log = logging.getLogger("websocket")


class ConnectionManager:
    def __init__(self):
        self.active_connections: list[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)
        log.info(f"Dashboard connected — active clients: {len(self.active_connections)}")

    def disconnect(self, websocket: WebSocket):
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)
        log.info(f"Dashboard disconnected — active clients: {len(self.active_connections)}")

    async def broadcast(self, message: dict):
        if not self.active_connections:
            log.warning("Broadcast attempted but no dashboard clients connected.")
            return
        log.info(f"Broadcasting '{message.get('type')}' to {len(self.active_connections)} client(s).")
        disconnected = []
        for connection in self.active_connections:
            try:
                await connection.send_text(json.dumps(message, default=str))
            except Exception as e:
                log.warning(f"Failed to send to a client, removing: {e}")
                disconnected.append(connection)
        for conn in disconnected:
            self.disconnect(conn)

    async def send_personal_message(self, message: dict, websocket: WebSocket):
        log.info(f"Sending '{message.get('type')}' to dashboard ({len(message.get('data', []))} records).")
        await websocket.send_text(json.dumps(message, default=str))


manager = ConnectionManager()
