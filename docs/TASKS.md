# Contixver — Team tasks (who does what?)

Hi guys! Since may assigned roles na tayo, here's the starting breakdown. Hindi ito strictly bawal tulungan ang isa't isa—it's just clearer if each task has one person responsible for completing it.

## Nathan — Backend (Python)

**Files to read first:** `automata/dfa.py`, `automata/mealy.py`, `tickets.py`, `service.py`, `app.py`.

- [ ] Run Contixver locally and explain the full scan flow to the group.
- [ ] Verify that the DFA matches our **17-state diagram** and rejects `000`, missing digits, and wrong prefixes.
- [ ] Check the **five Mealy states**, the **11 defined transitions**, and the default `NO_ACTION` rule.
- [ ] Review the predetermined ticket dictionary and per-ticket-day memory.
- [ ] Confirm that entry is saved as **Inside only after passage**, not after scanning.
- [ ] Maintain our Flask routes and tell Iyuh if API fields change.
- [ ] Fix backend bugs reported by Mhykee and add a corresponding test.

**Done when:** The system follows our proposal's automata rules, the API responses are consistent, and we can trace one complete ticket example.

## Mhykee — QA Testing

**Files to read first:** `docs/TEST_PLAN.md`, `tests/test_automata.py`, `tests/test_service.py`, `tests/test_api.py`.

- [ ] Run pytest and keep a screenshot or log of results.
- [ ] Check DFA format acceptance/rejection separately from actual ticket issuance.
- [ ] Test cancelled tickets, wrong days, duplicates, first entry, exit, re-entry, timeout, and gate-busy scenarios.
- [ ] Test that Day 1 usage **does not affect Day 3** for a `101` ticket.
- [ ] Try the web interface manually, not just pytest.
- [ ] File bugs in GitHub Issues with input, steps, expected vs actual result, and evidence.
- [ ] Retest after a fix; prepare final test evidence for our paper/demo.

**Done when:** All critical cases match the proposal, with evidence showing what was tested and the remaining limitations.

## Louise — UI/UX (Figma)

**Files to read first:** `static/index.html`, `docs/API_CONTRACT.md`, `docs/TEST_PLAN.md`.

- [ ] Review the sample interface, identify confusing labels, and propose a simpler layout.
- [ ] Design the **ticket field, event-day choice, QR option, and Verify button**.
- [ ] Design result states for **DFA accepted/rejected**, **registry eligible/ineligible**, and **Mealy approved/blocked**.
- [ ] Show separate gate status and ticket-day history so users don't confuse them.
- [ ] Consider small screens, loading/error states, and clear instructions.
- [ ] Send Iyuh Figma handoff notes and review her implementation.

**Done when:** Someone who doesn't know automata can understand what happened after scanning a ticket.

## Iyuh — Frontend (HTML, CSS, JavaScript)

**Files to read first:** `static/index.html`, `static/style.css`, `static/app.js`, `docs/API_CONTRACT.md`.

- [ ] Run the current page so you can see the starting behavior.
- [ ] Implement Louise's approved Figma design in HTML/CSS.
- [ ] Keep the JavaScript connected to Flask routes such as `/api/scan`.
- [ ] Show DFA trace and Mealy outputs clearly, not just a raw JSON dump.
- [ ] Make passage, exit, timeout, and reset buttons understandable.
- [ ] Test the optional QR-image input (and manual fallback) on available browsers.
- [ ] Check usability, screen sizes, and error handling with Mhykee.

**Done when:** Users can follow a first entry → duplicate → exit → re-entry scenario without confusion.

## Our suggested order of work

1. **Everybody:** Clone the repo and run the same sample demo.
2. **Nathan + Mhykee:** Independently check the automata and initial test cases.
3. **Louise:** Deliver the main Figma layout and expected screen behaviors.
4. **Iyuh:** Implement the approved design while connecting to the existing Flask API.
5. **Everybody:** Review together, fix issues, run QA, then rehearse the defense.
