from collections import defaultdict
from typing import Any, Dict, Set
from fastapi import WebSocket


class NegotiationConnectionManager:
    """Manages active WebSocket connections per negotiation room."""

    def __init__(self):
        self.active_rooms: Dict[int, Set[WebSocket]] = defaultdict(set)

    async def connect(self, negotiation_id: int, websocket: WebSocket):
        await websocket.accept()
        self.active_rooms[negotiation_id].add(websocket)

    def disconnect(self, negotiation_id: int, websocket: WebSocket):
        if negotiation_id in self.active_rooms:
            self.active_rooms[negotiation_id].discard(websocket)
            if not self.active_rooms[negotiation_id]:
                del self.active_rooms[negotiation_id]

    async def broadcast(self, negotiation_id: int, payload: Dict[str, Any]):
        connections = list(self.active_rooms.get(negotiation_id, set()))
        dead = []
        for ws in connections:
            try:
                await ws.send_json(payload)
            except Exception:
                dead.append(ws)
        for ws in dead:
            self.disconnect(negotiation_id, ws)


ws_manager = NegotiationConnectionManager()
