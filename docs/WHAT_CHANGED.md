# Contixver v4 — What changed from the older versions?

Hi team! Quick heads-up so hindi tayo malito with old screenshots or setup steps.

I decided to focus on **Automata**, so we removed the SQL Server database and kept **Python + Flask**.

## Removed

- SQL Server / SSMS installation and connection steps;
- `pyodbc`, `python-dotenv`, and `.env` database configuration;
- `database.py` and the entire `sql/` folder;
- SQL Server-specific test fixtures and connection checks.

## Added / simplified

- **`tickets.py`**: a readable dictionary with four fictional issued tickets and a small `TicketRegistry` class for temporary entry history;
- **`service.py`**: now uses `TicketRegistry` rather than a SQL repository;
- **`app.py`**: Flask API remains, but there's no external database to connect to;
- **`tests/test_registry.py`**: directly tests the new memory-based registry;
- **`START_HERE.md`**: starts with **GitHub cloning** (once the future repo is created), then Python setup and the browser demo;
- Updated frontend text, test plan, code walkthrough, API agreement, and team task assignments.

## Kept unchanged

- Our fixed ticket language **`EVT-BBB-NNNNN`**;
- DFA character-by-character recognition, accepting state `q13`, trap `qT`;
- Five-state Mealy controller and its formal transition/output rules;
- First Entry Pending, passage confirmation, duplicate rejection, exit, re-entry, and timeout;
- Manual ticket and event-day input (QR input removed);
- One-gate classroom simulation;
- Python backend / Flask API and HTML/CSS/JavaScript frontend.

## Limitations we should say clearly during the defense

The sample ticket list is predetermined and the usage states exist **only in this Python process's memory**. Restarting Flask resets them. Different laptops won't share live usage status. This is fine for our controlled one-computer demonstration, but it's not a real concert security system.

Our previous **proposal document** still mentions a database in some places. Before submitting or defending the final implementation, we should update those sections to say **"predetermined in-memory ticket registry"** and state that usage history resets on restart.