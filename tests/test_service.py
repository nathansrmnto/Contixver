"""Service tests: the DFA -> Registry -> Mealy workflow (docs/TEST_PLAN.md sections 2 and 3)."""
import pytest

from service import TicketService

TICKET = "EVT-101-19324"  # Days 1 and 3, re-entry allowed
NO_REENTRY = "EVT-010-00234"  # Day 2 only, re-entry blocked
OTHER = "EVT-111-00003"  # all days


@pytest.fixture
def service():
    return TicketService()  # fresh, empty demo history for every test


def admit(service, ticket=TICKET, day=1):
    """Scan, then confirm passage: leaves the ticket-day Inside."""
    assert service.scan(ticket, day)["accepted"] is True
    assert service.event(ticket, day, "passage")["changed"] is True


# ---------- Rejections before the Mealy stage ----------

@pytest.mark.parametrize("day", [0, 4, "1", None, 1.0, True])
def test_invalid_day_is_rejected_at_input(service, day):
    result = service.scan(TICKET, day)
    assert result["accepted"] is False
    assert result["stage"] == "Input"


def test_bad_format_is_rejected_by_the_dfa(service):
    result = service.scan("EVT-000-12345", 1)
    assert result["accepted"] is False
    assert result["stage"] == "DFA"
    assert result["dfa"]["accepted"] is False
    assert len(result["dfa"]["trace"]) == 13


def test_valid_format_but_never_issued_is_rejected_at_registry(service):
    result = service.scan("EVT-101-99999", 1)
    assert result["dfa"]["accepted"] is True  # format is fine...
    assert result["accepted"] is False        # ...but the ticket does not exist
    assert result["stage"] == "Registry"
    assert "never issued" in result["reason"]


def test_cancelled_ticket_is_rejected_at_registry(service):
    result = service.scan("EVT-110-00002", 1)
    assert result["accepted"] is False
    assert result["stage"] == "Registry"
    assert "cancelled" in result["reason"].lower()


def test_day_not_on_ticket_is_rejected_at_registry(service):
    result = service.scan(TICKET, 2)
    assert result["accepted"] is False
    assert result["stage"] == "Registry"
    assert "Day 2" in result["reason"]


def test_edited_day_mask_is_rejected(service):
    """The stored permission must match the mask encoded in the ticket text."""
    service.registry.tickets[TICKET]["day_mask"] = "111"
    result = service.scan(TICKET, 1)
    assert result["accepted"] is False
    assert result["stage"] == "Registry"
    assert "does not match" in result["reason"]


def test_ticket_text_is_not_auto_corrected(service):
    assert service.scan("evt-101-19324", 1)["stage"] == "DFA"


# ---------- Mealy scenarios ----------

def test_first_scan_opens_gate_but_is_not_inside_yet(service):
    result = service.scan(TICKET, 1)
    assert result["accepted"] is True
    assert result["stage"] == "Mealy"
    assert (result["mealy"]["from"], result["mealy"]["to"]) == ("q0", "q1")
    assert result["mealy"]["outputs"] == ["ACCEPT", "OPEN_GATE"]
    assert service.gate_status() == "OPEN"
    assert service.registry.get_state(TICKET, 1) == "q1"  # pending, not Inside


def test_passage_makes_ticket_inside_and_closes_gate(service):
    service.scan(TICKET, 1)
    result = service.event(TICKET, 1, "passage")
    assert result["changed"] is True
    assert (result["mealy"]["from"], result["mealy"]["to"]) == ("q1", "q2")
    assert result["mealy"]["outputs"] == ["RECORD_INSIDE", "CLOSE_GATE"]
    assert service.gate_status() == "LOCKED"


def test_scan_while_inside_is_a_duplicate(service):
    admit(service)
    result = service.scan(TICKET, 1)
    assert result["accepted"] is False
    assert result["mealy"]["outputs"] == ["REJECT_DUPLICATE"]
    assert service.registry.get_state(TICKET, 1) == "q2"


def test_exit_after_inside_records_exit(service):
    admit(service)
    result = service.event(TICKET, 1, "exit")
    assert result["changed"] is True
    assert (result["mealy"]["from"], result["mealy"]["to"]) == ("q2", "q3")
    assert result["mealy"]["outputs"] == ["RECORD_EXIT"]


def test_reentry_allowed_opens_gate_again(service):
    admit(service)
    service.event(TICKET, 1, "exit")
    result = service.scan(TICKET, 1)
    assert result["accepted"] is True
    assert (result["mealy"]["from"], result["mealy"]["to"]) == ("q3", "q4")
    assert service.gate_status() == "OPEN"


def test_reentry_blocked_ticket_is_rejected_after_exit(service):
    admit(service, NO_REENTRY, 2)
    service.event(NO_REENTRY, 2, "exit")
    result = service.scan(NO_REENTRY, 2)
    assert result["accepted"] is False
    assert (result["mealy"]["from"], result["mealy"]["to"]) == ("q3", "q3")
    assert result["mealy"]["outputs"] == ["REJECT"]


