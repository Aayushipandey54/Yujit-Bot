from app.ai.entity_extractor import extract_entities
from app.ai.intent_classifier import IntentClassifier
from app.ai.offer_engine import compute_decision, simulate_strategies
from app.ai.response_generator import _deterministic_fallback, _validate_llm_output
from app.ai.sentiment_analyzer import analyze_sentiment


def test_entity_extraction():
    text = "I can pay ₹47,000 for 2 units, but I need delivery by Friday."
    entities = extract_entities(text, listed_price=55000)
    assert entities["offered_price"] == 47000.0
    assert entities["quantity"] == 2
    assert entities["delivery_preference"] == "by Friday"


def test_sentiment_analysis():
    res = analyze_sentiment("This price is way too high and frustrating, my budget is tight.")
    assert res["sentiment"] in ("frustrated", "price_sensitive")


def test_zero_min_price_violations_across_strategies():
    listed = 55000.0
    min_price = 48500.0
    for strategy in ("aggressive", "balanced", "cooperative"):
        for buyer_offer in (10000.0, 30000.0, 46000.0, 48499.0, 48500.0, 52000.0, 55000.0):
            for rnd in range(0, 9):
                decision = compute_decision(
                    listed_price=listed,
                    min_acceptable_price=min_price,
                    buyer_offer=buyer_offer,
                    previous_seller_offers=[53000.0],
                    round_count=rnd,
                    max_rounds=8,
                    strategy=strategy,
                    sentiment="frustrated",
                    intent="counter_offer",
                    stock=10,
                    quantity=1,
                )
                if decision["recommended_price"] is not None:
                    assert decision["recommended_price"] >= min_price
                    assert decision["recommended_price"] <= listed
                if decision["action"] == "ACCEPT":
                    assert buyer_offer >= min_price


def test_strategy_simulator():
    sims = simulate_strategies(
        listed_price=55000,
        min_acceptable_price=48500,
        buyer_offer=46000,
        rounds_completed=1,
    )
    assert len(sims) == 3
    prices = {s["strategy"]: s["recommended_price"] for s in sims}
    assert prices["aggressive"] >= prices["balanced"] >= prices["cooperative"] >= 48500


def test_llm_output_validation_and_fallback():
    # Rejects response that leaks floor price or changes recommended price
    assert not _validate_llm_output("Our minimum acceptable price is 48500.", 51000)
    assert not _validate_llm_output("I can offer you 42000 today.", 51000)
    assert _validate_llm_output("We can offer ₹51,000 for this laptop.", 51000)

    fallback = _deterministic_fallback(
        action="COUNTER_OFFER",
        recommended_price=51000,
        product_name="Dell XPS 15",
        buyer_offer=46000,
        delivery_preference="by Friday",
        sentiment="price_sensitive",
    )
    assert "51,000" in fallback


def test_intent_classifier_fallback_and_bert():
    clf = IntentClassifier(load_bert=False)
    assert clf.predict("My budget is 46000")["intent"] == "budget_disclosure"
    assert clf.predict("I can pay 47000")["intent"] == "counter_offer"
    assert clf.predict("Deal, I accept")["intent"] == "acceptance"
