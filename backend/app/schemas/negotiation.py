from datetime import datetime
from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, EmailStr, Field

from app.schemas.product import ProductPublicResponse


class ParticipantResponse(BaseModel):
    id: int
    user_id: int
    role: str
    full_name: str
    email: str
    joined_at: datetime


class MessageCreate(BaseModel):
    content: str = Field(..., min_length=1, max_length=2000)


class MessageResponse(BaseModel):
    id: int
    negotiation_id: int
    sender_id: Optional[int] = None
    sender_name: Optional[str] = None
    sender_role: Optional[str] = None
    sender_type: str
    content: str
    detected_intent: Optional[str] = None
    extracted_entities: Optional[Dict[str, Any]] = None
    sentiment: Optional[str] = None
    created_at: datetime


class OfferCreate(BaseModel):
    amount: float = Field(..., gt=0)
    quantity: int = Field(1, ge=1)
    delivery_preference: Optional[str] = Field(None, max_length=120)
    note: Optional[str] = Field(None, max_length=500)


class OfferResponse(BaseModel):
    id: int
    negotiation_id: int
    proposed_by_id: Optional[int] = None
    proposer_name: Optional[str] = None
    proposer_role: str
    amount: float
    quantity: int
    delivery_preference: Optional[str] = None
    status: str
    ai_action: Optional[str] = None
    ai_reason: Optional[str] = None
    round_number: int
    created_at: datetime
    responded_at: Optional[datetime] = None


class NegotiationEventResponse(BaseModel):
    id: int
    negotiation_id: int
    actor_id: Optional[int] = None
    event_type: str
    summary: str
    metadata_json: Optional[Dict[str, Any]] = None
    created_at: datetime


class DealResponse(BaseModel):
    id: int
    negotiation_id: int
    product_id: int
    product_name: Optional[str] = None
    buyer_id: int
    seller_id: int
    listed_price: float
    initial_offer_price: float
    final_price: float
    quantity: int
    buyer_savings: float
    seller_discount: float
    discount_pct: float
    rounds_count: int
    duration_seconds: int
    outcome: str
    ai_summary: str
    created_at: datetime


class NegotiationCreate(BaseModel):
    product_id: int
    buyer_target_budget: Optional[float] = Field(None, gt=0)
    quantity: int = Field(1, ge=1)
    initial_offer: Optional[float] = Field(None, gt=0)
    initial_message: Optional[str] = Field(None, max_length=2000)


class NegotiationResponse(BaseModel):
    id: int
    product_id: int
    product: Optional[ProductPublicResponse] = None
    buyer_id: int
    buyer_name: Optional[str] = None
    seller_id: int
    seller_name: Optional[str] = None
    status: str
    buyer_target_budget: Optional[float] = None
    quantity: int
    current_offer_price: Optional[float] = None
    ai_recommended_price: Optional[float] = None
    round_count: int
    max_rounds: int
    invite_token: str
    created_at: datetime
    updated_at: datetime
    closed_at: Optional[datetime] = None
    participants: List[ParticipantResponse] = []
    messages: List[MessageResponse] = []
    offers: List[OfferResponse] = []
    events: List[NegotiationEventResponse] = []
    deal: Optional[DealResponse] = None


class InviteCreate(BaseModel):
    email: EmailStr


class InviteResponse(BaseModel):
    id: int
    negotiation_id: int
    invitee_email: str
    token: str
    status: str
    created_at: datetime
    product_name: Optional[str] = None
    invited_by_name: Optional[str] = None


class StrategySimulationRequest(BaseModel):
    listed_price: float = Field(..., gt=0)
    min_acceptable_price: float = Field(..., gt=0)
    buyer_offer: float = Field(..., gt=0)
    rounds_completed: int = Field(1, ge=0, le=20)
    quantity: int = Field(1, ge=1)


class StrategySimulationOutcome(BaseModel):
    strategy: Literal["aggressive", "balanced", "cooperative"]
    action: str
    recommended_price: Optional[float] = None
    concession_pct: float
    rationale: str
    is_simulated: bool = True
