# Contixver — Concert Ticket Verifier 🎟️

Hey team! This is our **COSC 302: Automata and Language Theory** project. Contixver is a small website that demonstrates **two actual automata** working together: a DFA for the ticket format and a Mealy machine for admission decisions.

We kept it simple on purpose. **No database, no SSMS, and no SQL Server.** Our tickets are predefined in Python so we can focus on the machines we're studying.

## Read these first

| File | Why you'll want it |
|---|---|
| **[START_HERE.md](START_HERE.md)** | Start here if you're cloning the repo and running it for the first time. |
| **[docs/CODE_WALKTHROUGH.md](docs/CODE_WALKTHROUGH.md)** | Explains what every important code file does, step by step. |
| **[docs/TASKS.md](docs/TASKS.md)** | Our actual responsibilities: Nathan, Mhykee, Louise, and Iyuh. |
| **[docs/GITHUB_WORKFLOW.md](docs/GITHUB_WORKFLOW.md)** | How to clone, branch, commit, and open a pull request. |
| **[docs/API_CONTRACT.md](docs/API_CONTRACT.md)** | The request and response formats that frontend and backend must agree on. |
| **[docs/TEST_PLAN.md](docs/TEST_PLAN.md)** | What to test, what results to expect, and what evidence to collect. |
| **[docs/WHAT_CHANGED.md](docs/WHAT_CHANGED.md)** | What's different from the older database versions. |

## The short explanation

```text
Ticket code + event day typed manually
             |
             v
    DFA reads every character       <- Is the ticket FORMAT correct?
             |
             v
    Predetermined ticket registry    <- Is that exact ticket issued, active,
             |                          and entitled to the selected day?
             v
    Mealy machine                    <- Was it already used? Can it re-enter?
             |
             v
    ACCEPT / REJECT + simulated gate
```

Our fixed ticket format is **`EVT-BBB-NNNNN`** (example: `EVT-101-19324`). The prefix must be exactly `EVT`; the three binary digits `BBB` mean Days 1–3 and must not be `000`; the serial number contains exactly five digits.

**Important:** A ticket can pass the DFA but still be rejected by the registry. `EVT-101-99999` has the right *format* but was never issued in our sample data. Also, an approved scan is only **First Entry Pending**. The attendee becomes **Inside** after we simulate a confirmed passage.

## What's inside this repository?

```text
Contixver/
├── README.md                   <- This navigation page
├── START_HERE.md               <- Clone, set up, run, and demo
├── requirements.txt            <- Flask and pytest only
├── app.py                      <- Flask endpoints (the bridge to the browser)
├── service.py                  <- Runs DFA -> registry -> Mealy in order
├── tickets.py                  <- Predetermined tickets and temporary states
├── automata/
│   ├── dfa.py                  <- Character-by-character DFA
│   └── mealy.py                <- Five-state Mealy transitions
├── static/
│   ├── index.html              <- Page structure
│   ├── style.css               <- Appearance
│   ├── app.js                  <- Buttons, requests, rendering results
│   └── icon-*.svg              <- Icons exported from the Figma design
├── tests/                      <- Automated checks for our rules
├── docs/                       <- Guides for the whole team
└── .github/workflows/tests.yml <- Automated tests on GitHub
```

## Tech stack and roles

- **Nathan — Backend:** Python, Flask, `dfa.py`, `mealy.py`, `service.py`, and `tickets.py`.
- **Mhykee — QA Testing:** Python pytest tests, manual test runs, bug reports, test evidence.
- **Louise — UI/UX:** Figma layouts, clearer screens, visual behavior, usability checks.
- **Iyuh — Frontend:** HTML, CSS, JavaScript (manual ticket + day input), and API integration.

## A few things to remember

1. Our sample records and changing ticket-day states live **in Python memory**. They reset when the app restarts. We do **not** share live status between laptops.
2. The **event day** dropdown simulates the venue's selected day; it is not determined by the ticket owner. A real venue would supply its official event date separately.
3. The "Confirm passage" and "Record verified exit" buttons represent **simulated trusted sensors**, not real proof of physical movement.
4. Ticket codes can be copied. A correct format is **not proof of authenticity**. Contixver is an educational prototype, not an actual venue security system.
5. The Flask development server is for **local testing only**, not public deployment.

Let's make sure all four of us can explain the two machines, kahit iba-iba yung assigned tasks natin. — Nathan
