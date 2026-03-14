import requests
import json
import uuid
import time

BASE_URL = "http://127.0.0.1:5000/api"

bots = ["groq", "rasa", "dialogflow"]
messages = ["Hi there! Can you help me?", "Wanna reschedule my thang", "What is my test date and score?"]

def run_simulation():
    for bot in bots:
        print(f"Simulating chat with {bot}...")
        session_id = str(uuid.uuid4())
        for msg in messages:
            # 1. Send Chat
            try:
                chat_resp = requests.post(f"{BASE_URL}/chat", json={
                    "bot": bot,
                    "message": msg,
                    "session_id": session_id,
                    "history": []
                })
                chat_data = chat_resp.json()
                bot_response = chat_data.get("response", "")
                interaction_id = chat_data.get("interaction_id", str(uuid.uuid4()))
                print(f"[{bot}] User: {msg} -> Bot: {bot_response[:50]}...")
                
                # 2. Evaluate
                eval_resp = requests.post(f"{BASE_URL}/evaluate", json={
                    "interaction_id": interaction_id,
                    "bot": bot,
                    "input": msg,
                    "response": bot_response,
                    "correctness": 3,
                    "completeness": 2,
                    "structure": 4,
                    "error_transparency": 1,
                    "failure_patterns": ["Input Rejection without Explanation"] if "Wanna" in msg else [],
                    "severity": "major" if "Wanna" in msg else "minor",
                    "notes": "Automated simulated evaluation for GitHub submission"
                })
            except Exception as e:
                print(f"Error communicating with {bot}: {e}")
            time.sleep(0.5)

    # 3. Download Report
    print("Fetching gap report...")
    report_resp = requests.get(f"{BASE_URL}/report")
    if report_resp.status_code == 200:
        report_data = report_resp.json()
        with open("gap_report.json", "w") as f:
            json.dump(report_data, f, indent=2)
        print("Successfully saved to gap_report.json")
    else:
        print("Failed to fetch report.")

if __name__ == "__main__":
    run_simulation()
