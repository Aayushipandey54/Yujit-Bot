from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session, joinedload

from app.ai.offer_engine import simulate_strategies
from app.core.database import get_db
from app.core.security import get_current_user
from app.models.models import (
    CollaborationInvite,
    Message,
    Negotiation,
    NegotiationEvent,
    Offer,
    Participant,
    Product,
    User,
)
from app.schemas.negotiation import (
    DealResponse,
    InviteCreate,
    InviteResponse,
    MessageCreate,
    MessageResponse,
    NegotiationCreate,
    NegotiationEventResponse,
    NegotiationResponse,
    OfferCreate,
    OfferResponse,
    ParticipantResponse,
    StrategySimulationOutcome,
    StrategySimulationRequest,
)
from app.services.negotiation_service import (
    accept_offer_transactional,
    get_participant_role,
    log_event,
    reject_offer_transactional,
    run_ai_pipeline_for_message,
    submit_offer_transactional,
)
from app.websocket.manager import ws_manager

router = APIRouter(prefix="/negotiations", tags=["Negotiations"])


def _serialize_negotiation(neg: Negotiation) -> NegotiationResponse:
    participants = [
        ParticipantResponse(
            id=p.id,
            user_id=p.user_id,
            role=p.role,
            full_name=p.user.full_name if p.user else "Unknown",
            email=p.user.email if p.user else "",
            joined_at=p.joined_at,
        )
        for p in neg.participants
    ]
    messages = [
        MessageResponse(
            id=m.id,
            negotiation_id=m.negotiation_id,
            sender_id=m.sender_id,
            sender_name=(m.sender.full_name if m.sender else "Yujit AI"),
            sender_role=(m.sender.role if m.sender else "ai_assistant"),
            sender_type=m.sender_type,
            content=m.content,
            detected_intent=m.detected_intent,
            extracted_entities=m.extracted_entities,
            sentiment=m.sentiment,
            created_at=m.created_at,
        )
        for m in neg.messages
    ]
    offers = [
        OfferResponse(
            id=o.id,
            negotiation_id=o.negotiation_id,
            proposed_by_id=o.proposed_by_id,
            proposer_name=(o.proposed_by.full_name if o.proposed_by else "Yujit AI"),
            proposer_role=o.proposer_role,
            amount=o.amount,
            quantity=o.quantity,
            delivery_preference=o.delivery_preference,
            status=o.status,
            ai_action=o.ai_action,
            ai_reason=o.ai_reason,
            round_number=o.round_number,
            created_at=o.created_at,
            responded_at=o.responded_at,
        )
        for o in neg.offers
    ]
    events = [
        NegotiationEventResponse(
            id=e.id,
            negotiation_id=e.negotiation_id,
            actor_id=e.actor_id,
            event_type=e.event_type,
            summary=e.summary,
            metadata_json=e.metadata_json,
            created_at=e.created_at,
        )
        for e in neg.events
    ]
    deal_schema = None
    if neg.deal:
        d = neg.deal
        deal_schema = DealResponse(
            id=d.id,
            negotiation_id=d.negotiation_id,
            product_id=d.product_id,
            product_name=neg.product.name if neg.product else None,
            buyer_id=d.buyer_id,
            seller_id=d.seller_id,
            listed_price=d.listed_price,
            initial_offer_price=d.initial_offer_price,
            final_price=d.final_price,
            quantity=d.quantity,
            buyer_savings=d.buyer_savings,
            seller_discount=d.seller_discount,
            discount_pct=d.discount_pct,
            rounds_count=d.rounds_count,
            duration_seconds=d.duration_seconds,
            outcome=d.outcome,
            ai_summary=d.ai_summary,
            created_at=d.created_at,
        )

    return NegotiationResponse(
        id=neg.id,
        product_id=neg.product_id,
        product=neg.product,
        buyer_id=neg.buyer_id,
        buyer_name=neg.buyer.full_name if neg.buyer else None,
        seller_id=neg.seller_id,
        seller_name=neg.seller.full_name if neg.seller else None,
        status=neg.status,
        buyer_target_budget=neg.buyer_target_budget,
        quantity=neg.quantity,
        current_offer_price=neg.current_offer_price,
        ai_recommended_price=neg.ai_recommended_price,
        round_count=neg.round_count,
        max_rounds=neg.max_rounds,
        invite_token=neg.invite_token,
        created_at=neg.created_at,
        updated_at=neg.updated_at,
        closed_at=neg.closed_at,
        participants=participants,
        messages=messages,
        offers=offers,
        events=events,
        deal=deal_schema,
    )


