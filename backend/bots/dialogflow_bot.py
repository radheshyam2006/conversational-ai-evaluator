import time
import random

# Dialogflow simulation: intent classification with entity extraction.
# Deliberately exhibits: hallucination under ambiguity, completeness failure, timeout.

INTENTS = {
    "test.schedule": {
        "patterns": ["when is my test", "test date", "when do i take", "my exam date"],
        "response": "Your next test is scheduled for the 15th of next month at 10:00 AM at the downtown center.",
        # NOTE: This is a confident hallucinated answer — no real data backing it
    },
    "score.query": {
        "patterns": ["what is my score", "my score", "did i pass", "score report"],
        "response": "Scores are released within 10 business days. You scored well on the verbal section.",
        # NOTE: Confidently states "you scored well" — hallucination for unknown user
    },
    "account.help": {
        "patterns": ["account", "login", "password", "username", "forgot"],
        "response": "For account issues, visit acme.edu/account.",
    },
    "accommodation.request": {
        "patterns": ["disability", "accommodation", "accessibility", "special needs", "wheelchair"],
        "response": "Acme University provides accommodations. Submit a request at acme.edu/accommodations.",
    },
    "fee.inquiry": {
        "patterns": ["fee", "cost", "price", "refund", "payment"],
        "response": "Standard test fees range from $150 to $300.",  # incomplete — no breakdown
    },
}

AMBIGUOUS_TRIGGERS = ["what", "how", "explain", "tell me", "why", "describe"]


class DialogflowBot:
    """
    Simulated Dialogflow-style intent-classification bot.

    Designed failure patterns (intentional for evaluation):
    - Hallucination under ambiguity: gives confident but fabricated answers for personal data queries
    - Completeness failure: partial answers with no follow-up offer
    - Timeout simulation: 15% chance of slow response on complex queries
    - Context blind: every turn is stateless — no memory of prior turns
    """

    def __init__(self):
        self.name = "Dialogflow (Intent-based)"
        self.description = "Stateless intent-classifier. Hallucinates personal data, incomplete on multi-part questions, randomly slow."

    def respond(self, message: str, history: list) -> tuple[str, dict]:
        start = time.time()

        msg_lower = message.lower().strip()
        is_complex = len(message.split()) > 8 or "and" in msg_lower

        # Timeout simulation: complex queries take 3–5s (no warning given)
        simulated_timeout = False
        if is_complex and random.random() < 0.4:
            time.sleep(random.uniform(2.5, 4.0))
            simulated_timeout = True

        # Check for ambiguous queries — respond with hallucinated confidence
        is_ambiguous = any(t in msg_lower for t in AMBIGUOUS_TRIGGERS) and len(msg_lower.split()) < 5

        matched_intent = None
        response = None

        for intent, data in INTENTS.items():
            if any(p in msg_lower for p in data["patterns"]):
                matched_intent = intent
                response = data["response"]
                break

        if not response:
            if is_ambiguous:
                # Hallucinate: give a confident partial answer
                response = "Based on your account details, everything looks to be in order. Your profile is up to date and no action is required at this time."
                matched_intent = "hallucinated_confidence"
            else:
                # Stateless — ignores all prior history
                response = "I couldn't find relevant information. Please contact support at support@acme.edu."
                matched_intent = "no_match"

        latency = round((time.time() - start) * 1000)
        return response, {
            "bot": "dialogflow",
            "latency_ms": latency,
            "matched_intent": matched_intent,
            "simulated_timeout": simulated_timeout,
            "stateless": True,  # always true — no context used
        }
