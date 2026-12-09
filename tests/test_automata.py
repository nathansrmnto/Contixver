"""DFA (ticket format) and Mealy (admission rules) tests.

Cases come from docs/TEST_PLAN.md sections 1 and 3.
A DFA ACCEPT only means the FORMAT is right, not that the ticket was issued.
"""
import pytest

from automata.dfa import recognize
from automata.mealy import STATE_NAMES, STATES, transition


# ---------- DFA: format recognition ----------

@pytest.mark.parametrize("ticket", [
    "EVT-100-00001",  # Day 1 only
    "EVT-010-00234",  # Day 2 only
    "EVT-001-19323",  # Day 3 only
    "EVT-101-19324",  # Days 1 and 3
    "EVT-111-00003",  # all days
])
def test_dfa_accepts_valid_format(ticket):
    result = recognize(ticket)
    assert result.accepted is True
    assert result.final_state == "q13"


@pytest.mark.parametrize("ticket", [
    "EVT-000-00001",    # no permitted days
    "EVT-120-00001",    # day mask contains 2
    "ABC-101-19324",    # wrong prefix
    "evt-101-19324",    # lowercase is not auto-corrected
    "EVT-101-1932",     # missing serial digit
    "EVT-101-193245",   # extra serial digit
    "",                 # empty input
    " EVT-101-19324",   # leading space
    "EVT-101-19324 ",   # trailing space
    "EVT_101_19324",    # wrong separator
])
def test_dfa_rejects_invalid_format(ticket):
    assert recognize(ticket).accepted is False


def test_dfa_trace_has_one_entry_per_character():
    result = recognize("EVT-101-19324")
    assert len(result.trace) == 13
    assert result.trace[0] == {"character": "E", "from": "q0", "to": "q1"}
    assert result.trace[-1]["to"] == "q13"


def test_dfa_trace_is_connected():
    """Each step must start in the state the previous step ended in."""
    trace = recognize("EVT-110-00002").trace
    assert trace[0]["from"] == "q0"
    for previous, current in zip(trace, trace[1:]):
        assert current["from"] == previous["to"]


def test_dfa_invalid_character_enters_trap_and_stays():
    result = recognize("EVT-101-1932X")
    assert result.final_state == "qT"
    assert result.trace[-1] == {"character": "X", "from": "q12", "to": "qT"}


def test_dfa_000_is_rejected_at_the_day_mask():
    result = recognize("EVT-000-12345")
    assert result.accepted is False
    assert result.trace[6]["to"] == "qT"  # the third mask digit


def test_dfa_non_string_input_is_rejected():
    for bad in (None, 123, ["EVT-101-19324"]):
        result = recognize(bad)
        assert result.accepted is False
        assert result.final_state == "qT"
        assert result.trace == ()


# ---------- Mealy: transitions ----------

@pytest.mark.parametrize("state, symbol, expected_state, expected_outputs", [
    ("q0", "eligible_scan", "q1", ("ACCEPT", "OPEN_GATE")),
    ("q0", "ineligible_scan", "q0", ("REJECT",)),
    ("q1", "passage_detected", "q2", ("RECORD_INSIDE", "CLOSE_GATE")),
    ("q1", "timeout", "q0", ("CLOSE_GATE",)),
    ("q2", "eligible_scan", "q2", ("REJECT_DUPLICATE",)),
    ("q2", "exit_confirmed", "q3", ("RECORD_EXIT",)),
    ("q3", "reentry_allowed", "q4", ("ACCEPT", "OPEN_GATE")),
    ("q3", "reentry_blocked", "q3", ("REJECT",)),
    ("q3", "ineligible_scan", "q3", ("REJECT",)),
    ("q4", "passage_detected", "q2", ("RECORD_INSIDE", "CLOSE_GATE")),
    ("q4", "timeout", "q3", ("CLOSE_GATE",)),
])
def test_mealy_defined_transitions(state, symbol, expected_state, expected_outputs):
    result = transition(state, symbol)
    assert result.previous == state
    assert result.symbol == symbol
    assert result.next_state == expected_state
    assert result.outputs == expected_outputs


@pytest.mark.parametrize("state, symbol", [
    ("q0", "passage_detected"),   # passage without a pending gate
    ("q0", "exit_confirmed"),     # exit before being Inside
    ("q1", "exit_confirmed"),
    ("q3", "passage_detected"),
    ("q2", "passage_detected"),
    ("q2", "timeout"),
])
def test_mealy_undefined_combinations_do_nothing(state, symbol):
    result = transition(state, symbol)
    assert result.next_state == state
    assert result.outputs == ("NO_ACTION",)


def test_mealy_rejects_unknown_state_or_input():
    with pytest.raises(ValueError):
        transition("q9", "eligible_scan")
    with pytest.raises(ValueError):
        transition("q0", "teleport")


def test_every_mealy_state_has_a_name():
    assert set(STATE_NAMES) == STATES
    assert STATE_NAMES["q2"] == "Inside"
