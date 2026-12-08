import math
import re
from typing import Any, Dict, List, Optional


def _parse_amount(raw: str, has_k: bool = False) -> Optional[float]:
    try:
        cleaned = raw.replace(",", "").strip()
        val = float(cleaned)
        if has_k:
            val *= 1000.0
        if not math.isfinite(val) or val <= 0 or val > 1e9:
            return None
        return round(val, 2)
    except Exception:
        return None


def extract_entities(text: str, listed_price: Optional[float] = None) -> Dict[str, Any]:
    """Extract and validate structured negotiation entities from user text."""
    lower = text.lower()
    entities: Dict[str, Any] = {}

    # 1. Quantity extraction (before price so "3 units" isn't confused with price)
    qty_match = re.search(
        r"\b(?:qty|quantity|need|want|buy|order)\s*(?:of|:)?\s*(\d{1,4})\b|\b(\d{1,4})\s*(?:units?|pieces?|pcs|items?|laptops?)\b",
        lower,
    )
    if qty_match:
        qty_str = qty_match.group(1) or qty_match.group(2)
        qty_val = int(qty_str)
        if 1 <= qty_val <= 10000:
            entities["quantity"] = qty_val

    # 2. Budget vs Offered Price extraction
    # Match currency/number patterns like ₹47,000, Rs. 47000, 47k, 47000
    budget_match = re.search(
        r"(?:budget|afford|spend(?:ing)?\s+limit|at\s+most|capped\s+at|upper\s+limit|under)[^0-9]{0,20}(?:₹|rs\.?|inr|\$)?\s*(\d[\d,]*(?:\.\d+)?)\s*(k)?\b",
        lower,
    )
    if budget_match:
        val = _parse_amount(budget_match.group(1), bool(budget_match.group(2)))
        if val is not None:
            entities["budget"] = val

    offer_match = re.search(
        r"(?:offer|pay|propose|counter(?:\s*offer)?|take|close\s+at|meet\s+at|make\s+it|how\s+about|what\s+about)[^0-9]{0,20}(?:₹|rs\.?|inr|\$)?\s*(\d[\d,]*(?:\.\d+)?)\s*(k)?\b",
        lower,
    )
    if offer_match:
        val = _parse_amount(offer_match.group(1), bool(offer_match.group(2)))
        if val is not None:
            entities["offered_price"] = val
    elif "budget" not in entities:
        # Generic currency-prefixed number or standalone large number (>= 100)
        currency_match = re.search(
            r"(?:₹|rs\.?|inr|\$)\s*(\d[\d,]*(?:\.\d+)?)\s*(k)?\b",
            lower,
        )
        if currency_match:
            val = _parse_amount(currency_match.group(1), bool(currency_match.group(2)))
            if val is not None:
                entities["offered_price"] = val
        else:
            # Check standalone numbers like "47000" or "47k" not tied to quantity/days
            for m in re.finditer(r"\b(\d[\d,]*(?:\.\d+)?)\s*(k)?\b", lower):
                val = _parse_amount(m.group(1), bool(m.group(2)))
                if val is not None and val >= 100:
                    # Avoid treating quantity or hours as price
                    if entities.get("quantity") != int(val):
                        entities["offered_price"] = val
                        break

    # Sanity check against listed_price if provided (reject obvious noise like 0.01 or 1000x listed)
    for key in ("offered_price", "budget"):
        if key in entities and listed_price and listed_price > 0:
            if entities[key] > listed_price * 5:
                del entities[key]

    # 3. Delivery preference extraction
    delivery_patterns = [
        r"\b((?:by|before|on)\s+(?:monday|tuesday|wednesday|thursday|friday|saturday|sunday|tomorrow|today|this\s+weekend|next\s+week))\b",
        r"\b(within\s+\d+\s+(?:hours?|days?|weeks?))\b",
        r"\b(express\s+delivery|same[\s-]day\s+delivery|overnight\s+shipping)\b",
    ]
    for pat in delivery_patterns:
        dm = re.search(pat, lower)
        if dm:
            # Preserve clean capitalization for day names
            raw_pref = dm.group(1).strip()
            entities["delivery_preference"] = re.sub(
                r"\b(monday|tuesday|wednesday|thursday|friday|saturday|sunday)\b",
                lambda m: m.group(1).capitalize(),
                raw_pref,
            )
            break

    # 4. Time constraints
    time_match = re.search(r"\b(urgent|asap|immediately|right\s+now|today|by\s+tomorrow|within\s+\d+\s+hours?)\b", lower)
    if time_match:
        entities["time_constraints"] = time_match.group(1).strip()

    # 5. Product requirements
    req_keywords = ["warranty", "gst", "invoice", "brand new", "sealed", "original box", "charger", "accessories"]
    found_reqs: List[str] = [kw for kw in req_keywords if kw in lower]
    if found_reqs:
        entities["product_requirements"] = found_reqs

    return entities