def _load_negotiation(db: Session, negotiation_id: int) -> Negotiation:
    neg = (
        db.query(Negotiation)
        .options(
            joinedload(Negotiation.product).joinedload(Product.seller),
            joinedload(Negotiation.buyer),
            joinedload(Negotiation.seller),
            joinedload(Negotiation.participants).joinedload(Participant.user),
            joinedload(Negotiation.messages).joinedload(Message.sender),
            joinedload(Negotiation.offers).joinedload(Offer.proposed_by),
            joinedload(Negotiation.events),
            joinedload(Negotiation.deal),
        )
        .filter(Negotiation.id == negotiation_id)
        .first()
    )
    if not neg:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Negotiation room not found")
    return neg


@router.post("/simulate-strategy", response_model=List[StrategySimulationOutcome])
def run_strategy_simulator(
    payload: StrategySimulationRequest,
    current_user: User = Depends(get_current_user),
):
    if payload.min_acceptable_price > payload.listed_price:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Minimum acceptable price cannot exceed listed price",
        )
    return simulate_strategies(
        listed_price=payload.listed_price,
        min_acceptable_price=payload.min_acceptable_price,
        buyer_offer=payload.buyer_offer,
        rounds_completed=payload.rounds_completed,
        quantity=payload.quantity,
    )


