from datetime import datetime, timezone
from typing import Optional
from fastapi import HTTPException, status
from sqlalchemy import update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.ai.entity_extractor import extract_entities
from app.ai.intent_classifier import IntentClassifier
from app.ai.offer_engine import compute_decision
from app.ai.response_generator import generate_nl_response
from app.ai.sentiment_analyzer import analyze_sentiment
from app.models.models import (
    Deal,
    Message,
    Negotiation,
    NegotiationEvent,
    Offer,
    Participant,
    Product,
    User,
)


def utcnow():
    return datetime.now(timezone.utc)


def get_participant_role(db: Session, negotiation: Negotiation, user: User) -> str:
    if user.role == "admin":
        return "admin"
    if user.id == negotiation.buyer_id:
        return "buyer"
    if user.id == negotiation.seller_id:
        return "seller"
    participant = (
        db.query(Participant)
        .filter(Participant.negotiation_id == negotiation.id, Participant.user_id == user.id)
        .first()
    )
    if participant:
        return participant.role
    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="You are not a participant in this negotiation room",
    )


def log_event(
    db: Session,
    negotiation_id: int,
    actor_id: Optional[int],
    event_type: str,
    summary: str,
    metadata: Optional[dict] = None,
):
    ev = NegotiationEvent(
        negotiation_id=negotiation_id,
        actor_id=actor_id,
        event_type=event_type,
        summary=summary,
        metadata_json=metadata,
    )
    db.add(ev)


def run_ai_pipeline_for_message(
    db: Session,
    negotiation: Negotiation,
    product: Product,
    content: str,
    sender_role: str,
) -> dict:
    """Execute Intent -> Entity -> Sentiment -> Deterministic Offer Engine -> NL Response."""
    classifier = IntentClassifier.get_instance()
    intent_res = classifier.predict(content)
    intent = str(intent_res["intent"])

    entities = extract_entities(content, listed_price=product.listed_price)
    sentiment_res = analyze_sentiment(content, intent=intent)
    sentiment = str(sentiment_res["sentiment"])

    # Determine buyer offer from entities or existing negotiation state
    buyer_offer = entities.get("offered_price") or entities.get("budget")
    quantity = int(entities.get("quantity") or negotiation.quantity or 1)
    if quantity != negotiation.quantity and quantity <= product.stock:
        negotiation.quantity = quantity

    previous_seller_offers = [
        o.amount
        for o in negotiation.offers
        if o.proposer_role in ("seller", "ai")
    ]

    decision = compute_decision(
        listed_price=product.listed_price,
        min_acceptable_price=product.min_acceptable_price,
        buyer_offer=buyer_offer,
        previous_seller_offers=previous_seller_offers,
        round_count=negotiation.round_count,
        max_rounds=negotiation.max_rounds,
        strategy=product.preferred_strategy or "balanced",
        sentiment=sentiment,
        intent=intent,
        stock=product.stock,
        quantity=negotiation.quantity,
    )

    nl_reply = generate_nl_response(
        decision=decision,
        product_name=product.name,
        listed_price=product.listed_price,
        buyer_offer=buyer_offer,
        delivery_preference=entities.get("delivery_preference"),
        sentiment=sentiment,
    )

    # Save buyer offer if extracted from message
    if buyer_offer is not None and sender_role == "buyer":
        _supersede_pending_offers(db, negotiation.id)
        negotiation.round_count += 1
        negotiation.current_offer_price = buyer_offer
        buyer_offer_row = Offer(
            negotiation_id=negotiation.id,
            proposed_by_id=negotiation.buyer_id,
            proposer_role="buyer",
            amount=buyer_offer,
            quantity=negotiation.quantity,
            delivery_preference=entities.get("delivery_preference"),
            status="pending",
            round_number=negotiation.round_count,
        )
        db.add(buyer_offer_row)
        log_event(
            db,
            negotiation.id,
            negotiation.buyer_id,
            "offer_submitted",
            f"Buyer proposed ₹{buyer_offer:,.2f} via message",
            {"amount": buyer_offer, "entities": entities},
        )

    # Save AI recommended counter-offer if action is COUNTER_OFFER
    rec_price = decision.get("recommended_price")
    if rec_price is not None:
        negotiation.ai_recommended_price = float(rec_price)
        if decision["action"] == "COUNTER_OFFER" and sender_role == "buyer":
            _supersede_pending_offers(db, negotiation.id)
            negotiation.round_count += 1
            negotiation.current_offer_price = float(rec_price)
            ai_offer = Offer(
                negotiation_id=negotiation.id,
                proposed_by_id=None,
                proposer_role="ai",
                amount=float(rec_price),
                quantity=negotiation.quantity,
                delivery_preference=entities.get("delivery_preference"),
                status="pending",
                ai_action=str(decision["action"]),
                ai_reason=str(decision["reason"]),
                round_number=negotiation.round_count,
            )
            db.add(ai_offer)
            log_event(
                db,
                negotiation.id,
                None,
                "ai_counter_offer",
                f"AI recommended counter-offer of ₹{float(rec_price):,.2f}",
                {"action": decision["action"], "recommended_price": rec_price},
            )

    ai_msg = Message(
        negotiation_id=negotiation.id,
        sender_id=None,
        sender_type="ai_assistant",
        content=nl_reply,
        detected_intent=intent,
        extracted_entities=entities,
        sentiment=sentiment,
    )
    db.add(ai_msg)

    return {
        "intent": intent_res,
        "entities": entities,
        "sentiment": sentiment_res,
        "decision": decision,
        "ai_message": ai_msg,
    }


