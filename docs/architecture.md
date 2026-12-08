# Yujit 2.0 — Architecture & Audit Report

## 1. Legacy Project Audit Summary
The original `Yujit-Bot` repository (preserved on branch `legacy-yujit-bot`) was a single-user Tkinter desktop chatbot (`main.py`) backed by:
- `model_bert.py`: DistilBERT (`distilbert-base-uncased`) + 3-layer MLP (`BERT_Arch`), which had a critical indentation bug (`return` inside the batch loop), a weight filename mismatch (`model.h5` vs `modelll.h5`), `max_seq_len=8`, and deprecated `transformers.AdamW`.
- `bot_responses_negotiations.py`: Stateful chatbot relying on local `.pkl` files (`data.pkl`, `user_price.pkl`, `cmp.pkl`, `number_neg.pkl`), spaCy `en_core_web_sm`, and `word2number`.
- `negociation_products_operations.py`: Pricing formula referencing a missing `products.csv` file (`nego.csv` was present instead).
- `intents_negotiation.json`: 8 basic intents (`greeting`, `id_user`, `quantity`, `id_product`, `buy`, `negociation`, `thank`, `goodbye`).

## 2. New Modular Monolithic Architecture

```
Yujit-Bot/
├── backend/
│   ├── app/
│   │   ├── api/            # REST & WebSocket routers (auth, products, negotiations, analytics, ws)
│   │   ├── ai/             # DistilBERT intent classifier, entity extractor, sentiment, offer engine, Gemini NL generator
│   │   ├── core/           # Config, SQLAlchemy DB session, bcrypt + JWT security & RBAC
│   │   ├── models/         # 8+ normalized SQLAlchemy ORM tables
│   │   ├── schemas/        # Pydantic v2 request/response schemas (strict seller floor isolation)
│   │   ├── services/       # Transactional deal finalization, optimistic locking, dev seed service
│   │   └── websocket/      # Multi-party room ConnectionManager
│   ├── alembic/            # Database schema migrations
│   └── tests/              # Pytest suite (auth, RBAC, min-price protection, AI engine)
├── frontend/
│   └── src/
│       ├── components/     # Role-aware Navbar
│       ├── context/        # AuthContext (JWT session)
│       ├── pages/          # Landing, Marketplace, ProductDetail, NegotiationRoom, Dashboards, Simulator, Profile
│       ├── services/       # Axios API client & WebSocket URL helper
│       └── types/          # TypeScript interfaces
└── docs/                   # Architecture, DB schema, API docs
```

## 3. Security & Reliability Guarantees
- **Seller Minimum Price Isolation**: `min_acceptable_price` is excluded from `ProductPublicResponse` and is never returned to buyers or public endpoints.
- **Zero Minimum-Price Violations**: `offer_engine.compute_decision` and `accept_offer_transactional` strictly enforce `price >= min_acceptable_price`.
- **Transactional Deal Finalization**: Optimistic locking (`negotiations.version`) and `UNIQUE(negotiation_id)` on `deals` prevent concurrent offer races and duplicate deal creation.
- **LLM Output Validation**: Gemini responses are validated to ensure they do not alter backend-recommended prices or leak internal pricing terms, with deterministic fallback.
