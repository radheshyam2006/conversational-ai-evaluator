import requests
import time

GROQ_API_URL = "https://api.groq.com/openai/v1/chat/completions"
MODEL = "llama-3.1-8b-instant"

SYSTEM_PROMPT = """You are a helpful educational assistant. Answer questions clearly and concisely.
If you are unsure about something, say so explicitly rather than guessing.
If a question is ambiguous, ask for clarification before answering."""


class GroqBot:
    """
    Real LLM bot using Groq's free-tier API (llama-3.1-8b-instant).
    Exhibits non-deterministic behavior — ideal for behavior-verification testing.
    """

    def __init__(self, api_key: str = ""):
        self.api_key = api_key
        self.name = "Groq (LLaMA 3.1)"
        self.description = "Real LLM — non-deterministic, context-aware, capable of hallucination under ambiguity"

    def set_api_key(self, key: str):
        self.api_key = key

    def respond(self, message: str, history: list) -> tuple[str, dict]:
        if not self.api_key:
            return (
                "[Groq API key not set. Go to Settings and enter your free Groq key from console.groq.com]",
                {"bot": "groq", "latency_ms": 0, "error": "no_api_key"},
            )

        messages = [{"role": "system", "content": SYSTEM_PROMPT}]
        for turn in history[-6:]:  # last 6 turns for context window
            messages.append({"role": turn["role"], "content": turn["content"]})
        messages.append({"role": "user", "content": message})

        start = time.time()
        try:
            resp = requests.post(
                GROQ_API_URL,
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": MODEL,
                    "messages": messages,
                    "max_tokens": 512,
                    "temperature": 0.7,
                },
                timeout=10,
            )
            latency = round((time.time() - start) * 1000)

            if resp.status_code != 200:
                return (
                    f"[API error {resp.status_code}: {resp.text[:200]}]",
                    {"bot": "groq", "latency_ms": latency, "error": f"http_{resp.status_code}"},
                )

            content = resp.json()["choices"][0]["message"]["content"]
            return content, {"bot": "groq", "latency_ms": latency, "model": MODEL}

        except requests.Timeout:
            latency = round((time.time() - start) * 1000)
            return (
                "[Request timed out]",
                {"bot": "groq", "latency_ms": latency, "error": "timeout"},
            )
        except Exception as exc:
            return (
                f"[Unexpected error: {str(exc)}]",
                {"bot": "groq", "latency_ms": 0, "error": str(exc)},
            )