@router.get("/invitations", response_model=List[InviteResponse])
def list_my_invitations(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    invites = (
        db.query(CollaborationInvite)
        .options(
            joinedload(CollaborationInvite.negotiation).joinedload(Negotiation.product),
            joinedload(CollaborationInvite.invited_by),
        )
        .filter(CollaborationInvite.invitee_email == current_user.email.lower())
        .order_by(CollaborationInvite.created_at.desc())
        .all()
    )
    return [
        InviteResponse(
            id=inv.id,
            negotiation_id=inv.negotiation_id,
            invitee_email=inv.invitee_email,
            token=inv.token,
            status=inv.status,
            created_at=inv.created_at,
            product_name=inv.negotiation.product.name if inv.negotiation and inv.negotiation.product else None,
            invited_by_name=inv.invited_by.full_name if inv.invited_by else None,
        )
        for inv in invites
    ]


@router.post("/invitations/{token}/accept", response_model=NegotiationResponse)
def accept_invitation(
    token: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    invite = db.query(CollaborationInvite).filter(CollaborationInvite.token == token).first()
    if invite:
        if invite.invitee_email.lower() != current_user.email.lower():
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="This invitation was sent to a different email address",
            )
        neg_id = invite.negotiation_id
        invite.status = "accepted"
    else:
        neg = db.query(Negotiation).filter(Negotiation.invite_token == token).first()
        if not neg:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Invalid invitation token")
        neg_id = neg.id

    existing = (
        db.query(Participant)
        .filter(Participant.negotiation_id == neg_id, Participant.user_id == current_user.id)
        .first()
    )
    if not existing:
        db.add(
            Participant(
                negotiation_id=neg_id,
                user_id=current_user.id,
                role="collaborator",
                invited_by_id=invite.invited_by_id if invite else None,
            )
        )
        log_event(
            db,
            neg_id,
            current_user.id,
            "collaborator_joined",
            f"{current_user.full_name} joined as collaborator",
        )
    db.commit()
    return _serialize_negotiation(_load_negotiation(db, neg_id))


@router.post("", response_model=NegotiationResponse, status_code=status.HTTP_201_CREATED)
def start_negotiation(
    payload: NegotiationCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    product = db.query(Product).filter(Product.id == payload.product_id).first()
    if not product:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found")
    if not product.negotiation_enabled:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Negotiation is disabled for this product")
    if product.seller_id == current_user.id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Sellers cannot negotiate on their own product")
    if payload.quantity > product.stock:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Requested quantity exceeds available stock")

    neg = Negotiation(
        product_id=product.id,
        buyer_id=current_user.id,
        seller_id=product.seller_id,
        status="active",
        buyer_target_budget=payload.buyer_target_budget,
        quantity=payload.quantity,
        current_offer_price=payload.initial_offer or product.listed_price,
    )
    db.add(neg)
    db.flush()

    db.add_all([
        Participant(negotiation_id=neg.id, user_id=current_user.id, role="buyer"),
        Participant(negotiation_id=neg.id, user_id=product.seller_id, role="seller"),
    ])
    log_event(
        db,
        neg.id,
        current_user.id,
        "negotiation_started",
        f"{current_user.full_name} started a negotiation for {product.name}",
    )

    if payload.initial_offer is not None:
        submit_offer_transactional(
            db=db,
            negotiation=neg,
            product=product,
            user=current_user,
            role="buyer",
            amount=payload.initial_offer,
            quantity=payload.quantity,
        )

    if payload.initial_message:
        msg = Message(
            negotiation_id=neg.id,
            sender_id=current_user.id,
            sender_type="user",
            content=payload.initial_message,
        )
        db.add(msg)
        db.flush()
        run_ai_pipeline_for_message(db, neg, product, payload.initial_message, "buyer")

    db.commit()
    return _serialize_negotiation(_load_negotiation(db, neg.id))


@router.get("", response_model=List[NegotiationResponse])
def list_my_negotiations(
    status_filter: Optional[str] = Query(None, alias="status"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    participant_neg_ids = [
        p.negotiation_id
        for p in db.query(Participant).filter(Participant.user_id == current_user.id).all()
    ]
    query = (
        db.query(Negotiation)
        .options(
            joinedload(Negotiation.product).joinedload(Product.seller),
            joinedload(Negotiation.buyer),
            joinedload(Negotiation.seller),
            joinedload(Negotiation.participants).joinedload(Participant.user),
            joinedload(Negotiation.offers).joinedload(Offer.proposed_by),
            joinedload(Negotiation.deal),
        )
    )
    if current_user.role != "admin":
        query = query.filter(
            (Negotiation.buyer_id == current_user.id)
            | (Negotiation.seller_id == current_user.id)
            | (Negotiation.id.in_(participant_neg_ids))
        )
    if status_filter:
        query = query.filter(Negotiation.status == status_filter)
    negs = query.order_by(Negotiation.updated_at.desc()).all()
    return [_serialize_negotiation(n) for n in negs]


@router.get("/{negotiation_id}", response_model=NegotiationResponse)
def get_negotiation_room(
    negotiation_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    neg = _load_negotiation(db, negotiation_id)
    get_participant_role(db, neg, current_user)
    return _serialize_negotiation(neg)


@router.post("/{negotiation_id}/messages")
async def send_message(
    negotiation_id: int,
    payload: MessageCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    neg = _load_negotiation(db, negotiation_id)
    role = get_participant_role(db, neg, current_user)

    user_msg = Message(
        negotiation_id=neg.id,
        sender_id=current_user.id,
        sender_type="user",
        content=payload.content,
    )
    db.add(user_msg)
    db.flush()

    ai_result = None
    if neg.status == "active" and role == "buyer":
        ai_result = run_ai_pipeline_for_message(db, neg, neg.product, payload.content, role)

    db.commit()
    updated = _serialize_negotiation(_load_negotiation(db, neg.id))
    await ws_manager.broadcast(
        neg.id,
        {"event": "room_updated", "negotiation": updated.model_dump(mode="json")},
    )
    return {
        "negotiation": updated,
        "ai_analysis": {
            "intent": ai_result["intent"],
            "entities": ai_result["entities"],
            "sentiment": ai_result["sentiment"],
            "decision": ai_result["decision"],
        }
        if ai_result
        else None,
    }


@router.post("/{negotiation_id}/offers", response_model=NegotiationResponse)
async def submit_offer(
    negotiation_id: int,
    payload: OfferCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    neg = _load_negotiation(db, negotiation_id)
    role = get_participant_role(db, neg, current_user)

    submit_offer_transactional(
        db=db,
        negotiation=neg,
        product=neg.product,
        user=current_user,
        role=role,
        amount=payload.amount,
        quantity=payload.quantity,
        delivery_preference=payload.delivery_preference,
    )

    if payload.note:
        db.add(
            Message(
                negotiation_id=neg.id,
                sender_id=current_user.id,
                sender_type="user",
                content=payload.note,
            )
        )

    # If buyer submitted an offer, run deterministic AI evaluation & counter-offer guidance
    if role == "buyer":
        synthetic_msg = f"I offer ₹{payload.amount:,.0f} for {payload.quantity} unit(s)"
        if payload.delivery_preference:
            synthetic_msg += f" with delivery {payload.delivery_preference}"
        # Run decision without duplicating the buyer offer row
        from app.ai.offer_engine import compute_decision
        from app.ai.response_generator import generate_nl_response

        prev_seller = [o.amount for o in neg.offers if o.proposer_role in ("seller", "ai")]
        decision = compute_decision(
            listed_price=neg.product.listed_price,
            min_acceptable_price=neg.product.min_acceptable_price,
            buyer_offer=payload.amount,
            previous_seller_offers=prev_seller,
            round_count=neg.round_count + 1,
            max_rounds=neg.max_rounds,
            strategy=neg.product.preferred_strategy or "balanced",
            sentiment="interested",
            intent="counter_offer",
            stock=neg.product.stock,
            quantity=payload.quantity,
        )
        nl = generate_nl_response(
            decision=decision,
            product_name=neg.product.name,
            listed_price=neg.product.listed_price,
            buyer_offer=payload.amount,
            delivery_preference=payload.delivery_preference,
        )
        rec_price = decision.get("recommended_price")
        if rec_price is not None:
            neg.ai_recommended_price = float(rec_price)
        db.add(
            Message(
                negotiation_id=neg.id,
                sender_id=None,
                sender_type="ai_assistant",
                content=nl,
                detected_intent="counter_offer",
                extracted_entities={"offered_price": payload.amount, "quantity": payload.quantity},
                sentiment="interested",
            )
        )

    db.commit()
    updated = _serialize_negotiation(_load_negotiation(db, neg.id))
    await ws_manager.broadcast(
        neg.id,
        {"event": "room_updated", "negotiation": updated.model_dump(mode="json")},
    )
    return updated


@router.post("/{negotiation_id}/accept", response_model=NegotiationResponse)
async def accept_offer(
    negotiation_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    neg = _load_negotiation(db, negotiation_id)
    role = get_participant_role(db, neg, current_user)
    deal = accept_offer_transactional(db, neg, neg.product, current_user, role)
    db.add(
        Message(
            negotiation_id=neg.id,
            sender_id=None,
            sender_type="system",
            content=deal.ai_summary,
        )
    )
    db.commit()
    updated = _serialize_negotiation(_load_negotiation(db, neg.id))
    await ws_manager.broadcast(
        neg.id,
        {"event": "deal_finalized", "negotiation": updated.model_dump(mode="json")},
    )
    return updated


@router.post("/{negotiation_id}/reject", response_model=NegotiationResponse)
async def reject_offer(
    negotiation_id: int,
    close_negotiation: bool = Query(False),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    neg = _load_negotiation(db, negotiation_id)
    role = get_participant_role(db, neg, current_user)
    reject_offer_transactional(db, neg, current_user, role, close_negotiation=close_negotiation)
    db.add(
        Message(
            negotiation_id=neg.id,
            sender_id=None,
            sender_type="system",
            content=f"Offer rejected by {role}." + (" Negotiation closed." if close_negotiation else ""),
        )
    )
    db.commit()
    updated = _serialize_negotiation(_load_negotiation(db, neg.id))
    await ws_manager.broadcast(
        neg.id,
        {"event": "room_updated", "negotiation": updated.model_dump(mode="json")},
    )
    return updated


@router.get("/{negotiation_id}/history")
def get_negotiation_history(
    negotiation_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    neg = _load_negotiation(db, negotiation_id)
    get_participant_role(db, neg, current_user)
    serialized = _serialize_negotiation(neg)
    return {
        "negotiation_id": neg.id,
        "status": neg.status,
        "offers": serialized.offers,
        "events": serialized.events,
    }


@router.post("/{negotiation_id}/invite", response_model=InviteResponse, status_code=status.HTTP_201_CREATED)
def invite_collaborator(
    negotiation_id: int,
    payload: InviteCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    neg = _load_negotiation(db, negotiation_id)
    role = get_participant_role(db, neg, current_user)
    if role not in ("buyer", "seller", "admin"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only buyers or sellers can invite collaborators",
        )
    invite = CollaborationInvite(
        negotiation_id=neg.id,
        invited_by_id=current_user.id,
        invitee_email=payload.email.lower(),
    )
    db.add(invite)
    log_event(
        db,
        neg.id,
        current_user.id,
        "collaborator_invited",
        f"{current_user.full_name} invited {payload.email.lower()} as collaborator",
    )
    db.commit()
    db.refresh(invite)
    return InviteResponse(
        id=invite.id,
        negotiation_id=invite.negotiation_id,
        invitee_email=invite.invitee_email,
        token=invite.token,
        status=invite.status,
        created_at=invite.created_at,
        product_name=neg.product.name if neg.product else None,
        invited_by_name=current_user.full_name,
    )
