# Contixver — Code walkthrough (for all four of us)

Hello, team! This file explains **what the code does and why we separated it this way**. Hindi niyo kailangan kabisaduhin lahat agad. The goal is for us to understand how the parts connect, especially during our Automata defense.

## First, imagine one ticket being scanned

Someone types `EVT-101-19324` on **Day 1**.

1. **`static/app.js`** gets the input and sends it to Flask.
2. **`app.py`** receives it and calls `TicketService.scan(...)`.
3. **`service.py`** asks **`automata/dfa.py`** whether the *characters* match our ticket language.
4. If the DFA accepts, **`tickets.py`** answers whether the *exact issued ticket* exists, is active, and includes Day 1.
5. **`automata/mealy.py`** decides the next state and action (for example, `q0 + eligible_scan → q1`, outputs `ACCEPT, OPEN_GATE`).
6. **`app.py`** returns those results as **JSON** to the browser.
7. **`static/app.js`** displays the DFA trace, decision, Mealy output, and gate status.

This separation is deliberate: **the DFA does not check whether a ticket was sold, and the Mealy machine does not read ticket characters.**

## 1. `automata/dfa.py` — our actual DFA recognizer

A DFA is a machine that starts in one state, reads **one symbol**, and moves to exactly one next state. Here, the input symbols are individual characters from `EVT-BBB-NNNNN`.

Important code pieces:

- `TRANSITIONS`: dictionary of allowed state-to-state moves. Example: from `q0`, the character `E` goes to `q1`.
- `step(state, character)`: looks up the next state. If a move is not listed, it goes to **`qT`**, our rejecting trap state.
- `recognize(text)`: reads characters one by one. It saves a `trace` so we can show what happened on the webpage.
- `ACCEPTING = {"q13"}`: the *entire string* is accepted only if reading ends at `q13`.

Examples:

```text
EVT-101-19324    -> q13 -> format ACCEPTED
EVT-000-19324    -> qT  -> format REJECTED (no selected day)
EVT-101-193245   -> qT  -> format REJECTED (too many digits)
ABC-101-19324    -> qT  -> format REJECTED (not our EVT prefix)
```

Why not just use a regular expression? Because our project needs to **demonstrate the DFA as an actual automaton**. We want to explain states, input symbols, and character-by-character transitions.

**For the paper:** This DFA has **17 states** including trap `qT`, a **14-symbol input alphabet**, and one accepting state `q13`. Unlisted moves go to the trap. Its language has a fixed `EVT` prefix, seven possible nonzero day masks, and exactly five serial digits.

## 2. `automata/mealy.py` — the admission controller

A Mealy machine uses **both the current state and input** to choose its next state and output. In our proposal it has these five states:

| State | Meaning |
|---|---|
| `q0` | Unused |
| `q1` | First Entry Pending |
| `q2` | Inside |
| `q3` | Exited |
| `q4` | Re-entry Pending |

The key parts of the file are:

- `TRANSITIONS`: the **11 meaningful transitions** from our proposal.
- `transition(state, symbol)`: returns the previous state, input, next state, and outputs.
- Any other valid state-input pair is a **self-loop** returning `NO_ACTION`. That's how all **5 × 7 = 35** state/input pairs stay deterministic.

Example:

```python
transition("q0", "eligible_scan")
# q0 -> q1, outputs ACCEPT and OPEN_GATE

transition("q1", "passage_detected")
# q1 -> q2, outputs RECORD_INSIDE and CLOSE_GATE

transition("q2", "eligible_scan")
# q2 -> q2, output REJECT_DUPLICATE
```

Notice the difference between **approval** and **confirmed passage**. Opening the virtual gate isn't proof that someone actually entered. That's why we use a pending state first.

For the defense: the output function is **λ: Q × Σ → P(Γ)** (a set of outputs, since one transition can output both `ACCEPT` and `OPEN_GATE`). Unlike the DFA, this machine has **outputs on transitions**, not an accepting double-circle state.

## 3. `tickets.py` — predetermined tickets, NOT a database

We removed SSMS and SQL Server. Now there is a simple dictionary named `SEED_TICKETS` with four fictional tickets.

Example (shortened):

```python
"EVT-101-19324": {
    "issued": True,
    "status": "Active",
    "day_mask": "101",
    "reentry_allowed": True,
}
```

`TicketRegistry` is a small Python class that remembers three things:

- `tickets`: which codes were issued and what permissions they have;
- `usage`: each ticket's **Mealy state separately per day**, e.g., `(ticket_id, 1): "q2"`;
- `pending_gate`: the one ticket/day currently using our simulated entry gate, or `None`.

`get_ticket(...)` looks up the exact ID. `get_state(...)` returns **q0** if the ticket-day hasn't been used. `set_state(...)` remembers a new state. `reset()` clears usage and the gate, but keeps our original four tickets.

**Why this isn't part of the DFA:** A DFA accepts *every string matching the language*, even if the ticket was never issued. We still need a separate, predefined list of actual demo credentials.

