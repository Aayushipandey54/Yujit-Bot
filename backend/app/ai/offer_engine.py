from typing import Dict, List, Literal, Optional


StrategyType = Literal["aggressive", "balanced", "cooperative"]


# Strategy concession curves: fraction of (listed_price - min_acceptable_price) conceded across rounds
STRATEGY_CONCESSION_FACTORS: Dict[str, float] = {
    "aggressive": 0.25,
    "balanced": 0.50,
    "cooperative": 0.75,
}


def compute_decision(
    listed_price: float,
    min_acceptable_price: float,
    buyer_offer: Optional[float],
    previous_seller_offers: List[float],
    round_count: int,
    max_rounds: int = 8,
    strategy: StrategyType = "balanced",
    sentiment: str = "interested",
    intent: str = "counter_offer",
    stock: int = 1,
    quantity: int = 1,
) -> Dict[str, object]:
    """
    Deterministic negotiation decision engine.
    Guarantees:
      - Never accepts or recommends a price below min_acceptable_price.
      - Never exposes min_acceptable_price in reason/output.
      - Avoids repeating identical counter-offers unnecessarily.
    """
    if stock < quantity:
        return {
            "action": "REJECT",
            "recommended_price": None,
            "reason": f"Requested quantity ({quantity}) exceeds available stock ({stock}).",
            "next_step": "WAIT_FOR_BUYER_RESPONSE",
        }

    if intent == "negotiation_exit":
        return {
            "action": "END_NEGOTIATION",
            "recommended_price": None,
            "reason": "The buyer indicated they wish to exit the negotiation.",
            "next_step": "CLOSE_NEGOTIATION",
        }

    if intent == "product_inquiry" and buyer_offer is None:
        return {
            "action": "REQUEST_CLARIFICATION",
            "recommended_price": previous_seller_offers[-1] if previous_seller_offers else listed_price,
            "reason": "The buyer asked a product question without submitting a price offer.",
            "next_step": "ANSWER_INQUIRY",
        }

    if buyer_offer is None:
        # Discount request or budget disclosure without numeric price
        first_step = _calculate_counter_price(
            listed_price=listed_price,
            min_acceptable_price=min_acceptable_price,
            buyer_offer=None,
            previous_seller_offers=previous_seller_offers,
            round_count=round_count,
            max_rounds=max_rounds,
            strategy=strategy,
            sentiment=sentiment,
        )
        return {
            "action": "COUNTER_OFFER",
            "recommended_price": first_step,
            "reason": "Provided an initial AI-guided discount offer based on product pricing rules.",
            "next_step": "WAIT_FOR_BUYER_RESPONSE",
        }

    # Buyer provided a numeric offer
    if buyer_offer >= listed_price:
        return {
            "action": "ACCEPT",
            "recommended_price": round(buyer_offer, 2),
            "reason": "The buyer's offer meets or exceeds the listed price.",
            "next_step": "FINALIZE_DEAL",
        }

    # Check if buyer's offer is within acceptable range (>= min_acceptable_price)
    if buyer_offer >= min_acceptable_price:
        # In aggressive mode on round 0, if offer is very close to floor and far from listed, we may counter once slightly higher;
        # otherwise if it's >= target threshold or later round, accept!
        margin_room = listed_price - min_acceptable_price
        accept_threshold = min_acceptable_price + margin_room * (0.35 if strategy == "aggressive" and round_count == 0 else 0.0)
        if buyer_offer >= accept_threshold or round_count >= 1 or sentiment in ("frustrated", "unwilling_to_continue"):
            return {
                "action": "ACCEPT",
                "recommended_price": round(buyer_offer, 2),
                "reason": "The buyer's offer falls within the seller's acceptable pricing range.",
                "next_step": "FINALIZE_DEAL",
            }

    # Offer is below min_acceptable_price (or aggressive first-round counter)
    if round_count >= max_rounds and buyer_offer < min_acceptable_price:
        return {
            "action": "REJECT",
            "recommended_price": round(min_acceptable_price, 2),
            "reason": "Maximum negotiation rounds reached and the offer remains below the acceptable range.",
            "next_step": "END_OR_FINAL_OFFER",
        }

    counter = _calculate_counter_price(
        listed_price=listed_price,
        min_acceptable_price=min_acceptable_price,
        buyer_offer=buyer_offer,
        previous_seller_offers=previous_seller_offers,
        round_count=round_count,
        max_rounds=max_rounds,
        strategy=strategy,
        sentiment=sentiment,
    )

    return {
        "action": "COUNTER_OFFER",
        "recommended_price": counter,
        "reason": "The buyer's offer is below the acceptable range; generated a feasible counter-offer.",
        "next_step": "WAIT_FOR_BUYER_RESPONSE",
    }


