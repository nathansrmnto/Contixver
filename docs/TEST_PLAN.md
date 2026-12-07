# Contixver — QA test plan

Hello, Maymay ko! Ito yung checklist natin for QA. The goal isn't just "nag-run ba yung website?"—we need to prove that the **DFA and Mealy transitions match our proposal**. -Nathan

Write down the expected result **before** testing. When a test fails, record what actually happened so Nathan or Iyuh can reproduce it.

## 1. DFA: Format recognition

These only ask whether the input string belongs to our ticket language. A DFA ACCEPT **does not** automatically mean the code was issued.

| Input | DFA expected | Why |
|---|---|---|
| `EVT-100-00001` | Accept | Day 1 only, correct length |
| `EVT-010-00234` | Accept | Day 2 only |
| `EVT-001-19323` | Accept | Day 3 only |
| `EVT-101-19324` | Accept | Days 1 and 3 |
| `EVT-111-00003` | Accept | All three days |
| `EVT-000-00001` | Reject | No permitted days |
| `EVT-120-00001` | Reject | Day mask includes `2` |
| `ABC-101-19324` | Reject | Wrong prefix |
| `evt-101-19324` | Reject | Lowercase characters |
| `EVT-101-1932` | Reject | Missing serial digit |
| `EVT-101-193245` | Reject | Extra serial digit |

**Evidence to collect:** Final DFA state (`q13` vs `qT`), trace of consumed characters, expected/actual outcome.

## 2. Predetermined ticket registry

| Scenario | Expected |
|---|---|
| `EVT-101-99999` on Day 1 | Format accepted, but **not issued** → reject at Registry |
| `EVT-110-00002` on Day 1 | Format accepted, but **Cancelled** → reject at Registry |
| `EVT-101-19324` on Day 2 | Format accepted, but Day 2 isn't included → reject at Registry |
| `EVT-101-19324` on Day 3 | Eligible if not yet used on Day 3 |
| Change stored permission from `101` to `111` for test | Reject, since stored/encoded masks differ |

The ticket records are in `tickets.py`. **No SSMS or SQL queries are needed.**

## 3. Mealy machine and gate scenarios

| Scenario | Expected |
|---|---|
| First eligible scan | `q0 → q1`, `ACCEPT + OPEN_GATE` |
| Confirm passage | `q1 → q2`, `RECORD_INSIDE + CLOSE_GATE` |
| Scan again while Inside | `q2 → q2`, `REJECT_DUPLICATE` |
| Confirm exit after Inside | `q2 → q3`, `RECORD_EXIT` |
| Scan after exit when re-entry allowed | `q3 → q4`, `ACCEPT + OPEN_GATE` |
| Scan after exit when re-entry blocked | `q3 → q3`, `REJECT` |
| Timeout from first pending | `q1 → q0`, `CLOSE_GATE` (not Inside) |
| Timeout from re-entry pending | `q4 → q3`, `CLOSE_GATE` |
| Passage without a pending gate for that ticket | No change |
| Exit before an Inside state | No change |
| Scan a different valid ticket while gate is OPEN | Second ticket blocked; gate stays OPEN for first ticket |
| Use Day 1 and then Day 3 on `EVT-101-19324` | Independent states for the two days |
| Reset demo | States return to Unused and gate becomes LOCKED; sample tickets remain |

**One detail:** We only have **one virtual gate**. The app doesn't physically detect people. Pressing a passage/exit button is our classroom simulation of a trusted sensor.

## 4. Browser/API checks

- [ ] Manual input reaches Flask and displays the correct decision.
- [ ] DFA, registry, and Mealy results appear separately.
- [ ] `GET /api/demo-tickets` shows four fictional tickets.
- [ ] `GET /api/status` correctly shows OPEN / LOCKED.
- [ ] After passage, the sample table shows Inside for the right ticket/day.
- [ ] After a page refresh (while Python keeps running), usage history is still in memory.
- [ ] After restarting Flask, usage history resets (that's expected).
- [ ] Optional QR upload reads an included sample image **in a browser that supports BarcodeDetector**.
- [ ] If QR decoding is not supported, manual entry still works.
- [ ] Errors are shown, not disguised as an ACCEPT.

## 5. Running the tests

Windows:

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

macOS/Linux:

```bash
./.venv/bin/python -m pytest -q
```

Files:

- `tests/test_automata.py` — formal DFA/Mealy rules;
- `tests/test_registry.py` — predetermined records and separate ticket-day states;
- `tests/test_service.py` — combined verification and gate scenarios;
- `tests/test_api.py` — actual Flask request/response tests.

If Flask isn't installed, pytest skips the API test module. Install `requirements.txt` before treating the full test suite as complete.

## 6. Bug report format

For each bug, create a GitHub Issue and include:

```text
Title: [Bug] Short description
Ticket ID / Day: 
Steps to reproduce:
Expected result:
Actual result:
Screenshot or terminal output:
Who is assigned:
Status after retest:
```

Let's attach proof of the *actual machine behavior* in the final demo, not just screenshots of the nice-looking UI. — Nathan