def _supersede_pending_offers(db: Session, negotiation_id: int):
    db.query(Offer).filter(
        Offer.negotiation_id == negotiation_id,
        Offer.status == "pending",
    ).update({"status": "superseded", "responded_at": utcnow()}, synchronize_session=False)


def submit_offer_transactional(
    db: Session,
    negotiation: Negotiation,
    product: Product,
    user: User,
    role: str,
    amount: float,
    quantity: int,
    delivery_preference: Optional[str] = None,
) -> Offer:
    if negotiation.status != "active":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot submit offer: negotiation is {negotiation.status}",
        )
    if role == "collaborator":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Collaborators can comment and suggest, but cannot submit formal offers",
        )
    if quantity > product.stock:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Requested quantity ({quantity}) exceeds available stock ({product.stock})",
        )
    if role == "seller" and amount < product.min_acceptable_price:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Offer violates product minimum acceptable price constraint",
        )

    # Optimistic concurrency guard on negotiation version
    expected_version = negotiation.version
    res = db.execute(
        update(Negotiation)
        .where(
            Negotiation.id == negotiation.id,
            Negotiation.version == expected_version,
            Negotiation.status == "active",
        )
        .values(
            version=expected_version + 1,
            round_count=negotiation.round_count + 1,
            current_offer_price=amount,
            quantity=quantity,
            updated_at=utcnow(),
        )
    )
    if res.rowcount == 0:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Concurrent offer detected. Please refresh and try again.",
        )

    _supersede_pending_offers(db, negotiation.id)

    offer = Offer(
        negotiation_id=negotiation.id,
        proposed_by_id=user.id,
        proposer_role=role,
        amount=round(amount, 2),
        quantity=quantity,
        delivery_preference=delivery_preference,
        status="pending",
        round_number=negotiation.round_count + 1,
    )
    db.add(offer)
    log_event(
        db,
        negotiation.id,
        user.id,
        "offer_submitted",
        f"{role.capitalize()} submitted offer of ₹{amount:,.2f} (qty: {quantity})",
        {"amount": amount, "quantity": quantity, "role": role},
    )
    db.flush()
    return offer


