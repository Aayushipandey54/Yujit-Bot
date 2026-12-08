from datetime import datetime, timezone
import uuid
from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    JSON,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship

from app.core.database import Base


def utcnow():
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    full_name = Column(String(120), nullable=False)
    role = Column(String(32), nullable=False, default="buyer", index=True)  # buyer, seller, admin
    company_name = Column(String(150), nullable=True)
    phone = Column(String(40), nullable=True)
    bio = Column(Text, nullable=True)
    target_budget = Column(Float, nullable=True)
    default_strategy = Column(String(32), nullable=False, default="balanced")
    is_active = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    products = relationship("Product", back_populates="seller", cascade="all, delete-orphan")
    buyer_negotiations = relationship(
        "Negotiation", foreign_keys="Negotiation.buyer_id", back_populates="buyer"
    )
    seller_negotiations = relationship(
        "Negotiation", foreign_keys="Negotiation.seller_id", back_populates="seller"
    )


class Product(Base):
    __tablename__ = "products"
    __table_args__ = (
        CheckConstraint("listed_price > 0", name="ck_product_listed_price_positive"),
        CheckConstraint("min_acceptable_price > 0", name="ck_product_min_price_positive"),
        CheckConstraint("min_acceptable_price <= listed_price", name="ck_product_min_le_listed"),
        CheckConstraint("stock >= 0", name="ck_product_stock_nonneg"),
    )

    id = Column(Integer, primary_key=True, index=True)
    seller_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String(200), nullable=False, index=True)
    description = Column(Text, nullable=False)
    category = Column(String(80), nullable=False, index=True)
    listed_price = Column(Float, nullable=False)
    min_acceptable_price = Column(Float, nullable=False)  # NEVER expose to buyers or public APIs
    stock = Column(Integer, nullable=False, default=1)
    images = Column(JSON, nullable=False, default=list)
    negotiation_enabled = Column(Boolean, nullable=False, default=True)
    preferred_strategy = Column(String(32), nullable=False, default="balanced")  # aggressive, balanced, cooperative
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    seller = relationship("User", back_populates="products")
    negotiations = relationship("Negotiation", back_populates="product", cascade="all, delete-orphan")


class Negotiation(Base):
    __tablename__ = "negotiations"
    __table_args__ = (
        Index("ix_negotiations_buyer_status", "buyer_id", "status"),
        Index("ix_negotiations_seller_status", "seller_id", "status"),
    )

    id = Column(Integer, primary_key=True, index=True)
    product_id = Column(Integer, ForeignKey("products.id", ondelete="CASCADE"), nullable=False, index=True)
    buyer_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    seller_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    status = Column(String(32), nullable=False, default="active", index=True)  # active, accepted, rejected, cancelled
    buyer_target_budget = Column(Float, nullable=True)
    quantity = Column(Integer, nullable=False, default=1)
    current_offer_price = Column(Float, nullable=True)
    ai_recommended_price = Column(Float, nullable=True)
    round_count = Column(Integer, nullable=False, default=0)
    max_rounds = Column(Integer, nullable=False, default=8)
    invite_token = Column(String(64), unique=True, nullable=False, default=lambda: uuid.uuid4().hex)
    version = Column(Integer, nullable=False, default=1)  # Optimistic locking
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)
    closed_at = Column(DateTime(timezone=True), nullable=True)

    product = relationship("Product", back_populates="negotiations")
    buyer = relationship("User", foreign_keys=[buyer_id], back_populates="buyer_negotiations")
    seller = relationship("User", foreign_keys=[seller_id], back_populates="seller_negotiations")
    participants = relationship("Participant", back_populates="negotiation", cascade="all, delete-orphan")
    messages = relationship("Message", back_populates="negotiation", cascade="all, delete-orphan", order_by="Message.created_at")
    offers = relationship("Offer", back_populates="negotiation", cascade="all, delete-orphan", order_by="Offer.created_at")
    events = relationship("NegotiationEvent", back_populates="negotiation", cascade="all, delete-orphan", order_by="NegotiationEvent.created_at")
    deal = relationship("Deal", back_populates="negotiation", uselist=False, cascade="all, delete-orphan")


