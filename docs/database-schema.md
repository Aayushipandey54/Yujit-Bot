# Yujit Database Schema

Normalized relational schema managed via SQLAlchemy 2.0 and Alembic (`backend/alembic/versions/`).

## Core Tables

1. **`users`**: Stores buyers, sellers, and admins (`id`, `email`, `hashed_password`, `full_name`, `role`, `company_name`, `phone`, `bio`, `target_budget`, `default_strategy`, `is_active`, timestamps).
2. **`products`**: Marketplace listings (`id`, `seller_id`, `name`, `description`, `category`, `listed_price`, `min_acceptable_price`, `stock`, `images`, `negotiation_enabled`, `preferred_strategy`, timestamps). Enforces `min_acceptable_price <= listed_price` and `stock >= 0`.
3. **`negotiations`**: Negotiation room state (`id`, `product_id`, `buyer_id`, `seller_id`, `status`, `buyer_target_budget`, `quantity`, `current_offer_price`, `ai_recommended_price`, `round_count`, `max_rounds`, `invite_token`, `version`, timestamps).
4. **`participants`**: Room membership & roles (`buyer`, `seller`, `collaborator`, `admin`) with `UNIQUE(negotiation_id, user_id)`.
5. **`collaboration_invites`**: Email-based room invitations (`negotiation_id`, `invited_by_id`, `invitee_email`, `token`, `status`).
6. **`messages`**: Room chat & AI assistant messages with `detected_intent`, `extracted_entities` (JSON), and `sentiment`.
7. **`offers`**: Structured price proposals (`proposer_role`, `amount`, `quantity`, `delivery_preference`, `status`, `ai_action`, `ai_reason`, `round_number`).
8. **`negotiation_events`**: Immutable audit trail of room actions (`negotiation_started`, `offer_submitted`, `ai_counter_offer`, `deal_accepted`, `offer_rejected`, `collaborator_joined`).
9. **`deals`**: Finalized deal intelligence (`UNIQUE(negotiation_id)`, `listed_price`, `initial_offer_price`, `final_price`, `buyer_savings`, `seller_discount`, `discount_pct`, `rounds_count`, `duration_seconds`, `ai_summary`).
