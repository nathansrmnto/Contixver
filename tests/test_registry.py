"""Predetermined ticket registry tests (docs/TEST_PLAN.md section 2).

The registry is plain Python data in tickets.py: no database is involved.
"""
from tickets import SEED_TICKETS, TicketRegistry


def test_four_sample_tickets_are_loaded():
    registry = TicketRegistry()
    assert set(registry.tickets) == {
        "EVT-101-19324", "EVT-010-00234", "EVT-111-00003", "EVT-110-00002",
    }


def test_get_ticket_returns_exact_record_or_none():
    registry = TicketRegistry()
    assert registry.get_ticket("EVT-101-19324")["day_mask"] == "101"
    assert registry.get_ticket("EVT-101-99999") is None
    assert registry.get_ticket("evt-101-19324") is None  # exact match only


def test_cancelled_ticket_is_marked_cancelled():
    assert TicketRegistry().get_ticket("EVT-110-00002")["status"] == "Cancelled"


def test_unused_ticket_day_starts_at_q0():
    assert TicketRegistry().get_state("EVT-101-19324", 1) == "q0"


def test_states_are_tracked_per_day():
    registry = TicketRegistry()
    registry.set_state("EVT-101-19324", 1, "q2")
    assert registry.get_state("EVT-101-19324", 1) == "q2"
    assert registry.get_state("EVT-101-19324", 3) == "q0"


def test_reset_clears_usage_and_gate_but_keeps_tickets():
    registry = TicketRegistry()
    registry.set_state("EVT-101-19324", 1, "q2")
    registry.pending_gate = ("EVT-101-19324", 1)
    registry.reset()
    assert registry.get_state("EVT-101-19324", 1) == "q0"
    assert registry.pending_gate is None
    assert len(registry.tickets) == 4


def test_each_registry_gets_its_own_copy_of_the_seed_data():
    first, second = TicketRegistry(), TicketRegistry()
    first.tickets["EVT-101-19324"]["status"] = "Cancelled"
    assert second.get_ticket("EVT-101-19324")["status"] == "Active"
    assert SEED_TICKETS["EVT-101-19324"]["status"] == "Active"
