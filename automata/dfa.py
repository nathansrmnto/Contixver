"""Explicit character-by-character DFA for EVT-BBB-NNNNN.

The DFA accepts FORMAT only. Issuance and eligibility are verified elsewhere.
States match the research proposal: q0..q13, q5a/q5b, q6a/q6b, and qT.
"""
from dataclasses import dataclass

DIGITS = frozenset("0123456789")
ALPHABET = frozenset("EVT-0123456789")
ACCEPTING = frozenset({"q13"})
TRAP = "qT"

TRANSITIONS = {
    "q0": {"E": "q1"},
    "q1": {"V": "q2"},
    "q2": {"T": "q3"},
    "q3": {"-": "q4"},
    "q4": {"0": "q5a", "1": "q5b"},
    "q5a": {"0": "q6a", "1": "q6b"},
    "q5b": {"0": "q6b", "1": "q6b"},
    "q6a": {"1": "q7"},  # 000 is rejected
    "q6b": {"0": "q7", "1": "q7"},
    "q7": {"-": "q8"},
    "q8": {digit: "q9" for digit in DIGITS},
    "q9": {digit: "q10" for digit in DIGITS},
    "q10": {digit: "q11" for digit in DIGITS},
    "q11": {digit: "q12" for digit in DIGITS},
    "q12": {digit: "q13" for digit in DIGITS},
    "q13": {},  # any extra character is rejected
    "qT": {},
}

@dataclass(frozen=True)
class DFAResult:
    accepted: bool
    final_state: str
    trace: tuple[dict, ...]


def step(state: str, character: str) -> str:
    """Any unspecified transition, including unknown characters, enters qT."""
    return TRANSITIONS.get(state, {}).get(character, TRAP)


def recognize(text: str) -> DFAResult:
    """Read the raw ticket string exactly; do not auto-uppercase or sanitize it."""
    if not isinstance(text, str):
        return DFAResult(False, TRAP, ())
    state = "q0"
    trace = []
    for character in text:
        following = step(state, character)
        trace.append({"character": character, "from": state, "to": following})
        state = following
    return DFAResult(state in ACCEPTING, state, tuple(trace))
