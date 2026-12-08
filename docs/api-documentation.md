# Yujit REST & WebSocket API Documentation

Interactive OpenAPI / Swagger UI is available at `/docs` when running the FastAPI backend.

## Authentication
- `POST /auth/register` — Register buyer or seller account, returns JWT + user profile.
- `POST /auth/login` — Authenticate with email & password, returns JWT + user profile.
- `GET /auth/me` — Get current authenticated user.
- `POST /auth/profile` / `PUT /auth/profile` — Update user profile and strategy preferences.

## Marketplace
- `GET /products` — Public search, category filter, price filter, negotiable-only filter, sorting. (Never returns `min_acceptable_price`.)
- `GET /products/seller/mine` — Seller-only list of own products including private `min_acceptable_price`.
- `POST /products` — Seller-only create product.
- `POST /products/upload-image` — Seller-only image upload.
- `GET /products/{id}` — Product details (private fields returned only to owning seller/admin).
- `PUT /products/{id}` — Seller-owner update product.
- `DELETE /products/{id}` — Seller-owner delete product.

## Negotiations & Collaboration
- `POST /negotiations` — Start a negotiation room on a negotiable product.
- `GET /negotiations` — List negotiations where user is buyer, seller, or collaborator.
- `GET /negotiations/{id}` — Full room state (messages, offers, events, participants, deal).
- `POST /negotiations/{id}/messages` — Post message; buyer messages trigger the AI pipeline (Intent -> Entities -> Sentiment -> Offer Engine -> NL Response) and broadcast via WebSocket.
- `POST /negotiations/{id}/offers` — Submit formal offer/counter-offer with optimistic locking.
- `POST /negotiations/{id}/accept` — Transactionally accept pending offer and generate `Deal`.
- `POST /negotiations/{id}/reject` — Reject pending offer (optional `close_negotiation=true`).
- `GET /negotiations/{id}/history` — Retrieve offers and audit events.
- `POST /negotiations/{id}/invite` — Invite collaborator by email.
- `GET /negotiations/invitations` — List pending invitations for current user.
- `POST /negotiations/invitations/{token}/accept` — Join room as collaborator.
- `POST /negotiations/simulate-strategy` — Compare Aggressive, Balanced, and Cooperative rules.

## Analytics
- `GET /analytics/buyer` — Buyer KPIs, monthly chart metrics, and completed deals.
- `GET /analytics/seller` — Seller KPIs, conversion rate, revenue, and completed deals.
- `GET /analytics/deals` — List finalized deals for current user.

## WebSocket
- `WS /ws/negotiations/{negotiation_id}?token=<JWT>` — Real-time room updates (`room_updated`, `deal_finalized`, `typing`).
