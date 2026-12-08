from typing import Dict, List


def analyze_sentiment(text: str, intent: str = "") -> Dict[str, object]:
    """Identify conversational buyer signals without independently dictating price."""
    lower = text.lower()
    signals: List[str] = []

    frustrated_kw = ["ridiculous", "waste of time", "too steep", "unreasonable", "frustrated", "annoying", "way too high", "never mind"]
    unwilling_kw = ["walk away", "walking away", "forget it", "i'm out", "quit", "not buying", "look elsewhere", "backing out"]
    price_sensitive_kw = ["budget", "tight", "discount", "cheaper", "afford", "lower", "expensive", "too high", "less"]
    flexible_kw = ["flexible", "meet in the middle", "open to", "can adjust", "willing to", "if delivered", "works"]
    interested_kw = ["like this", "love this", "interested", "great", "perfect", "want to buy", "need this", "ready"]

    if any(k in lower for k in unwilling_kw) or intent == "negotiation_exit":
        signals.append("unwilling_to_continue")
    if any(k in lower for k in frustrated_kw):
        signals.append("frustrated")
    if any(k in lower for k in price_sensitive_kw):
        signals.append("price_sensitive")
    if any(k in lower for k in flexible_kw):
        signals.append("flexible")
    if any(k in lower for k in interested_kw) or intent == "acceptance":
        signals.append("interested")

    if not signals:
        signals.append("interested")

    primary = signals[0]
    confidence_map = {
        "unwilling_to_continue": 0.88,
        "frustrated": 0.84,
        "price_sensitive": 0.82,
        "flexible": 0.80,
        "interested": 0.75,
    }
    return {
        "sentiment": primary,
        "confidence": confidence_map.get(primary, 0.75),
        "signals": signals,
    }
