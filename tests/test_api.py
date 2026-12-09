"""Flask API tests: field names and status codes from docs/API_CONTRACT.md."""
import pytest

import app as app_module
from service import TicketService

TICKET = "EVT-101-19324"


@pytest.fixture
def client(monkeypatch):
    # app.py keeps one shared service; give every test its own clean one.
    monkeypatch.setattr(app_module, "service", TicketService())
    app_module.app.config["TESTING"] = True
    return app_module.app.test_client()


def post(client, path, ticket=TICKET, day=1):
    return client.post(path, json={"ticket_id": ticket, "event_day": day})


# ---------- Read-only endpoints ----------

def test_health(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.get_json() == {"app": "Contixver", "ready": True, "storage": "Python memory"}


def test_status_starts_locked(client):
    assert client.get("/api/status").get_json() == {"gate": "LOCKED"}


def test_demo_tickets_returns_four(client):
    data = client.get("/api/demo-tickets").get_json()
    assert len(data["tickets"]) == 4
    assert {"ticket_id", "status", "day_mask", "reentry_allowed", "days"} <= set(data["tickets"][0])


def test_home_page_is_served(client):
    response = client.get("/")
    assert response.status_code == 200
    assert b"Contixver" in response.data
    response.close()


# ---------- /api/scan ----------

def test_scan_accepts_a_valid_first_entry(client):
    body = post(client, "/api/scan").get_json()
    assert body["accepted"] is True
    assert body["stage"] == "Mealy"
    assert body["gate"] == "OPEN"
    assert body["ticket_id"] == TICKET and body["event_day"] == 1
    assert body["dfa"]["accepted"] is True and body["dfa"]["final_state"] == "q13"
    assert len(body["dfa"]["trace"]) == 13
    assert body["mealy"]["outputs"] == ["ACCEPT", "OPEN_GATE"]
    assert body["mealy"]["state_name"] == "First Entry Pending"


def test_scan_registry_rejection_has_no_mealy_object(client):
    body = post(client, "/api/scan", "EVT-101-99999").get_json()
    assert body["accepted"] is False
    assert body["stage"] == "Registry"
    assert body["gate"] == "LOCKED"
    assert "mealy" not in body


def test_scan_dfa_rejection(client):
    body = post(client, "/api/scan", "EVT-000-12345").get_json()
    assert body["stage"] == "DFA"
    assert body["dfa"]["accepted"] is False


def test_event_day_must_be_an_integer(client):
    body = post(client, "/api/scan", TICKET, "1").get_json()  # string, not number
    assert body["accepted"] is False
    assert body["stage"] == "Input"


def test_scan_does_not_uppercase_the_ticket(client):
    assert post(client, "/api/scan", "evt-101-19324").get_json()["stage"] == "DFA"


@pytest.mark.parametrize("kwargs", [
    {"data": "not json", "content_type": "text/plain"},
    {"json": []},
    {"json": {}},
])
def test_scan_survives_garbage_bodies(client, kwargs):
    response = client.post("/api/scan", **kwargs)
    assert response.status_code == 200
    assert response.get_json()["accepted"] is False


def test_rejected_scan_can_still_report_an_open_gate(client):
    """Gate status describes the shared gate, not the latest scan."""
    post(client, "/api/scan", TICKET)
    body = post(client, "/api/scan", "EVT-111-00003").get_json()
    assert body["accepted"] is False
    assert body["stage"] == "Gate"
    assert body["gate"] == "OPEN"


# ---------- Sensor actions ----------

def test_full_journey_through_the_api(client):
    assert post(client, "/api/scan").get_json()["accepted"] is True

    passage = post(client, "/api/passage").get_json()
    assert passage["changed"] is True and passage["gate"] == "LOCKED"
    assert passage["mealy"]["to"] == "q2"

    duplicate = post(client, "/api/scan").get_json()
    assert duplicate["mealy"]["outputs"] == ["REJECT_DUPLICATE"]

    assert post(client, "/api/exit").get_json()["mealy"]["to"] == "q3"
    assert post(client, "/api/scan").get_json()["mealy"]["to"] == "q4"

    timeout = post(client, "/api/timeout").get_json()
    assert timeout["mealy"]["to"] == "q3"

    day3 = post(client, "/api/scan", TICKET, 3).get_json()  # independent day
    assert day3["accepted"] is True and day3["mealy"]["from"] == "q0"


@pytest.mark.parametrize("action", ["passage", "exit", "timeout"])
def test_sensor_actions_do_nothing_when_not_applicable(client, action):
    body = post(client, f"/api/{action}").get_json()
    assert body["changed"] is False
    assert "reason" in body and body["gate"] == "LOCKED"


def test_unknown_action_is_404(client):
    response = post(client, "/api/explode")
    assert response.status_code == 404
    assert "error" in response.get_json()


# ---------- Reset ----------

def test_reset_clears_history_but_keeps_tickets(client):
    post(client, "/api/scan")
    body = client.post("/api/reset-demo", json={}).get_json()
    assert body["reset"] is True and body["gate"] == "LOCKED"
    assert len(client.get("/api/demo-tickets").get_json()["tickets"]) == 4


def test_reset_is_localhost_only(client):
    response = client.post("/api/reset-demo", json={}, environ_overrides={"REMOTE_ADDR": "203.0.113.9"})
    assert response.status_code == 403
