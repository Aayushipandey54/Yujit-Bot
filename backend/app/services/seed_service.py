from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.models.models import Product, User


def seed_demo_data(db: Session) -> dict:
    """
    Clearly labelled development/demo seed data so the marketplace is immediately testable.
    Idempotent: skips if users already exist.
    """
    if db.query(User).count() > 0:
        return {"seeded": False, "message": "Database already contains users"}

    seller = User(
        email="seller@yujit.demo",
        hashed_password=hash_password("Seller@123"),
        full_name="Aarav Tech Store",
        role="seller",
        company_name="Aarav Electronics Pvt Ltd",
        default_strategy="balanced",
    )
    buyer = User(
        email="buyer@yujit.demo",
        hashed_password=hash_password("Buyer@123"),
        full_name="Priya Sharma",
        role="buyer",
        target_budget=48000.0,
        default_strategy="balanced",
    )
    collaborator = User(
        email="advisor@yujit.demo",
        hashed_password=hash_password("Advisor@123"),
        full_name="Rohan Mehta (Procurement Advisor)",
        role="buyer",
        default_strategy="cooperative",
    )
    db.add_all([seller, buyer, collaborator])
    db.flush()

    demo_products = [
        Product(
            seller_id=seller.id,
            name="Dell XPS 15 Business Laptop",
            description="Intel Core i7 13th Gen, 16GB RAM, 512GB NVMe SSD, 15.6-inch FHD+ Anti-Glare Display. Includes 1-year manufacturer warranty.",
            category="Laptops",
            listed_price=55000.0,
            min_acceptable_price=48500.0,
            stock=12,
            images=["https://images.unsplash.com/photo-1593642632559-0c6d3fc62b89?w=800&auto=format&fit=crop"],
            negotiation_enabled=True,
            preferred_strategy="balanced",
        ),
        Product(
            seller_id=seller.id,
            name="Sony WH-1000XM5 Wireless Headphones",
            description="Industry-leading noise cancellation, 30-hour battery life, multipoint Bluetooth connection, studio-grade audio.",
            category="Audio",
            listed_price=28000.0,
            min_acceptable_price=23500.0,
            stock=25,
            images=["https://images.unsplash.com/photo-1618366712010-f4ae9c647dcb?w=800&auto=format&fit=crop"],
            negotiation_enabled=True,
            preferred_strategy="cooperative",
        ),
        Product(
            seller_id=seller.id,
            name="LG UltraGear 27\" QHD Gaming Monitor",
            description="27-inch Nano IPS, 165Hz refresh rate, 1ms response time, HDR10, height-adjustable ergonomic stand.",
            category="Monitors",
            listed_price=32000.0,
            min_acceptable_price=27500.0,
            stock=8,
            images=["https://images.unsplash.com/photo-1527443224154-c4a3942d3acf?w=800&auto=format&fit=crop"],
            negotiation_enabled=True,
            preferred_strategy="aggressive",
        ),
        Product(
            seller_id=seller.id,
            name="Keychron Q1 Pro Mechanical Keyboard",
            description="Full CNC aluminum wireless custom mechanical keyboard, QMK/VIA support, hot-swappable tactile switches.",
            category="Accessories",
            listed_price=18500.0,
            min_acceptable_price=15500.0,
            stock=15,
            images=["https://images.unsplash.com/photo-1595225476474-87563907a212?w=800&auto=format&fit=crop"],
            negotiation_enabled=True,
            preferred_strategy="balanced",
        ),
    ]
    db.add_all(demo_products)
    db.commit()
    return {"seeded": True, "products_created": len(demo_products)}
