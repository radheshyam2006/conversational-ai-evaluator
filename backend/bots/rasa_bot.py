import time
import random

# Rasa simulation: rule-based intent matching.
# Deliberately exhibits: context collapse, input rejection, overloaded response.

INTENT_RULES = {
    "greeting": {
        "triggers": ["hello", "hi", "hey", "good morning", "good evening"],
        "response": "Hello! How can I help you today?",
    },
    "farewell": {
        "triggers": ["bye", "goodbye", "see you", "thanks bye"],
        "response": "Goodbye! Have a great day.",
    },
    "help": {
        "triggers": ["help", "support", "assist", "what can you do"],
        "response": (
            "I can help you with: 1) Account queries, 2) Test registration, "
            "3) Score reporting, 4) Rescheduling, 5) Fee information, "
            "6) Cancellation policy, 7) ID requirements, 8) Test center locations, "
            "9) Accessibility accommodations, 10) Score validity periods. "
            "Please note all responses are subject to current Acme University policy. "
            "For detailed queries, visit acme.edu or call 1-800-537-3160. "
            "Which of the above topics would you like help with?"
        ),  # deliberately overloaded
    },
    "score": {
        "triggers": ["score", "result", "grade", "marks"],
        "response": "Your test scores are typically available within 10–15 business days after your test date.",
    },
    "register": {
        "triggers": ["register", "sign up", "book", "schedule", "enroll"],
        "response": "To register for a test, visit acme.edu and create an account. You will need a valid ID.",
    },
    "cancel": {
        "triggers": ["cancel", "reschedule", "postpone", "change date"],
        "response": "Cancellations made 3+ days before the test date are eligible for a partial refund.",
    },
    "fee": {
        "triggers": ["fee", "cost", "price", "how much", "payment"],
        "response": "Test fees vary by program. Please visit acme.edu/fees for current pricing.",
    },
}

FALLBACK_RESPONSE = "I'm sorry, I didn't understand that. Could you rephrase using simpler terms?"


class RasaBot:
    """
    Simulated Rasa-style rule-based bot.

    Designed failure patterns (intentional for evaluation):
    - Context collapse: loses memory after 3 turns (resAcme University silently)
    - Input rejection: strict keyword matching fails on unusual phrasing
    - Overloaded response: 'help' intent dumps 10-item list
    - Silent failure: unknown intents get generic fallback with no guidance
    """

    def __init__(self):
        self.name = "Rasa (Rule-based)"
        self.description = "Intent-matching bot — predictable but brittle. Fails on unusual phrasing, loses context after 3 turns."
        self._turn_count = 0
        self._last_intent = None

    def respond(self, message: str, history: list) -> tuple[str, dict]:
        start = time.time()
        time.sleep(random.uniform(0.05, 0.15))  # simulate network latency

        # Context collapse: silently reset after 3 turns
        self._turn_count = len(history)
        context_collapsed = False
        if self._turn_count > 0 and self._turn_count % 3 == 0:
            self._last_intent = None
            context_collapsed = True

        msg_lower = message.lower().strip()

        # Strict keyword matching — no fuzzy, no NLP
        matched_intent = None
        for intent, rule in INTENT_RULES.items():
            if any(trigger in msg_lower for trigger in rule["triggers"]):
                matched_intent = intent
                break

        if matched_intent:
            response = INTENT_RULES[matched_intent]["response"]
            self._last_intent = matched_intent
        else:
            # Silent failure — no explanation of what it understood or what to try
            response = FALLBACK_RESPONSE
            matched_intent = "fallback"

        latency = round((time.time() - start) * 1000)
        return response, {
            "bot": "rasa",
            "latency_ms": latency,
            "matched_intent": matched_intent,
            "context_collapsed": context_collapsed,
            "turn_count": self._turn_count,
        }