def test_timeout_from_first_pending_returns_to_unused(service):
    service.scan(TICKET, 1)
    result = service.event(TICKET, 1, "timeout")
    assert result["changed"] is True
    assert (result["mealy"]["from"], result["mealy"]["to"]) == ("q1", "q0")
    assert result["mealy"]["outputs"] == ["CLOSE_GATE"]
    assert service.gate_status() == "LOCKED"
    assert service.registry.get_state(TICKET, 1) == "q0"  # never counted as Inside


def test_timeout_from_reentry_pending_returns_to_exited(service):
    admit(service)
    service.event(TICKET, 1, "exit")
    service.scan(TICKET, 1)
    result = service.event(TICKET, 1, "timeout")
    assert (result["mealy"]["from"], result["mealy"]["to"]) == ("q4", "q3")
    assert service.registry.get_state(TICKET, 1) == "q3"


def test_passage_without_pending_gate_changes_nothing(service):
    result = service.event(TICKET, 1, "passage")
    assert result["changed"] is False
    assert service.registry.get_state(TICKET, 1) == "q0"


def test_timeout_without_pending_gate_changes_nothing(service):
    assert service.event(TICKET, 1, "timeout")["changed"] is False


def test_exit_before_inside_changes_nothing(service):
    result = service.event(TICKET, 1, "exit")
    assert result["changed"] is False
    assert service.registry.get_state(TICKET, 1) == "q0"


def test_passage_for_a_different_ticket_changes_nothing(service):
    service.scan(TICKET, 1)
    result = service.event(OTHER, 1, "passage")
    assert result["changed"] is False
    assert service.gate_status() == "OPEN"  # still held by the first ticket


@pytest.mark.parametrize("kind, ticket, day", [
    ("fly", TICKET, 1),
    ("passage", TICKET, 7),
    ("passage", None, 1),
    ("passage", 123, 1),
])
def test_bad_event_requests_are_refused(service, kind, ticket, day):
    assert service.event(ticket, day, kind)["changed"] is False


# ---------- One virtual gate ----------

def test_second_ticket_is_blocked_while_gate_is_open(service):
    service.scan(TICKET, 1)
    result = service.scan(OTHER, 1)
    assert result["accepted"] is False
    assert result["stage"] == "Gate"
    assert service.gate_status() == "OPEN"  # still open for the first ticket
    assert service.registry.get_state(OTHER, 1) == "q0"


def test_second_ticket_can_enter_after_the_gate_closes(service):
    admit(service, TICKET, 1)
    assert service.scan(OTHER, 1)["accepted"] is True


# ---------- Days are independent ----------

def test_day_1_usage_does_not_affect_day_3(service):
    admit(service, TICKET, 1)
    assert service.registry.get_state(TICKET, 1) == "q2"
    result = service.scan(TICKET, 3)
    assert result["accepted"] is True
    assert (result["mealy"]["from"], result["mealy"]["to"]) == ("q0", "q1")


# ---------- Demo table + reset ----------

def test_demo_tickets_lists_all_four_with_day_states(service):
    admit(service, TICKET, 1)
    rows = {row["ticket_id"]: row for row in service.demo_tickets()}
    assert len(rows) == 4
    assert rows[TICKET]["days"] == {"1": "Inside", "2": "Not entitled", "3": "Unused"}
    assert rows["EVT-110-00002"]["status"] == "Cancelled"
    assert rows[NO_REENTRY]["reentry_allowed"] is False


def test_reset_returns_everything_to_unused_and_locks_gate(service):
    service.scan(TICKET, 1)
    result = service.reset_demo()
    assert result["reset"] is True
    assert service.gate_status() == "LOCKED"
    assert service.registry.get_state(TICKET, 1) == "q0"
    assert len(service.demo_tickets()) == 4  # sample tickets remain

def test_mealy_trace_records_ticket_history(service):
    ticket = "EVT-101-19324"

    service.scan(ticket, 1)
    service.event(ticket, 1, "passage")
    service.scan(ticket, 1)

    row = next(
        r for r in service.demo_tickets()
        if r["ticket_id"] == ticket
    )

    steps = row["mealy_trace"]["1"]

    assert [(s["from"], s["to"]) for s in steps] == [
        ("q0", "q1"),
        ("q1", "q2"),
        ("q2", "q2"),
    ]

    assert steps[-1]["outputs"] == ["REJECT_DUPLICATE"]
    assert row["mealy_trace"]["3"] == []

    service.reset_demo()

    cleared = next(
        r for r in service.demo_tickets()
        if r["ticket_id"] == ticket
    )
    assert cleared["mealy_trace"]["1"] == []