`RLock` is a small safeguard against two overlapping requests within this one Python process. It does **not** make the project a secure, distributed gate system. Also, all changes disappear when the app restarts.

## 4. `service.py` — puts the three parts together

This file is the main *orchestrator*. It doesn't replace either automaton. It calls the appropriate one at the appropriate moment.

- `TicketService.__init__()` creates a fresh `TicketRegistry` (or accepts one supplied for tests).
- `scan(ticket_id, day)` checks: **day → DFA → registry → gate → Mealy**.
- `event(ticket_id, day, kind)` processes our demo sensor buttons: `passage`, `exit`, or `timeout`.
- `gate_status()` reads whether our one gate is OPEN or LOCKED.
- `demo_tickets()` formats the sample ticket table for the website.
- `reset_demo()` clears the usage history so we can repeat the demonstration.

In `scan(...)`, the registry checks all of these **after** the DFA:

1. Is that exact ticket number listed in `SEED_TICKETS`?
2. Was it issued and is its status **Active**?
3. Does its encoded day mask match the saved one?
4. Is the selected day actually included?
5. Is the demo gate free?
6. Given its saved usage state, what input should we send to the Mealy machine?

If the answer fails before the Mealy step, `stage` tells us why (like `DFA` or `Registry`). We don't fake a Mealy approval. The input `ineligible_scan` is still defined in the formal Mealy model, but our integrated workflow stops malformed/unissued scans at the earlier layer.

**Important code detail:** We record `q1` after approval. We record `q2` only when the demo `passage` event arrives. That is intentional.

## 5. `app.py` — the tiny Flask bridge

`Flask` lets the website talk to our Python code. It doesn't decide whether a ticket is valid.

Example:

```python
@app.post("/api/scan")
def scan():
    data = request_data()
    result = service.scan(data.get("ticket_id", ""), data.get("event_day"))
    result["gate"] = service.gate_status()
    return jsonify(result)
```

Read that line by line:

1. `@app.post(...)` means the browser can **POST** data to that address.
2. `request_data()` reads the browser's JSON.
3. `service.scan(...)` performs the Python logic.
4. `jsonify(result)` sends a JSON reply to Iyuh's JavaScript.

The other routes show samples, gate status, and actions. `POST /api/reset-demo` is intentionally restricted to localhost. None of this is a production login/security system.

## 6. `static/index.html` — what appears on the screen

**Iyuh implements; Louise designs.** HTML is the **structure** of the page. It gives us the ticket field, day selector, Verify button, QR-image input, simulated sensor buttons, results, and the sample-ticket table.

Look for IDs such as `ticket`, `day`, `scan-form`, `message`, and `dfa-trace`. JavaScript uses these IDs to find elements and update them. If we rename an HTML ID, we must also update `static/app.js`.

## 7. `static/style.css` — how it looks

CSS handles the page layout, colors, spacing, responsive sizing, and the simulated gate appearance. It does **not** determine ticket eligibility. Louise can specify the design in Figma; Iyuh translates it into CSS.

## 8. `static/app.js` — browser interactions

JavaScript is used on the **frontend only**. Python is still responsible for the DFA, registry, and Mealy rules.

- `currentTicket()` collects the ticket ID and chosen event day.
- `api(path, payload)` uses `fetch(...)` to send a JSON request to Flask.
- `showResult(data)` puts the returned result into the visible panels.
- `refreshTickets()` redraws the sample ticket table.
- Button listeners send scan, passage, exit, timeout, and reset requests.
- QR-image handling uses the browser's `BarcodeDetector` **where available**; the decoded text is placed into the exact same ticket field used for manual entry.

**Big rule:** Don't add a separate "is valid" decision in JavaScript. If we made the frontend decide independently, we could show an ACCEPT even when the Python machine rejected it.

## 9. `tests/` — Mhykee's main starting point

- `test_automata.py`: DFA examples, all valid day masks, trap behavior, Mealy state/output rules.
- `test_registry.py`: predefined tickets, separate ticket-day histories, reset behavior.
- `test_service.py`: integration cases (first entry, duplicate, re-entry, wrong day, busy gate, timeout).
- `test_api.py`: Flask requests and responses (needs Flask installed).

Run the tests using the command in `START_HERE.md`. If someone changes the automata, the tests should help us catch accidental changes to our proposal rules.

## 10. `requirements.txt`, `.github/`, and `samples/`

- `requirements.txt` lists just **Flask** and **pytest**.
- `.github/workflows/tests.yml` tells GitHub to run tests whenever someone pushes or opens a pull request.
- `samples/` has QR images for our fictional ticket codes. They are demo inputs, not proof that a ticket is authentic.
- `.gitignore` keeps `.venv`, Python caches, and other local files out of the repository.

## A last reminder

The biggest defense question is probably: **"Where exactly is the automaton?"** We should be able to point to `dfa.py` and `mealy.py`, trace a specific input, show an expected transition/output, and compare it against our proposal diagrams. The website is just there to make those machines easier to demonstrate.

If something here is confusing, let's trace one ticket on paper first before changing code. — Nathan