def accept_offer_transactional(
    db: Session,
    negotiation: Negotiation,
    product: Product,
    user: User,
    role: str,
) -> Deal:
    if negotiation.status != "active":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Negotiation is already {negotiation.status}",
        )
    if role == "collaborator":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Collaborators cannot independently finalize deals",
        )

    latest_offer = (
        db.query(Offer)
        .filter(Offer.negotiation_id == negotiation.id, Offer.status == "pending")
        .order_by(Offer.created_at.desc(), Offer.id.desc())
        .first()
    )
    if not latest_offer:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No pending offer available to accept",
        )

    # Prevent self-acceptance of one's own offer unless it's an AI offer accepted by buyer/seller
    if latest_offer.proposed_by_id == user.id and latest_offer.proposer_role != "ai":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You cannot accept your own offer; waiting for the counterparty",
        )

    # CRITICAL SECURITY CHECK: Never allow deal finalization below seller's min_acceptable_price
    if latest_offer.amount < product.min_acceptable_price:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This offer is below the seller's acceptable pricing threshold and cannot be finalized",
        )

    if product.stock < latest_offer.quantity:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Insufficient stock to finalize this deal",
        )

    expected_version = negotiation.version
    res = db.execute(
        update(Negotiation)
        .where(
            Negotiation.id == negotiation.id,
            Negotiation.version == expected_version,
            Negotiation.status == "active",
        )
        .values(
            version=expected_version + 1,
            status="accepted",
            current_offer_price=latest_offer.amount,
            closed_at=utcnow(),
            updated_at=utcnow(),
        )
    )
    if res.rowcount == 0:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Negotiation was updated concurrently. Please refresh.",
        )

    latest_offer.status = "accepted"
    latest_offer.responded_at = utcnow()
    product.stock = max(0, product.stock - latest_offer.quantity)

    # Calculate deal intelligence from actual stored records
    first_buyer_offer = (
        db.query(Offer)
        .filter(Offer.negotiation_id == negotiation.id, Offer.proposer_role == "buyer")
        .order_by(Offer.created_at.asc(), Offer.id.asc())
        .first()
    )
    initial_offer_price = first_buyer_offer.amount if first_buyer_offer else latest_offer.amount
    final_price = latest_offer.amount
    listed_price = product.listed_price
    savings = round(max(0.0, listed_price - final_price), 2)
    discount_pct = round((savings / listed_price) * 100.0, 2) if listed_price > 0 else 0.0

    created_at = negotiation.created_at
    if created_at.tzinfo is None:
        created_at = created_at.replace(tzinfo=timezone.utc)
    duration_seconds = max(1, int((utcnow() - created_at).total_seconds()))

    ai_summary = (
        f"Deal closed for {product.name} at ₹{final_price:,.2f} (listed ₹{listed_price:,.2f}) "
        f"after {negotiation.round_count} round(s). Buyer saved ₹{savings:,.2f} ({discount_pct}% discount)."
    )

    deal = Deal(
        negotiation_id=negotiation.id,
        product_id=product.id,
        buyer_id=negotiation.buyer_id,
        seller_id=negotiation.seller_id,
        listed_price=listed_price,
        initial_offer_price=initial_offer_price,
        final_price=final_price,
        quantity=latest_offer.quantity,
        buyer_savings=savings,
        seller_discount=savings,
        discount_pct=discount_pct,
        rounds_count=max(1, negotiation.round_count),
        duration_seconds=duration_seconds,
        outcome="agreed",
        ai_summary=ai_summary,
    )
    db.add(deal)
    log_event(
        db,
        negotiation.id,
        user.id,
        "deal_accepted",
        f"Deal finalized at ₹{final_price:,.2f} by {role}",
        {"final_price": final_price, "savings": savings},
    )
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A deal has already been finalized for this negotiation",
        )
    return deal


def reject_offer_transactional(
    db: Session,
    negotiation: Negotiation,
    user: User,
    role: str,
    close_negotiation: bool = False,
) -> Negotiation:
    if negotiation.status != "active":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Negotiation is already {negotiation.status}",
        )
    if role == "collaborator":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Collaborators cannot reject formal offers",
        )

    latest_offer = (
        db.query(Offer)
        .filter(Offer.negotiation_id == negotiation.id, Offer.status == "pending")
        .order_by(Offer.created_at.desc(), Offer.id.desc())
        .first()
    )
    if latest_offer:
        latest_offer.status = "rejected"
        latest_offer.responded_at = utcnow()

    if close_negotiation:
        negotiation.status = "rejected"
        negotiation.closed_at = utcnow()

    negotiation.version += 1
    log_event(
        db,
        negotiation.id,
        user.id,
        "offer_rejected",
        f"Latest offer rejected by {role}" + (" (negotiation closed)" if close_negotiation else ""),
        {"close_negotiation": close_negotiation},
    )
    db.flush()
    return negotiation
