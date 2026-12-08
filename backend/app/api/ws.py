from fastapi import APIRouter, Depends, Query, WebSocket, WebSocketDisconnect, status
from sqlalchemy.orm import Session

from app.core.database import SessionLocal
from app.core.security import decode_access_token
from app.models.models import Negotiation, Participant, User
from app.websocket.manager import ws_manager

router = APIRouter(tags=["WebSocket"])


@router.websocket("/ws/negotiations/{negotiation_id}")
async def negotiation_websocket(
    websocket: WebSocket,
    negotiation_id: int,
    token: str = Query(...),
):
    db: Session = SessionLocal()
    try:
        payload = decode_access_token(token)
        user_id = int(payload.get("sub", 0))
        user = db.query(User).filter(User.id == user_id, User.is_active == True).first()
        neg = db.query(Negotiation).filter(Negotiation.id == negotiation_id).first()

        if not user or not neg:
            await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
            return

        is_participant = (
            user.role == "admin"
            or user.id in (neg.buyer_id, neg.seller_id)
            or db.query(Participant)
            .filter(Participant.negotiation_id == neg.id, Participant.user_id == user.id)
            .first()
            is not None
        )
        if not is_participant:
            await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
            return
    except Exception:
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return
    finally:
        db.close()

    await ws_manager.connect(negotiation_id, websocket)
    try:
        while True:
            data = await websocket.receive_json()
            # Only relay non-authoritative presence/typing events;
            # formal messages/offers/accepts are persisted via REST endpoints.
            if data.get("type") == "typing":
                await ws_manager.broadcast(
                    negotiation_id,
                    {"event": "typing", "user_id": user.id, "full_name": user.full_name},
                )
    except WebSocketDisconnect:
        ws_manager.disconnect(negotiation_id, websocket)
