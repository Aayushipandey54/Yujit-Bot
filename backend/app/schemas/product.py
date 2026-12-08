from datetime import datetime
from typing import List, Literal, Optional
from pydantic import BaseModel, Field, model_validator


class ProductCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=200)
    description: str = Field(..., min_length=5, max_length=4000)
    category: str = Field(..., min_length=2, max_length=80)
    listed_price: float = Field(..., gt=0)
    min_acceptable_price: float = Field(..., gt=0)
    stock: int = Field(1, ge=0)
    images: List[str] = Field(default_factory=list)
    negotiation_enabled: bool = True
    preferred_strategy: Literal["aggressive", "balanced", "cooperative"] = "balanced"

    @model_validator(mode="after")
    def validate_prices(self):
        if self.min_acceptable_price > self.listed_price:
            raise ValueError("min_acceptable_price cannot exceed listed_price")
        return self


class ProductUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=2, max_length=200)
    description: Optional[str] = Field(None, min_length=5, max_length=4000)
    category: Optional[str] = Field(None, min_length=2, max_length=80)
    listed_price: Optional[float] = Field(None, gt=0)
    min_acceptable_price: Optional[float] = Field(None, gt=0)
    stock: Optional[int] = Field(None, ge=0)
    images: Optional[List[str]] = None
    negotiation_enabled: Optional[bool] = None
    preferred_strategy: Optional[Literal["aggressive", "balanced", "cooperative"]] = None


class SellerSummary(BaseModel):
    id: int
    full_name: str
    company_name: Optional[str] = None

    model_config = {"from_attributes": True}


class ProductPublicResponse(BaseModel):
    """Public / buyer-safe product schema. NEVER includes min_acceptable_price."""
    id: int
    seller_id: int
    seller: Optional[SellerSummary] = None
    name: str
    description: str
    category: str
    listed_price: float
    stock: int
    images: List[str]
    negotiation_enabled: bool
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class ProductSellerResponse(ProductPublicResponse):
    """Seller-only product schema with private minimum acceptable price & strategy."""
    min_acceptable_price: float
    preferred_strategy: str

    model_config = {"from_attributes": True}
