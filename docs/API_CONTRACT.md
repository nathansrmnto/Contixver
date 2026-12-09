# Contixver — Our frontend/backend agreement

Hello, Iyuh! Ito yung agreement natin between JavaScript and Python since both tayo sa frontend and backend respectively. Let's keep these field names consistent so the frontend doesn't break when the backend changes. -Nathan

**JSON** is just a simple format for sending named values. JavaScript sends a request to a Flask URL; Flask calls the Python service and replies with JSON. The DFA/Mealy decisions stay in Python.

## Main request: verify a ticket

- **Method:** `POST`
- **URL:** `/api/scan`
- **Body:**

```json
{
  "ticket_id": "EVT-101-19324",
  "event_day": 1
}
```

Notice: `event_day` is the number **1**, **2**, or **3**, not the string `"1"`. The text is passed **exactly as entered**; don't automatically uppercase it.

### Example response: approved first scan

```json
{
  "ticket_id": "EVT-101-19324",
  "event_day": 1,
  "accepted": true,
  "stage": "Mealy",
  "reason": "Admission approved; waiting for passage.",
  "gate": "OPEN",
  "dfa": {
    "accepted": true,
    "final_state": "q13",
    "trace": [
      {"character": "E", "from": "q0", "to": "q1"},
      {"character": "V", "from": "q1", "to": "q2"}
    ]
  },
  "mealy": {
    "from": "q0",
    "input": "eligible_scan",
    "to": "q1",
    "state_name": "First Entry Pending",
    "outputs": ["ACCEPT", "OPEN_GATE"]
  }
}
```

The sample trace above is **shortened**. The real response includes a trace entry for **every character**.

### Example: rejected at the registry

A ticket can be formatted correctly but never issued:

```json
{
  "ticket_id": "EVT-101-99999",
  "event_day": 1,
  "accepted": false,
  "stage": "Registry",
  "reason": "This ticket number was never issued.",
  "gate": "LOCKED"
}
```

This second response is **shortened for readability**. The real result still includes `ticket_id`, `event_day`, and the DFA result with every character in `trace`. When rejection happens before the Mealy stage, the `mealy` object is absent. That's expected.

`stage` can be `Input`, `DFA`, `Registry`, `Gate`, or `Mealy`.

**Important:** A rejected scan can return `"gate": "OPEN"` if a *different* previously approved ticket still holds the one virtual gate. Gate status describes the shared gate, not whether the latest scan was accepted.

## Simulated sensor actions

All three use the same JSON body (`ticket_id` and `event_day`):

| Method | URL | Meaning |
|---|---|---|
| `POST` | `/api/passage` | Confirm passage for the *currently pending* ticket/day; changes to Inside. |
| `POST` | `/api/exit` | Confirm exit only when that ticket/day is Inside. |
| `POST` | `/api/timeout` | End the pending gate session without counting an entry. |

Example response:

```json
{
  "changed": true,
  "reason": "Ticket-day state updated.",
  "gate": "LOCKED",
  "mealy": {
    "from": "q1",
    "input": "passage_detected",
    "to": "q2",
    "state_name": "Inside",
    "outputs": ["RECORD_INSIDE", "CLOSE_GATE"]
  }
}
```

If the action isn't allowed right now, `changed` is `false` and no state update happens.

## Read-only endpoints

| Method | URL | Returns |
|---|---|---|
| `GET` | `/` | The Contixver web page. |
| `GET` | `/api/demo-tickets` | Our predetermined tickets and each day's *current* usage state. |
| `GET` | `/api/status` | `{"gate":"OPEN"}` or `{"gate":"LOCKED"}`. |
| `GET` | `/api/health` | `{"app":"Contixver","ready":true,"storage":"Python memory"}`. |

## Reset the classroom demo

`POST /api/reset-demo` with `{}` clears the gate and temporary usage history, but does **not** delete the four predetermined ticket IDs. This endpoint is accessible from **localhost only**; it is not a real authentication system.

## Frontend rules to follow

- Let Python decide everything about **ACCEPT/REJECT**.
- Put the server's `reason` on the page, including errors.
- Show DFA acceptance separately from overall ticket admission.
- Only send `event_day` as an integer `1`, `2`, or `3`.
- Tickets are entered manually (no QR). The ticket code and the chosen event day are sent as typed.
- Never show a pretend ACCEPT if the request fails. Show an error instead.

If we need a different field or endpoint, let's update this document **in the same pull request**. — Nathan