class Participant(Base):
    __tablename__ = "participants"
    __table_args__ = (
        UniqueConstraint("negotiation_id", "user_id", name="uq_participant_neg_user"),
    )

    id = Column(Integer, primary_key=True, index=True)
    negotiation_id = Column(Integer, ForeignKey("negotiations.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    role = Column(String(32), nullable=False)  # buyer, seller, collaborator, admin
    invited_by_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    joined_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    negotiation = relationship("Negotiation", back_populates="participants")
    user = relationship("User", foreign_keys=[user_id])


class CollaborationInvite(Base):
    __tablename__ = "collaboration_invites"

    id = Column(Integer, primary_key=True, index=True)
    negotiation_id = Column(Integer, ForeignKey("negotiations.id", ondelete="CASCADE"), nullable=False, index=True)
    invited_by_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    invitee_email = Column(String(255), nullable=False, index=True)
    token = Column(String(64), unique=True, nullable=False, default=lambda: uuid.uuid4().hex)
    status = Column(String(32), nullable=False, default="pending")  # pending, accepted, declined
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    negotiation = relationship("Negotiation")
    invited_by = relationship("User", foreign_keys=[invited_by_id])


class Message(Base):
    __tablename__ = "messages"

    id = Column(Integer, primary_key=True, index=True)
    negotiation_id = Column(Integer, ForeignKey("negotiations.id", ondelete="CASCADE"), nullable=False, index=True)
    sender_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    sender_type = Column(String(32), nullable=False, default="user")  # user, ai_assistant, system
    content = Column(Text, nullable=False)
    detected_intent = Column(String(64), nullable=True)
    extracted_entities = Column(JSON, nullable=True)
    sentiment = Column(String(64), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False, index=True)

    negotiation = relationship("Negotiation", back_populates="messages")
    sender = relationship("User", foreign_keys=[sender_id])


class Offer(Base):
    __tablename__ = "offers"
    __table_args__ = (
        CheckConstraint("amount > 0", name="ck_offer_amount_positive"),
    )

    id = Column(Integer, primary_key=True, index=True)
    negotiation_id = Column(Integer, ForeignKey("negotiations.id", ondelete="CASCADE"), nullable=False, index=True)
    proposed_by_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    proposer_role = Column(String(32), nullable=False)  # buyer, seller, ai
    amount = Column(Float, nullable=False)
    quantity = Column(Integer, nullable=False, default=1)
    delivery_preference = Column(String(120), nullable=True)
    status = Column(String(32), nullable=False, default="pending", index=True)  # pending, accepted, rejected, countered, superseded
    ai_action = Column(String(64), nullable=True)
    ai_reason = Column(Text, nullable=True)
    round_number = Column(Integer, nullable=False, default=1)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False, index=True)
    responded_at = Column(DateTime(timezone=True), nullable=True)

    negotiation = relationship("Negotiation", back_populates="offers")
    proposed_by = relationship("User", foreign_keys=[proposed_by_id])


class NegotiationEvent(Base):
    __tablename__ = "negotiation_events"

    id = Column(Integer, primary_key=True, index=True)
    negotiation_id = Column(Integer, ForeignKey("negotiations.id", ondelete="CASCADE"), nullable=False, index=True)
    actor_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    event_type = Column(String(64), nullable=False, index=True)
    summary = Column(Text, nullable=False)
    metadata_json = Column(JSON, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False, index=True)

    negotiation = relationship("Negotiation", back_populates="events")
    actor = relationship("User", foreign_keys=[actor_id])


class Deal(Base):
    __tablename__ = "deals"
    __table_args__ = (
        UniqueConstraint("negotiation_id", name="uq_deal_one_per_negotiation"),
        CheckConstraint("final_price > 0", name="ck_deal_final_price_positive"),
    )

    id = Column(Integer, primary_key=True, index=True)
    negotiation_id = Column(Integer, ForeignKey("negotiations.id", ondelete="CASCADE"), nullable=False, unique=True, index=True)
    product_id = Column(Integer, ForeignKey("products.id", ondelete="CASCADE"), nullable=False, index=True)
    buyer_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    seller_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    listed_price = Column(Float, nullable=False)
    initial_offer_price = Column(Float, nullable=False)
    final_price = Column(Float, nullable=False)
    quantity = Column(Integer, nullable=False, default=1)
    buyer_savings = Column(Float, nullable=False)
    seller_discount = Column(Float, nullable=False)
    discount_pct = Column(Float, nullable=False)
    rounds_count = Column(Integer, nullable=False)
    duration_seconds = Column(Integer, nullable=False, default=0)
    outcome = Column(String(32), nullable=False, default="agreed")
    ai_summary = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False, index=True)

    negotiation = relationship("Negotiation", back_populates="deal")
    product = relationship("Product")
    buyer = relationship("User", foreign_keys=[buyer_id])
    seller = relationship("User", foreign_keys=[seller_id])
