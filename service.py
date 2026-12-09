"""Connect Contixver's three stages into one easy-to-follow workflow.

1. DFA: Does the ticket STRING match our format?
2. Registry: Was that exact ticket issued, active, and allowed today?
3. Mealy: Can the ticket enter *given its previous usage state*?

The "registry" is just tickets.py (a Python dictionary), not SQL Server.
"""
from automata.dfa import recognize
from automata.mealy import STATE_NAMES, transition
from tickets import TicketRegistry


class TicketService:
    def __init__(self, registry=None):
        # Each instance gets its own empty demo history (useful for testing).
        self.registry = registry if registry is not None else TicketRegistry()

    @staticmethod
    def _valid_day(day):
        # bool is a Python subclass of int; True must NOT count as Day 1.
        return type(day) is int and day in (1, 2, 3)

    @staticmethod
    def _mealy_info(result):
        """Turn a Python MealyResult into JSON-friendly information."""
        return {
            "from": result.previous,
            "input": result.symbol,
            "to": result.next_state,
            "state_name": STATE_NAMES[result.next_state],
            "outputs": list(result.outputs),
        }

    def scan(self, ticket_id, day):
        """Attempt admission. Do NOT mark Inside until passage is confirmed."""
        if not self._valid_day(day):
            return {"accepted": False, "stage": "Input", "reason": "Choose Day 1, 2, or 3."}

        dfa = recognize(ticket_id)
        result = {
            "ticket_id": ticket_id,
            "event_day": day,
            "dfa": {
                "accepted": dfa.accepted,
                "final_state": dfa.final_state,
                "trace": list(dfa.trace),
            },
        }
        if not dfa.accepted:
            return {**result, "accepted": False, "stage": "DFA",
                    "reason": "DFA rejected: the ticket format is not recognized."}

        # Keep the whole check-and-update operation together in this process.
        with self.registry.lock:
            ticket = self.registry.get_ticket(ticket_id)
            if ticket is None:
                return {**result, "accepted": False, "stage": "Registry",
                        "reason": "This ticket number was never issued."}
            if not ticket["issued"] or ticket["status"] != "Active":
                return {**result, "accepted": False, "stage": "Registry",
                        "reason": "This ticket is cancelled or inactive."}

            # A person must not gain new permissions by editing the QR text.
            encoded_mask = ticket_id.split("-")[1]
            if ticket["day_mask"] != encoded_mask:
                return {**result, "accepted": False, "stage": "Registry",
                        "reason": "The ticket's day mask does not match its issued record."}
            if ticket["day_mask"][day - 1] != "1":
                return {**result, "accepted": False, "stage": "Registry",
                        "reason": f"This ticket does not permit Day {day}."}

            # For the demonstration, there is only ONE simulated entrance gate.
            if self.registry.pending_gate is not None:
                return {**result, "accepted": False, "stage": "Gate",
                        "reason": "The demo gate is already open. Confirm passage or timeout first."}

            state = self.registry.get_state(ticket_id, day)
            if state in ("q0", "q2"):
                event = "eligible_scan"  # q2 + eligible_scan rejects a duplicate.
            elif state == "q3":
                event = "reentry_allowed" if ticket["reentry_allowed"] else "reentry_blocked"
            else:
                # q1 or q4 should always have a pending gate. This is a guard.
                return {**result, "accepted": False, "stage": "Mealy",
                        "reason": "This ticket already has a pending admission."}

            move = transition(state, event)
            approved = "ACCEPT" in move.outputs

            self.registry.add_mealy_step(ticket_id, day, self._mealy_info(move))

            if approved:
                            self.registry.set_state(ticket_id, day, move.next_state)
                            self.registry.pending_gate = (ticket_id, day)

            # Choose a message based on the Mealy output.
            if approved:
                reason = "Admission approved; waiting for passage."
            elif "REJECT_DUPLICATE" in move.outputs:
                reason = (
                    f"Duplicate ticket: this ticket is already "
                    f"inside for Day {day}."
                )
            elif "REJECT" in move.outputs:
                reason = "Admission blocked by ticket-use rules."
            else:
                reason = "No admission action was performed."

            return {
                **result,
                "accepted": approved,
                "stage": "Mealy",
                "reason": reason,
                "mealy": self._mealy_info(move),
            }

    def event(self, ticket_id, day, kind):
        """Simulate a trusted entry sensor, exit sensor, or timeout."""
        symbols = {
            "passage": "passage_detected",
            "exit": "exit_confirmed",
            "timeout": "timeout",
        }
        if kind not in symbols or not self._valid_day(day) or not isinstance(ticket_id, str):
            return {"changed": False, "reason": "Unknown action, ticket, or event day."}

        with self.registry.lock:
            key = (ticket_id, day)
            state = self.registry.get_state(ticket_id, day)
            is_gate_holder = self.registry.pending_gate == key

            if kind in ("passage", "timeout") and not is_gate_holder:
                return {"changed": False,
                        "reason": "No gate admission is pending for this ticket and day."}
            if kind == "exit" and state != "q2":
                return {"changed": False,
                        "reason": "An exit can be confirmed only when the ticket is Inside."}

            move = transition(state, symbols[kind])
            if move.outputs == ("NO_ACTION",):
                return {"changed": False,
                        "reason": "This action is not applicable in the current state.",
                        "mealy": self._mealy_info(move)}

            # Record successful sensor-driven Mealy transitions.
            self.registry.add_mealy_step(ticket_id, day, self._mealy_info(move))

            self.registry.set_state(ticket_id, day, move.next_state)
            if kind in ("passage", "timeout"):
                self.registry.pending_gate = None

            return {"changed": True, "reason": "Ticket-day state updated.",
                    "mealy": self._mealy_info(move)}

    def gate_status(self):
        with self.registry.lock:
            return "OPEN" if self.registry.pending_gate is not None else "LOCKED"

    def demo_tickets(self):
        """Show fictional records and the usage state for each day."""
        with self.registry.lock:
            rows = []
            for ticket_id, ticket in sorted(self.registry.tickets.items()):
                days = {}
                for day in (1, 2, 3):
                    days[str(day)] = (STATE_NAMES[self.registry.get_state(ticket_id, day)]
                                      if ticket["day_mask"][day - 1] == "1" else "Not entitled")
                rows.append({
                    "ticket_id": ticket_id,
                    "status": ticket["status"],
                    "day_mask": ticket["day_mask"],
                    "reentry_allowed": ticket["reentry_allowed"],
                    "days": days,
                    "mealy_trace":{
                        str(day): list(self.registry.mealy_history.get((ticket_id, day), []))
                        for day in (1, 2, 3)
                    },
                })
            return rows

    def reset_demo(self):
        with self.registry.lock:
            self.registry.reset()
        return {"reset": True, "reason": "Demo history cleared; sample tickets kept."}
