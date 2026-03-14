from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS
import uuid
from datetime import datetime
import os
from dotenv import load_dotenv

from bots.groq_bot import GroqBot
from bots.rasa_bot import RasaBot
from bots.dialogflow_bot import DialogflowBot
from evaluator.gap_report import GapReportGenerator

load_dotenv()

app = Flask(__name__, static_folder="../frontend")
CORS(app)

# In-memory stores
sessions = {}
evaluations = []

groq_bot = GroqBot(api_key=os.getenv("GROQ_API_KEY", ""))
rasa_bot = RasaBot()
dialogflow_bot = DialogflowBot()

BOT_REGISTRY = {
    "groq": groq_bot,
    "rasa": rasa_bot,
    "dialogflow": dialogflow_bot,
}

# ── Static ──────────────────────────────────────────────────────────────
@app.route("/")
def index():
    return send_from_directory("../frontend", "index.html")

@app.route("/<path:path>")
def static_files(path):
    return send_from_directory("../frontend", path)

# ── Config ──────────────────────────────────────────────────────────────
@app.route("/api/config", methods=["POST"])
def set_config():
    data = request.json or {}
    key = data.get("groq_api_key", "").strip()
    if key:
        groq_bot.set_api_key(key)
    return jsonify({"success": True})

# ── Chat ─────────────────────────────────────────────────────────────────
@app.route("/api/chat", methods=["POST"])
def chat():
    data = request.json or {}
    bot_name = data.get("bot", "groq")
    message = data.get("message", "").strip()
    session_id = data.get("session_id", str(uuid.uuid4()))
    history = data.get("history", [])

    if not message:
        return jsonify({"error": "Empty message"}), 400

    if session_id not in sessions:
        sessions[session_id] = []

    bot = BOT_REGISTRY.get(bot_name)
    if not bot:
        return jsonify({"error": f"Unknown bot: {bot_name}"}), 404

    try:
        response, metadata = bot.respond(message, history)
        interaction_id = str(uuid.uuid4())
        interaction = {
            "id": interaction_id,
            "session_id": session_id,
            "bot": bot_name,
            "input": message,
            "response": response,
            "metadata": metadata,
            "timestamp": datetime.now().isoformat(),
        }
        sessions[session_id].append(interaction)
        return jsonify({
            "response": response,
            "interaction_id": interaction_id,
            "metadata": metadata,
        })
    except Exception as exc:
        return jsonify({"error": str(exc), "response": None}), 500

# ── Evaluate ──────────────────────────────────────────────────────────────
@app.route("/api/evaluate", methods=["POST"])
def evaluate():
    data = request.json or {}
    evaluation = {
        "id": str(uuid.uuid4()),
        "interaction_id": data.get("interaction_id"),
        "bot": data.get("bot"),
        "input": data.get("input"),
        "response": data.get("response"),
        "scores": {
            "correctness": int(data.get("correctness", 1)),
            "completeness": int(data.get("completeness", 1)),
            "structure": int(data.get("structure", 1)),
            "error_transparency": int(data.get("error_transparency", 1)),
        },
        "failure_patterns": data.get("failure_patterns", []),
        "severity": data.get("severity", "minor"),
        "notes": data.get("notes", ""),
        "timestamp": datetime.now().isoformat(),
    }
    evaluations.append(evaluation)
    return jsonify({"success": True, "evaluation_id": evaluation["id"]})

# ── Stats ──────────────────────────────────────────────────────────────────
@app.route("/api/stats", methods=["GET"])
def get_stats():
    if not evaluations:
        return jsonify({"total": 0, "by_bot": {}, "by_severity": {}, "pattern_freq": {}, "avg_scores": {}})

    by_bot = {}
    by_severity = {"critical": 0, "major": 0, "minor": 0}
    pattern_freq = {}
    score_totals = {"correctness": 0, "completeness": 0, "structure": 0, "error_transparency": 0}

    for e in evaluations:
        by_bot[e["bot"]] = by_bot.get(e["bot"], 0) + 1
        by_severity[e["severity"]] = by_severity.get(e["severity"], 0) + 1
        for p in e["failure_patterns"]:
            pattern_freq[p] = pattern_freq.get(p, 0) + 1
        for k in score_totals:
            score_totals[k] += e["scores"].get(k, 0)

    n = len(evaluations)
    avg_scores = {k: round(v / n, 1) for k, v in score_totals.items()}

    return jsonify({
        "total": n,
        "by_bot": by_bot,
        "by_severity": by_severity,
        "pattern_freq": pattern_freq,
        "avg_scores": avg_scores,
    })

# ── Report ──────────────────────────────────────────────────────────────────
@app.route("/api/report", methods=["GET"])
def get_report():
    report = GapReportGenerator(evaluations).generate()
    return jsonify(report)

if __name__ == "__main__":
    app.run(debug=True, port=5000)
