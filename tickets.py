"""Our small list of fictional tickets. No database is needed.

The dictionary below is the SOURCE OF TRUTH about which codes were issued.
Each new TicketRegistry also stores a ticket's Mealy state for each day.

Everything is kept in Python memory and resets when Flask restarts.
"""
from copy import deepcopy
from threading import RLock

# Predetermined ticket information. These are examples, NOT real tickets.
# Day mask: 101 = Day 1 and Day 3; 010 = Day 2 only.
SEED_TICKETS = {
    "EVT-101-19324": {
        "issued": True,
        "status": "Active",
        "day_mask": "101",
        "reentry_allowed": True,
    },
    "EVT-010-00234": {
        "issued": True,
        "status": "Active",
        "day_mask": "010",
        "reentry_allowed": False,
    },
    "EVT-111-00003": {
        "issued": True,
        "status": "Active",
        "day_mask": "111",
        "reentry_allowed": True,
    },
    "EVT-110-00002": {
        "issued": True,
        "status": "Cancelled",  # Valid format, but not valid for entry.
        "day_mask": "110",
        "reentry_allowed": True,
    },
}


class TicketRegistry:
    """Stores predefined tickets and *temporary* demo admission history.

    We keep these separate:
    - tickets: fixed issuance information (example: ticket exists and is Active)
    - usage: state per (ticket ID, day); missing means Mealy state q0 (Unused)
    - pending_gate: which ticket currently has an open simulated gate, if any

    `lock` prevents two requests in this one Python process from opening
    the same demo gate at the same time. This is NOT a production gate lock.
    """

    def __init__(self):
        self.tickets = deepcopy(SEED_TICKETS)
        self.usage = {}              # Example: ("EVT-101-19324", 1): "q2"
        self.pending_gate = None     # Example: ("EVT-101-19324", 1)
        self.mealy_history = {}      # Example: ("EVT-101-19324", 1): ["q0", "q1", "q2"]    
        self.lock = RLock()

    def get_ticket(self, ticket_id):
        """Return the exact issued record or None when the code is unknown."""
        return self.tickets.get(ticket_id)

    def get_state(self, ticket_id, day):
        """An unused ticket-day starts at q0 even without a saved entry."""
        return self.usage.get((ticket_id, day), "q0")

    def set_state(self, ticket_id, day, state):
        """Remember one transition for one specific ticket on one day."""
        self.usage[(ticket_id, day)] = state

    def add_mealy_step(self, ticket_id, day, step):
        """Record one Mealy transition for a ticket and event day."""
        key = (ticket_id, day)

        if key not in self.mealy_history:
            self.mealy_history[key] = []

        self.mealy_history[key].append(step)

    def reset(self):
        """Clear the demo's history but keep the predetermined tickets."""
        self.usage.clear()
        self.pending_gate = None
        self.mealy_history.clear()
