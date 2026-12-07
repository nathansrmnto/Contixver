# START HERE — Running Contixver for the first time

Hi, guys! Ito 'yung setup guide natin. Follow this in order so pare-pareho tayo ng environment, and nobody has to guess how to run the project.

## 1. What to install

- **Git** — so we can clone and work on branches.
- **Python 3.11 or newer** — this runs our automata and Flask.
- **VS Code** — for editing files and using the terminal.
- **A browser** — Chrome, Edge, or Firefox works for the manual-input demo.

That's it! **No SQL Server, SSMS, ODBC driver, or database accounts.** Our fictional tickets are in `tickets.py`.

To check Python and Git, open a terminal:

```powershell
py --version
git --version
```

On macOS/Linux, use `python3 --version` instead of `py --version`.

## 2. Clone our repository from GitHub

**Once the GitHub repo has been created**, copy the HTTPS link from its green **Code** button. In the terminal, go to the folder where you keep school projects, then run:

```powershell
git clone YOUR_REAL_GITHUB_REPOSITORY_URL
cd Contixver
code .
```

Replace `YOUR_REAL_GITHUB_REPOSITORY_URL` with the real address. If our GitHub repository uses a different folder name, `cd` into the folder Git actually created.

You can also use VS Code → **Source Control** → **Clone Repository**. Everyone should have their own local clone.

## 3. Create your own Python environment

In VS Code, open **Terminal → New Terminal**. Make sure you're in the folder containing `requirements.txt`.

**Windows / PowerShell:**

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

We call it `.venv` so the packages for Contixver don't get mixed with your other school projects. The virtual environment is ignored by Git.

**macOS / Linux:**

```bash
python3 -m venv .venv
./.venv/bin/python -m pip install -r requirements.txt
```

This project only installs **Flask** (website/backend connection) and **pytest** (testing).

## 4. Run the tests first

**Windows:**

```powershell
.\.venv\Scripts\python.exe -m pytest -q
```

**macOS / Linux:**

```bash
./.venv/bin/python -m pytest -q
```

You should see the tests finish without failures. If they fail, copy the *actual error message* into our group chat instead of blindly changing code. Mhykee can help record which scenario failed.

## 5. Start the Contixver website

**Windows:**

```powershell
.\.venv\Scripts\python.exe -m flask --app app run --debug
```

**macOS / Linux:**

```bash
./.venv/bin/python -m flask --app app run --debug
```

Open **http://127.0.0.1:5000/** in your browser. Keep the terminal running while you use the website. Press **Ctrl+C** to stop it.

*Tip:* `--debug` automatically restarts Flask when we save code. Because our sample usage states are in memory, those restarts also **reset the demo history**. That's normal.

## 6. Try a complete demo (this is the important part!)

Start with `EVT-101-19324`, select **Day 1**, then:

1. **Verify ticket** → DFA accepts, registry finds an Active ticket, Mealy goes **q0 → q1 (First Entry Pending)**, gate opens.
2. **Confirm passage** → Mealy goes **q1 → q2 (Inside)**, gate closes.
3. **Verify again** → Mealy rejects with **REJECT_DUPLICATE**.
4. **Record verified exit** → Mealy goes **q2 → q3 (Exited)**.
5. **Verify again** → Re-entry is allowed for this sample, so Mealy goes **q3 → q4 (Re-entry Pending)**.
6. **Simulate timeout** → Mealy goes **q4 → q3**; the attendee was not recorded as inside again.
7. **Choose Day 3** → this ticket can start at **q0** there, because days are tracked separately.

Try these additional examples:

| Ticket / day | Expected |
|---|---|
| `EVT-000-12345`, Day 1 | **DFA rejects**: no included days |
| `EVT-101-99999`, Day 1 | **Registry rejects**: never issued |
| `EVT-110-00002`, Day 1 | **Registry rejects**: cancelled |
| `EVT-101-19324`, Day 2 | **Registry rejects**: no Day 2 permission |
| `EVT-010-00234`, Day 2 | Accepted on first use, but re-entry blocked after confirmed exit |

The table at the bottom of the page shows our predetermined tickets and each day's current usage state. **Reset demo usage history** resets those changing states without deleting tickets.

We also included two example QR images under `samples/`. QR-image scanning is **optional** because not every browser supports the built-in `BarcodeDetector`. Manual input always works.

## 7. Before editing anything

- Read **[CODE_WALKTHROUGH.md](docs/CODE_WALKTHROUGH.md)** to understand the files.
- Read **[TASKS.md](docs/TASKS.md)** to know your assigned part.
- Read **[GITHUB_WORKFLOW.md](docs/GITHUB_WORKFLOW.md)** before making a new branch.
- Read **[API_CONTRACT.md](docs/API_CONTRACT.md)** before changing API request or response names.

## If something doesn't work

| Problem | What to check |
|---|---|
| `py` not recognized | Install Python and enable its launcher/PATH; use `python` if that works on your PC. |
| `git` not recognized | Install Git, then reopen the terminal. |
| `No module named flask` | Install requirements using the **same `.venv` Python** you use to run Flask. |
| Port 5000 already in use | Stop the old Flask terminal, or run with `--port 5001` and open that address. |
| Ticket says format rejected | Check `EVT` capitalization, dashes, nonzero day bits, and five-digit serial. |
| Gate is already open | Confirm passage or timeout for the ticket that currently holds the gate (or reset the demo). |
| QR upload doesn't work | Your browser may not support QR decoding; type the ticket number instead. |
| Changes disappear after restart | Expected: we deliberately chose **temporary Python memory**, not a database. |

If we're stuck, let's share a screenshot and the exact error message. Easier to debug that way. — Nathan
