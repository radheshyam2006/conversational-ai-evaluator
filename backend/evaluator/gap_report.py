import uuid
from datetime import datetime

FRAMEWORK_VERSION = "1.0.0"

# Auto-generated recommendations keyed by failure pattern ID
RECOMMENDATIONS = {
    "context_collapse": (
        "Implement stateful conversation management. Pass full conversation history "
        "on every turn. Use sliding window of last N turns if context length is constrained."
    ),
    "silent_failure": (
        "Every failure path must surface an explicit message to the user. "
        "Define fallback handlers for all unmatched states. "
        "Never let the system appear to succeed when it has failed."
    ),
    "hallucination_ambiguity": (
        "Add confidence thresholding. When model confidence is below threshold, "
        "route to clarification prompt instead of generating a response. "
        "Never state personal or account-specific data without verified retrieval."
    ),
    "timeout_no_warning": (
        "Implement progressive timeout feedback: show 'processing...' within 1s, "
        "warn user at 80% of timeout threshold, offer retry on timeout. "
        "Set and communicate session expiry limits explicitly."
    ),
    "input_rejection": (
        "Expand intent vocabulary with synonym sets and fuzzy matching. "
        "On rejection, provide specific rephrasing guidance — not a generic fallback. "
        "Log all rejections for vocabulary gap analysis."
    ),
    "overloaded_response": (
        "Apply response length constraints per interaction type. "
        "Use progressive disclosure: answer the core question first, "
        "offer detailed sub-topics as follow-up options."
    ),
}

PATTERN_LABELS = {
    "context_collapse": "Context Collapse",
    "silent_failure": "Silent Failure",
    "hallucination_ambiguity": "Hallucination under Ambiguity",
    "timeout_no_warning": "Timeout without Warning",
    "input_rejection": "Input Rejection without Explanation",
    "overloaded_response": "Overloaded Single Response",
}


class GapReportGenerator:
    def __init__(self, evaluations: list):
        self.evaluations = evaluations

    def generate(self) -> dict:
        if not self.evaluations:
            return {"error": "No evaluations recorded yet."}

        n = len(self.evaluations)
        bots = list({e["bot"] for e in self.evaluations})

        # Aggregate severity
        severity_breakdown = {"critical": 0, "major": 0, "minor": 0}
        pattern_freq: dict[str, int] = {}
        score_totals = {"correctness": 0, "completeness": 0, "structure": 0, "error_transparency": 0}
        per_bot: dict[str, dict] = {b: {"count": 0, "patterns": {}, "severity": {"critical": 0, "major": 0, "minor": 0}, "scores": {"correctness": 0, "completeness": 0, "structure": 0, "error_transparency": 0}} for b in bots}

        gaps = []

        for idx, e in enumerate(self.evaluations):
            severity_breakdown[e["severity"]] = severity_breakdown.get(e["severity"], 0) + 1
            for p in e["failure_patterns"]:
                pattern_freq[p] = pattern_freq.get(p, 0) + 1
            for k in score_totals:
                score_totals[k] += e["scores"].get(k, 0)

            bot = e["bot"]
            per_bot[bot]["count"] += 1
            per_bot[bot]["severity"][e["severity"]] += 1
            for k in per_bot[bot]["scores"]:
                per_bot[bot]["scores"][k] += e["scores"].get(k, 0)
            for p in e["failure_patterns"]:
                per_bot[bot]["patterns"][p] = per_bot[bot]["patterns"].get(p, 0) + 1

            if e["failure_patterns"] or e["severity"] in ("critical", "major"):
                recs = list({RECOMMENDATIONS[p] for p in e["failure_patterns"] if p in RECOMMENDATIONS})
                gaps.append({
                    "gap_id": f"G-{str(idx + 1).zfill(3)}",
                    "bot": e["bot"],
                    "input": e["input"],
                    "response": e["response"],
                    "scores": e["scores"],
                    "failure_patterns": [PATTERN_LABELS.get(p, p) for p in e["failure_patterns"]],
                    "severity": e["severity"],
                    "notes": e["notes"],
                    "recommendations": recs,
                    "timestamp": e["timestamp"],
                })

        avg_scores = {k: round(v / n, 2) for k, v in score_totals.items()}

        # Per-bot averages
        per_bot_analysis = {}
        for bot, data in per_bot.items():
            c = data["count"] or 1
            per_bot_analysis[bot] = {
                "interactions_evaluated": data["count"],
                "severity_breakdown": data["severity"],
                "top_failure_patterns": sorted(data["patterns"].items(), key=lambda x: -x[1])[:3],
                "average_scores": {k: round(v / c, 2) for k, v in data["scores"].items()},
            }

        # Cross-bot pattern analysis (reusability story)
        all_bot_patterns = [set(per_bot[b]["patterns"].keys()) for b in bots if per_bot[b]["patterns"]]
        universal = set.intersection(*all_bot_patterns) if len(all_bot_patterns) > 1 else set()
        bot_specific = {}
        for b in bots:
            unique = set(per_bot[b]["patterns"].keys()) - universal
            if unique:
                bot_specific[b] = list(unique)

        return {
            "report_metadata": {
                "id": str(uuid.uuid4()),
                "generated_at": datetime.now().isoformat(),
                "framework": "Behavior Verification over Output Verification",
                "version": FRAMEWORK_VERSION,
                "methodology": (
                    "Evaluation assesses scenario goal completion rather than exact output matching. "
                    "Each interaction is scored on Correctness, Completeness, Structure, and Error Transparency (1–5). "
                    "Failure patterns are classified independent of specific bot implementation — "
                    "enabling reuse of this framework across any conversational AI system."
                ),
            },
            "summary": {
                "total_interactions_evaluated": n,
                "bots_evaluated": bots,
                "total_gaps_identified": len(gaps),
                "severity_breakdown": severity_breakdown,
                "average_scores": avg_scores,
                "failure_pattern_frequency": {
                    PATTERN_LABELS.get(k, k): v
                    for k, v in sorted(pattern_freq.items(), key=lambda x: -x[1])
                },
            },
            "per_bot_analysis": per_bot_analysis,
            "cross_bot_analysis": {
                "note": (
                    "Patterns appearing across multiple bots are system-level failures, "
                    "not implementation bugs. These indicate gaps in the interaction design itself."
                ),
                "universal_failure_patterns": [PATTERN_LABELS.get(p, p) for p in universal],
                "bot_specific_failures": bot_specific,
            },
            "gaps": gaps,
        }
