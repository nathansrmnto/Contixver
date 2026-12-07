"""Small Flask application: the bridge between Iyuh's web page and Python.

For a LOCAL classroom demo only:
    python -m flask --app app run --debug

DFA and Mealy decisions are in automata/ and service.py, NOT here.
"""
from flask import Flask, jsonify, request
from service import TicketService

app = Flask(__name__, static_folder="static", static_url_path="")
service = TicketService()  # One shared demo history while this Python process runs.


def request_data():
    """Read JSON safely: an empty or invalid body is just an empty dictionary."""
    data = request.get_json(silent=True)
    return data if isinstance(data, dict) else {}


@app.get("/")
def home():
    return app.send_static_file("index.html")


@app.post("/api/scan")
def scan():
    data = request_data()
    result = service.scan(data.get("ticket_id", ""), data.get("event_day"))
    result["gate"] = service.gate_status()
    return jsonify(result)


@app.post("/api/<action>")
def simulate_event(action):
    if action not in ("passage", "exit", "timeout"):
        return jsonify({"error": "Unknown action."}), 404
    data = request_data()
    result = service.event(data.get("ticket_id", ""), data.get("event_day"), action)
    result["gate"] = service.gate_status()
    return jsonify(result)


@app.get("/api/demo-tickets")
def demo_tickets():
    return jsonify({"tickets": service.demo_tickets()})


@app.get("/api/status")
def status():
    return jsonify({"gate": service.gate_status()})


@app.post("/api/reset-demo")
def reset_demo():
    # No user authentication here! Restrict the reset button to localhost.
    if request.remote_addr not in ("127.0.0.1", "::1"):
        return jsonify({"error": "Demo reset is available on localhost only."}), 403
    result = service.reset_demo()
    result["gate"] = service.gate_status()
    return jsonify(result)


@app.get("/api/health")
def health():
    # This verifies that Flask is running. There is NO external database.
    return jsonify({"app": "Contixver", "ready": True, "storage": "Python memory"})
