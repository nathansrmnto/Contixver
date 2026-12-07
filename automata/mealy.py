"""Five-state per-ticket/day Mealy machine.

Outputs are produced on transitions, not in states.
All other combinations are defined as state-preserving NO_ACTION.
"""
from dataclasses import dataclass

STATES = {"q0", "q1", "q2", "q3", "q4"}
INPUTS = {
    "eligible_scan", "ineligible_scan", "passage_detected", "timeout",
    "exit_confirmed", "reentry_allowed", "reentry_blocked"
}
STATE_NAMES = {
    "q0": "Unused", "q1": "First Entry Pending", "q2": "Inside",
    "q3": "Exited", "q4": "Re-entry Pending",
}
# (state, input): (next_state, outputs)
TRANSITIONS = {
    ("q0", "eligible_scan"): ("q1", ("ACCEPT", "OPEN_GATE")),
    ("q0", "ineligible_scan"): ("q0", ("REJECT",)),
    ("q1", "passage_detected"): ("q2", ("RECORD_INSIDE", "CLOSE_GATE")),
    ("q1", "timeout"): ("q0", ("CLOSE_GATE",)),
    ("q2", "eligible_scan"): ("q2", ("REJECT_DUPLICATE",)),
    ("q2", "exit_confirmed"): ("q3", ("RECORD_EXIT",)),
    ("q3", "reentry_allowed"): ("q4", ("ACCEPT", "OPEN_GATE")),
    ("q3", "reentry_blocked"): ("q3", ("REJECT",)),
    ("q3", "ineligible_scan"): ("q3", ("REJECT",)),
    ("q4", "passage_detected"): ("q2", ("RECORD_INSIDE", "CLOSE_GATE")),
    ("q4", "timeout"): ("q3", ("CLOSE_GATE",)),
}

@dataclass(frozen=True)
class MealyResult:
    previous: str
    symbol: str
    next_state: str
    outputs: tuple[str, ...]


def transition(state: str, symbol: str) -> MealyResult:
    if state not in STATES:
        raise ValueError(f"Unknown usage state: {state}")
    if symbol not in INPUTS:
        raise ValueError(f"Unknown Mealy input: {symbol}")
    following, outputs = TRANSITIONS.get((state, symbol), (state, ("NO_ACTION",)))
    return MealyResult(state, symbol, following, outputs)
