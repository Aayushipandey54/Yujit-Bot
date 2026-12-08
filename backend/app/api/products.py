import os
import uuid
from pathlib import Path
from typing import List, Optional
from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from sqlalchemy.orm import Session, joinedload

from app.core.config import settings
from app.core.database import get_db
from app.core.security import get_current_user, get_optional_user, require_role
from app.models.models import Product, User
from app.schemas.product import (
    ProductCreate,
    ProductPublicResponse,
    ProductSellerResponse,
    ProductUpdate,
)

router = APIRouter(prefix="/products", tags=["Marketplace"])


@router.get("", response_model=List[ProductPublicResponse])
def list_products(
    search: Optional[str] = Query(None, max_length=120),
    category: Optional[str] = Query(None, max_length=80),
    min_price: Optional[float] = Query(None, ge=0),
    max_price: Optional[float] = Query(None, ge=0),
    negotiable_only: bool = Query(False),
    sort_by: str = Query("newest", pattern="^(newest|price_asc|price_desc|name)$"),
    db: Session = Depends(get_db),
):
    query = db.query(Product).options(joinedload(Product.seller))

    if search:
        term = f"%{search.strip()}%"
        query = query.filter((Product.name.ilike(term)) | (Product.description.ilike(term)))
    if category and category.lower() != "all":
        query = query.filter(Product.category.ilike(category.strip()))
    if min_price is not None:
        query = query.filter(Product.listed_price >= min_price)
    if max_price is not None:
        query = query.filter(Product.listed_price <= max_price)
    if negotiable_only:
        query = query.filter(Product.negotiation_enabled == True)

    if sort_by == "price_asc":
        query = query.order_by(Product.listed_price.asc())
    elif sort_by == "price_desc":
        query = query.order_by(Product.listed_price.desc())
    elif sort_by == "name":
        query = query.order_by(Product.name.asc())
    else:
        query = query.order_by(Product.created_at.desc())

    return [ProductPublicResponse.model_validate(p) for p in query.all()]


@router.get("/seller/mine", response_model=List[ProductSellerResponse])
def list_my_products(
    current_user: User = Depends(require_role("seller", "admin")),
    db: Session = Depends(get_db),
):
    products = (
        db.query(Product)
        .options(joinedload(Product.seller))
        .filter(Product.seller_id == current_user.id)
        .order_by(Product.created_at.desc())
        .all()
    )
    return [ProductSellerResponse.model_validate(p) for p in products]


@router.post("/upload-image")
async def upload_product_image(
    file: UploadFile = File(...),
    current_user: User = Depends(require_role("seller", "admin")),
):
    allowed_ext = {".jpg", ".jpeg", ".png", ".webp", ".gif"}
    ext = Path(file.filename or "image.png").suffix.lower()
    if ext not in allowed_ext:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unsupported image format. Allowed: jpg, jpeg, png, webp, gif",
        )
    os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
    filename = f"{uuid.uuid4().hex}{ext}"
    dest = Path(settings.UPLOAD_DIR) / filename
    content = await file.read()
    if len(content) > 5 * 1024 * 1024:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Image size must not exceed 5MB",
        )
    with open(dest, "wb") as f:
        f.write(content)
    return {"url": f"/uploads/{filename}"}


@router.post("", response_model=ProductSellerResponse, status_code=status.HTTP_201_CREATED)
def create_product(
    payload: ProductCreate,
    current_user: User = Depends(require_role("seller", "admin")),
    db: Session = Depends(get_db),
):
    product = Product(
        seller_id=current_user.id,
        name=payload.name,
        description=payload.description,
        category=payload.category,
        listed_price=payload.listed_price,
        min_acceptable_price=payload.min_acceptable_price,
        stock=payload.stock,
        images=payload.images,
        negotiation_enabled=payload.negotiation_enabled,
        preferred_strategy=payload.preferred_strategy,
    )
    db.add(product)
    db.commit()
    db.refresh(product)
    return ProductSellerResponse.model_validate(product)


@router.get("/{product_id}")
def get_product(
    product_id: int,
    current_user: Optional[User] = Depends(get_optional_user),
    db: Session = Depends(get_db),
):
    product = (
        db.query(Product)
        .options(joinedload(Product.seller))
        .filter(Product.id == product_id)
        .first()
    )
    if not product:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found")

    # CRITICAL: Only the owning seller or admin sees min_acceptable_price
    if current_user and (current_user.id == product.seller_id or current_user.role == "admin"):
        return ProductSellerResponse.model_validate(product)
    return ProductPublicResponse.model_validate(product)


@router.put("/{product_id}", response_model=ProductSellerResponse)
def update_product(
    product_id: int,
    payload: ProductUpdate,
    current_user: User = Depends(require_role("seller", "admin")),
    db: Session = Depends(get_db),
):
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found")
    if product.seller_id != current_user.id and current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only modify your own products",
        )

    update_data = payload.model_dump(exclude_unset=True)
    new_listed = update_data.get("listed_price", product.listed_price)
    new_min = update_data.get("min_acceptable_price", product.min_acceptable_price)
    if new_min > new_listed:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="min_acceptable_price cannot exceed listed_price",
        )

    for field, value in update_data.items():
        setattr(product, field, value)

    db.commit()
    db.refresh(product)
    return ProductSellerResponse.model_validate(product)


@router.delete("/{product_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_product(
    product_id: int,
    current_user: User = Depends(require_role("seller", "admin")),
    db: Session = Depends(get_db),
):
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found")
    if product.seller_id != current_user.id and current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only delete your own products",
        )
    db.delete(product)
    db.commit()
    return None