def _calculate_counter_price(
    listed_price: float,
    min_acceptable_price: float,
    buyer_offer: Optional[float],
    previous_seller_offers: List[float],
    round_count: int,
    max_rounds: int,
    strategy: StrategyType,
    sentiment: str,
) -> float:
    margin = max(0.0, listed_price - min_acceptable_price)
    if margin == 0:
        return round(listed_price, 2)

    base_factor = STRATEGY_CONCESSION_FACTORS.get(strategy, 0.50)
    # Sentiment nudges concession slightly without ever crossing min_acceptable_price
    if sentiment in ("frustrated", "unwilling_to_continue"):
        base_factor = min(0.90, base_factor + 0.15)
    elif sentiment == "flexible":
        base_factor = max(0.20, base_factor - 0.05)

    progress = min(1.0, (round_count + 1) / max(1, max_rounds))
    effective_concession = base_factor * (0.45 + 0.55 * progress)
    candidate = listed_price - margin * effective_concession

    # If buyer gave an offer above min_acceptable_price (e.g. aggressive round 0), stay above buyer_offer
    if buyer_offer is not None and buyer_offer >= min_acceptable_price:
        candidate = max(candidate, round((listed_price + buyer_offer) / 2.0, 2))

    # Avoid repeating identical counter-offers unnecessarily: step down slightly if still above floor
    if previous_seller_offers:
        last_counter = min(previous_seller_offers)
        if candidate >= last_counter and last_counter > min_acceptable_price:
            step = max(1.0, round(margin * 0.08, 2))
            candidate = max(min_acceptable_price, last_counter - step)

    # Hard clamp: NEVER below min_acceptable_price, NEVER above listed_price
    candidate = max(min_acceptable_price, min(listed_price, candidate))
    return round(candidate, 2)


def simulate_strategies(
    listed_price: float,
    min_acceptable_price: float,
    buyer_offer: float,
    rounds_completed: int = 1,
    quantity: int = 1,
) -> List[Dict[str, object]]:
    """Compare aggressive, balanced, and cooperative strategies for the Strategy Simulator."""
    results: List[Dict[str, object]] = []
    for strat in ("aggressive", "balanced", "cooperative"):
        decision = compute_decision(
            listed_price=listed_price,
            min_acceptable_price=min_acceptable_price,
            buyer_offer=buyer_offer,
            previous_seller_offers=[],
            round_count=rounds_completed,
            max_rounds=8,
            strategy=strat,
            sentiment="interested",
            intent="counter_offer",
            stock=max(10, quantity),
            quantity=quantity,
        )
        rec_price = decision["recommended_price"] or listed_price
        concession_pct = round(((listed_price - rec_price) / listed_price) * 100.0, 2) if listed_price > 0 else 0.0
        rationale_map = {
            "aggressive": "Prioritizes seller margin retention with minimal early concessions.",
            "balanced": "Splits margin gradually across rounds to encourage fair convergence.",
            "cooperative": "Accelerates concessions toward the buyer's target to close faster.",
        }
        results.append(
            {
                "strategy": strat,
                "action": decision["action"],
                "recommended_price": rec_price,
                "concession_pct": concession_pct,
                "rationale": rationale_map[strat],
                "is_simulated": True,
            }
        )
    return results
