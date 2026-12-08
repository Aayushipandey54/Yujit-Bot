from typing import List
from pydantic import BaseModel
from app.schemas.negotiation import DealResponse


class MonthlyMetric(BaseModel):
    period: str
    deals_count: int
    total_volume: float
    total_savings_or_discount: float


class BuyerAnalyticsResponse(BaseModel):
    total_negotiations: int
    ongoing_negotiations: int
    successful_deals: int
    average_savings: float
    total_savings: float
    average_discount_pct: float
    average_rounds: float
    monthly_metrics: List[MonthlyMetric]
    recent_deals: List[DealResponse]


class SellerAnalyticsResponse(BaseModel):
    total_products_listed: int
    incoming_negotiations: int
    ongoing_negotiations: int
    successful_deals: int
    deal_conversion_rate: float
    average_selling_price: float
    average_discount_offered: float
    total_revenue: float
    monthly_metrics: List[MonthlyMetric]
    recent_deals: List[DealResponse]
