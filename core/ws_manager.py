from fastapi import WebSocket
from typing import Dict
import uuid

class ConnectionManager:
    def __init__(self):
        self.active: Dict[str, WebSocket] = {}

    async def connect(self, websocket: WebSocket) -> str:
        await websocket.accept()
        conn_id = str(uuid.uuid4())
        self.active[conn_id] = websocket
        print(f"[WS] Connected: {conn_id} | Total: {len(self.active)}")
        return conn_id

    def disconnect(self, conn_id: str):
        self.active.pop(conn_id, None)
        print(f"[WS] Disconnected: {conn_id} | Total: {len(self.active)}")

    async def send_text(self, conn_id: str, message: str):
        ws = self.active.get(conn_id)
        if ws:
            await ws.send_text(message)

    async def send_bytes(self, conn_id: str, data: bytes):
        ws = self.active.get(conn_id)
        if ws:
            await ws.send_bytes(data)

manager = ConnectionManager()
