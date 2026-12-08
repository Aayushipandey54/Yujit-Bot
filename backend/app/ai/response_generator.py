import re
from typing import Dict, Optional

from app.core.config import settings


def generate_nl_response(
    decision: Dict[str, object],
    product_name: str,
    listed_price: float,
    buyer_offer: Optional[float] = None,
    delivery_preference: Optional[str] = None,
    sentiment: str = "interested",
) -> str:
    """
    Convert structured backend decision into a natural-language marketplace response.
    Uses Gemini API when configured, with strict backend validation and deterministic fallback.
    """
    action = str(decision.get("action", "COUNTER_OFFER"))
    recommended_price = decision.get("recommended_price")

    if settings.GEMINI_API_KEY:
        try:
            import google.generativeai as genai

            genai.configure(api_key=settings.GEMINI_API_KEY)
            model = genai.GenerativeModel("gemini-2.0-flash")
            prompt = (
                "You are Yujit, an AI marketplace negotiation assistant.\n"
                f"Product: {product_name} (Listed Price: ₹{listed_price:,.2f})\n"
                f"Buyer Offer: {f'₹{buyer_offer:,.2f}' if buyer_offer else 'None'}\n"
                f"Delivery Preference: {delivery_preference or 'Standard'}\n"
                f"Buyer Sentiment: {sentiment}\n"
                f"Backend Decision Action: {action}\n"
                f"Backend Recommended Price: {f'₹{recommended_price:,.2f}' if recommended_price else 'N/A'}\n"
                f"Reason: {decision.get('reason')}\n\n"
                "Rules:\n"
                "1. Do NOT invent or change the recommended price.\n"
                "2. NEVER mention any minimum acceptable price, cost price, or internal margin.\n"
                "3. Keep the response polite, concise (2-3 sentences), and professional.\n"
            )
            resp = model.generate_content(prompt)
            text = (resp.text or "").strip()
            if _validate_llm_output(text, recommended_price):
                return text
        except Exception:
            pass

    return _deterministic_fallback(
        action=action,
        recommended_price=recommended_price,
        product_name=product_name,
        buyer_offer=buyer_offer,
        delivery_preference=delivery_preference,
        sentiment=sentiment,
    )


def _validate_llm_output(text: str, recommended_price: Optional[float]) -> bool:
    """Ensure LLM output doesn't leak internal terms or contradict the backend price."""
    if not text or len(text) < 10 or len(text) > 1000:
        return False
    lower = text.lower()
    forbidden = ["minimum acceptable", "min_acceptable", "cost price", "floor price", "internal margin"]
    if any(term in lower for term in forbidden):
        return False
    if recommended_price is not None:
        # Check if the recommended price digits appear in the response
        int_str = str(int(round(float(recommended_price))))
        formatted = f"{int(round(float(recommended_price))):,}"
        if int_str not in text and formatted not in text:
            return False
    return True


def _deterministic_fallback(
    action: str,
    recommended_price: Optional[float],
    product_name: str,
    buyer_offer: Optional[float],
    delivery_preference: Optional[str],
    sentiment: str,
) -> str:
    delivery_note = f" We will also note your delivery preference ({delivery_preference})." if delivery_preference else ""
    empathy = "I understand you're looking for the best value. " if sentiment in ("frustrated", "price_sensitive") else ""

    if action == "ACCEPT" and recommended_price is not None:
        return (
            f"Great news! Your offer of ₹{recommended_price:,.2f} for {product_name} is within the acceptable range. "
            f"You or the seller can now confirm acceptance to finalize the deal.{delivery_note}"
        )
    if action == "COUNTER_OFFER" and recommended_price is not None:
        if buyer_offer is not None:
            return (
                f"{empathy}Thank you for your offer of ₹{buyer_offer:,.2f} on {product_name}. "
                f"Based on current pricing rules, I recommend a counter-offer of ₹{recommended_price:,.2f}.{delivery_note}"
            )
        return (
            f"{empathy}For {product_name}, we can start with an AI-recommended offer of ₹{recommended_price:,.2f}. "
            f"Let us know if this works for you or share your target price.{delivery_note}"
        )
    if action == "REJECT":
        return (
            f"We appreciate your interest in {product_name}, however the proposed terms cannot be accepted at this stage. "
            "Please submit a revised offer or review the latest counter-offer."
        )
    if action == "END_NEGOTIATION":
        return (
            f"Thank you for considering {product_name}. This negotiation has been marked for closure. "
            "Feel free to start a new negotiation anytime."
        )
    return (
        f"Thank you for your message regarding {product_name}. "
        "Please share your target price or quantity so we can prepare a tailored offer."
    )
