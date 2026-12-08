from collections import defaultdict
from typing import List
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session, joinedload

from app.core.database import get_db
from app.core.security import get_current_user, require_role
from app.models.models import Deal, Negotiation, Product, User
from app.schemas.analytics import BuyerAnalyticsResponse, MonthlyMetric, SellerAnalyticsResponse
from app.schemas.negotiation import DealResponse

router = APIRouter(prefix="/analytics", tags=["Analytics"])


def _deal_to_schema(deal: Deal) -> DealResponse:
    return DealResponse(
        id=deal.id,
        negotiation_id=deal.negotiation_id,
        product_id=deal.product_id,
        product_name=deal.product.name if deal.product else None,
        buyer_id=deal.buyer_id,
        seller_id=deal.seller_id,
        listed_price=deal.listed_price,
        initial_offer_price=deal.initial_offer_price,
        final_price=deal.final_price,
        quantity=deal.quantity,
        buyer_savings=deal.buyer_savings,
        seller_discount=deal.seller_discount,
        discount_pct=deal.discount_pct,
        rounds_count=deal.rounds_count,
        duration_seconds=deal.duration_seconds,
        outcome=deal.outcome,
        ai_summary=deal.ai_summary,
        created_at=deal.created_at,
    )


def _aggregate_monthly(deals: List[Deal], use_savings: bool = True) -> List[MonthlyMetric]:
    buckets = defaultdict(lambda: {"count": 0, "volume": 0.0, "delta": 0.0})
    for d in deals:
        period = d.created_at.strftime("%Y-%m")
        buckets[period]["count"] += 1
        buckets[period]["volume"] += d.final_price * d.quantity
        buckets[period]["delta"] += (d.buyer_savings if use_savings else d.seller_discount) * d.quantity

    return [
        MonthlyMetric(
            period=k,
            deals_count=v["count"],
            total_volume=round(v["volume"], 2),
            total_savings_or_discount=round(v["delta"], 2),
        )
        for k, v in sorted(buckets.items())
    ]


@router.get("/buyer", response_model=BuyerAnalyticsResponse)
def get_buyer_analytics(
    current_user: User = Depends(require_role("buyer", "admin")),
    db: Session = Depends(get_db),
):
    negotiations = db.query(Negotiation).filter(Negotiation.buyer_id == current_user.id).all()
    deals = (
        db.query(Deal)
        .options(joinedload(Deal.product))
        .filter(Deal.buyer_id == current_user.id)
        .order_by(Deal.created_at.desc())
        .all()
    )

    total_neg = len(negotiations)
    ongoing = sum(1 for n in negotiations if n.status == "active")
    successful = len(deals)
    total_savings = round(sum(d.buyer_savings * d.quantity for d in deals), 2)
    avg_savings = round(sum(d.buyer_savings for d in deals) / successful, 2) if successful else 0.0
    avg_discount_pct = round(sum(d.discount_pct for d in deals) / successful, 2) if successful else 0.0
    avg_rounds = round(sum(d.rounds_count for d in deals) / successful, 2) if successful else 0.0

    return BuyerAnalyticsResponse(
        total_negotiations=total_neg,
        ongoing_negotiations=ongoing,
        successful_deals=successful,
        average_savings=avg_savings,
        total_savings=total_savings,
        average_discount_pct=avg_discount_pct,
        average_rounds=avg_rounds,
        monthly_metrics=_aggregate_monthly(deals, use_savings=True),
        recent_deals=[_deal_to_schema(d) for d in deals[:10]],
    )


@router.get("/seller", response_model=SellerAnalyticsResponse)
def get_seller_analytics(
    current_user: User = Depends(require_role("seller", "admin")),
    db: Session = Depends(get_db),
):
    products_count = db.query(Product).filter(Product.seller_id == current_user.id).count()
    negotiations = db.query(Negotiation).filter(Negotiation.seller_id == current_user.id).all()
    deals = (
        db.query(Deal)
        .options(joinedload(Deal.product))
        .filter(Deal.seller_id == current_user.id)
        .order_by(Deal.created_at.desc())
        .all()
    )

    total_neg = len(negotiations)
    ongoing = sum(1 for n in negotiations if n.status == "active")
    successful = len(deals)
    conversion = round((successful / total_neg) * 100.0, 2) if total_neg else 0.0
    avg_selling = round(sum(d.final_price for d in deals) / successful, 2) if successful else 0.0
    avg_discount = round(sum(d.seller_discount for d in deals) / successful, 2) if successful else 0.0
    total_revenue = round(sum(d.final_price * d.quantity for d in deals), 2)

    return SellerAnalyticsResponse(
        total_products_listed=products_count,
        incoming_negotiations=total_neg,
        ongoing_negotiations=ongoing,
        successful_deals=successful,
        deal_conversion_rate=conversion,
        average_selling_price=avg_selling,
        average_discount_offered=avg_discount,
        total_revenue=total_revenue,
        monthly_metrics=_aggregate_monthly(deals, use_savings=False),
        recent_deals=[_deal_to_schema(d) for d in deals[:10]],
    )


@router.get("/deals", response_model=List[DealResponse])
def list_my_deals(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    deals = (
        db.query(Deal)
        .options(joinedload(Deal.product))
        .filter((Deal.buyer_id == current_user.id) | (Deal.seller_id == current_user.id))
        .order_by(Deal.created_at.desc())
        .all()
    )
    return [_deal_to_schema(d) for d in deals]
