/* Contixver front end.
   Python decides every ACCEPT/REJECT. This file only sends the ticket code and
   day to Flask (see docs/API_CONTRACT.md) and shows what comes back. */
"use strict";

const $ = (id) => document.getElementById(id);

const form = $("scan-form");
const ticketInput = $("ticket-id");
const daySelect = $("event-day");
const actionButtons = document.querySelectorAll("[data-action]");
const allButtons = document.querySelectorAll("button");

const PENDING_STATES = ["First Entry Pending", "Re-entry Pending"];
const EVENT_LABELS = {
  passage: "Passage confirmed",
  exit: "Exit recorded",
  timeout: "Timeout simulated",
};

const state = {
  rows: [],          // from /api/demo-tickets
  gate: "LOCKED",    // from any response's "gate"
  gateEvent: "",     // short label of the latest event, shown beside gate status
};

/* ---------- Talking to Flask ---------- */

async function api(path, body) {
  const options = body === undefined
    ? {}
    : { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) };
  let response;
  try {
    response = await fetch(path, options);
  } catch {
    throw new Error("Cannot reach the Flask server. Is it still running?");
  }
  let data;
  try {
    data = await response.json();
  } catch {
    throw new Error(`The server sent an unreadable reply (HTTP ${response.status}).`);
  }
  if (!response.ok) throw new Error(data.error || `Request failed (HTTP ${response.status}).`);
  return data;
}

function currentRequest() {
  // Sent exactly as typed: the DFA must see what the user entered.
  return { ticket_id: ticketInput.value, event_day: Number(daySelect.value) };
}

async function withBusy(button, work) {
  allButtons.forEach((b) => { b.dataset.wasDisabled = b.disabled; b.disabled = true; });
  button.classList.add("is-busy");
  state.busy = true;
  ticketInput.disabled = true;
  $("day-trigger").disabled = true;
  try {
    await work();
  } catch (error) {
    showError(error.message);
  } finally {
    state.busy = false;
    button.classList.remove("is-busy");
    allButtons.forEach((b) => { b.disabled = b.dataset.wasDisabled === "true"; });
    ticketInput.disabled = false;
    $("day-trigger").disabled = false;
    renderGatePanel();
  }
}

/* ---------- Actions ---------- */

form.addEventListener("submit", (event) => {
  event.preventDefault();
  // Ignore new scan while an admission is still pending. The user must confirm passage or simulate a timeout first.
  if(state.gate === "OPEN" || state.busy){ return; }

  const button = $("verify-btn");
  withBusy(button, async () => {
    const request = currentRequest();
    const result = await api("/api/scan", request);
    state.gate = result.gate || state.gate;
    // validation errors (e.g., wrong format) do not change the gate state, so we don't update gateEvent here. 
    if(result.accepted){
      state.gateEvent = "Admission approved";
    } else if(result.gate === "OPEN"){
      state.gateEvent = "Previous admission pending";
    } else {
      state.gateEvent = "Scan rejected";
    }
    renderScan(result, request);
    await refreshRegistry();
  });
});

actionButtons.forEach((button) => {
  button.addEventListener("click", () => {
    const kind = button.dataset.action;
    withBusy(button, async () => {
      const request = currentRequest();
      const result = await api(`/api/${kind}`, request);
      state.gate = result.gate || state.gate;
      if (result.changed) state.gateEvent = EVENT_LABELS[kind];
      renderEvent(result, request, kind);
      await refreshRegistry();
    });
  });
});

$("reset-btn").addEventListener("click", (event) => {
  withBusy(event.currentTarget, async () => {
    const result = await api("/api/reset-demo", {});
    state.gate = result.gate || "LOCKED";
    state.gateEvent = "";
    setBanner("good", result.reason || "Demo history cleared.", "");
    $("last-event").textContent = "LAST EVENT / DEMO RESET";
    setRaw(result);
    await refreshRegistry();
  });
});

$("refresh-btn").addEventListener("click", (event) => {
  withBusy(event.currentTarget, refreshRegistry);
});

ticketInput.addEventListener("input", () => {
  ticketInput.parentElement.classList.remove("is-invalid");
  renderGatePanel();
});

/* ---------- Event-day dropdown (custom listbox) ---------- */

const dayTrigger = $("day-trigger");
const dayMenu = $("day-menu");
const dayOptions = [...dayMenu.querySelectorAll("[role=option]")];
let activeOption = 0;

function setDay(day) {
  daySelect.value = String(day);
  $("day-trigger-text").textContent = `Day ${day}`;
  $("day-count").textContent = `DAY 0${day} / 03`;
  dayOptions.forEach((o) => o.setAttribute("aria-selected", String(o.dataset.day === String(day))));
  renderGatePanel();
}

function highlight(index) {
  activeOption = (index + dayOptions.length) % dayOptions.length;
  dayOptions.forEach((o, i) => o.classList.toggle("is-active", i === activeOption));
  dayMenu.setAttribute("aria-activedescendant", dayOptions[activeOption].id);
}

function openDayMenu() {
  renderDayHints();
  dayMenu.hidden = false;
  dayTrigger.setAttribute("aria-expanded", "true");
  highlight(Number(daySelect.value) - 1);
  dayMenu.focus();
}

function closeDayMenu(returnFocus = true) {
  if (dayMenu.hidden) return;
  dayMenu.hidden = true;
  dayTrigger.setAttribute("aria-expanded", "false");
  if (returnFocus) dayTrigger.focus();
}

function chooseDay(index) {
  setDay(dayOptions[index].dataset.day);
  closeDayMenu();
}

// Each option says what that day means for the ticket currently typed.
function renderDayHints() {
  const row = currentRow();
  dayOptions.forEach((option) => {
    const hint = option.querySelector(".opt-hint");
    hint.className = "opt-hint";
    if (!row) { hint.textContent = ""; return; }
    const value = row.days[option.dataset.day];
    hint.textContent = value === "Not entitled" ? "Not included on this ticket" : value;
    if (value === "Unused") hint.classList.add("is-ok");
    else if (value !== "Not entitled") hint.classList.add("is-state");
  });
}

dayTrigger.addEventListener("click", () => (dayMenu.hidden ? openDayMenu() : closeDayMenu()));
dayTrigger.addEventListener("keydown", (event) => {
  if (["ArrowDown", "ArrowUp"].includes(event.key)) { event.preventDefault(); openDayMenu(); }
});
dayMenu.addEventListener("keydown", (event) => {
  const keys = {
    ArrowDown: () => highlight(activeOption + 1),
    ArrowUp: () => highlight(activeOption - 1),
    Home: () => highlight(0),
    End: () => highlight(dayOptions.length - 1),
    Enter: () => chooseDay(activeOption),
    " ": () => chooseDay(activeOption),
    Escape: () => closeDayMenu(),
    Tab: () => closeDayMenu(false),
  };
  if (keys[event.key]) { if (event.key !== "Tab") event.preventDefault(); keys[event.key](); }
});
dayOptions.forEach((option, index) => {
  option.addEventListener("click", () => chooseDay(index));
  option.addEventListener("mousemove", () => highlight(index));
});
document.addEventListener("pointerdown", (event) => {
  if (!$("day-select").contains(event.target)) closeDayMenu(false);
});

/* ---------- Rendering: results ---------- */

function renderScan(result, request) {
  setBanner(result.accepted ? "good" : "bad", result.reason || "No reason given.",
    `${request.ticket_id || "(empty)"}  /  DAY ${request.event_day}`);
  $("last-event").textContent = "LAST EVENT / VERIFY TICKET";

  if (result.dfa) {
    setCard("dfa", result.dfa.accepted ? "Accepted" : "Rejected",
      `Final state ${result.dfa.final_state}`, result.dfa.accepted ? "good" : "bad");
  } else {
    setCard("dfa", "—", "Not run: the request was rejected first");
  }
  setCard("stage", result.stage || "—",
    result.accepted ? "Admission approved" : `Rejected at the ${result.stage || "unknown"} stage`,
    result.accepted ? "good" : "bad");
  renderMealy(result.mealy, "Not reached for this scan");

  ticketInput.parentElement.classList.toggle("is-invalid", result.stage === "DFA");
  $("trace-sub").textContent = "This verification: every character causes a state change.";
  renderTrace(result.dfa);
  setRaw(result);
}

function renderEvent(result, request, kind) {
  setBanner(result.changed ? "good" : "bad", result.reason || "No reason given.",
    `${request.ticket_id || "(empty)"}  /  DAY ${request.event_day}`);
  $("last-event").textContent = `LAST EVENT / ${EVENT_LABELS[kind].toUpperCase()}`;
  setCard("dfa", "—", "Not rerun for this event");
  setCard("stage", "—", "Trusted sensor event");
  renderMealy(result.mealy, result.changed ? "" : "No state change");
  $("trace-sub").textContent = "Previous ticket verification: every character causes a state change.";
  setRaw(result);
}

function renderMealy(mealy, emptyNote) {
  if (!mealy) {
    setCard("mealy", "—", emptyNote);
    setCard("outputs", "—", `Gate is ${state.gate.toLowerCase()}`);
    return;
  }
  setCard("mealy", `${mealy.from} → ${mealy.to} (${mealy.state_name})`, `Input: ${mealy.input}`);
  const outputs = mealy.outputs.join(",\n");
  const rejected = mealy.outputs.some((o) => o.startsWith("REJECT"));
  setCard("outputs", outputs, `Gate is ${state.gate.toLowerCase()}`, rejected ? "bad" : "");
  $("outputs-value").style.whiteSpace = "pre-line";
}

function setCard(name, value, note, tone = "") {
  const valueEl = $(`${name}-value`);
  valueEl.textContent = value;
  valueEl.classList.remove("is-good", "is-bad");
  if (tone) valueEl.classList.add(`is-${tone}`);
  $(`${name}-note`).textContent = note;
}

function setBanner(tone, reason, context) {
  const banner = $("banner");
  banner.className = `banner is-${tone}`;
  void banner.offsetWidth; // restart the fade-in animation
  banner.classList.add("is-fresh");
  $("banner-reason").textContent = reason;
  $("banner-context").textContent = context;
}

function showError(message) {
  // Never show a pretend ACCEPT when a request fails.
  setBanner("bad", message, "REQUEST FAILED");
  $("last-event").textContent = "LAST EVENT / ERROR";
}

function setRaw(data) {
  $("raw-json").textContent = JSON.stringify(data, null, 2);
}

function renderTrace(dfa) {
  const list = $("trace");
  const count = $("trace-count");
  list.replaceChildren();
  count.classList.remove("is-bad");

  if (!dfa) {
    list.append(el("li", "trace-empty", "The DFA did not run for this request."));
    count.textContent = "";
    return;
  }
  if (dfa.trace.length === 0) {
    list.append(el("li", "trace-empty", "Empty input: the DFA stays in q0 and rejects."));
  }
  for (const step of dfa.trace) {
    const item = el("li", step.to === "qT" ? "is-trap" : "");
    item.append(el("span", "ch", step.character), el("span", "move", `${step.from} → ${step.to}`));
    list.append(item);
  }
  const n = dfa.trace.length;
  count.textContent = `${n} / ${n} CHARACTERS · ${dfa.accepted ? "VALID" : "INVALID"} FORMAT`;
  if (!dfa.accepted) count.classList.add("is-bad");
}

/* ---------- Rendering: gate panel + registry ---------- */

function currentRow() {
  return state.rows.find((row) => row.ticket_id === ticketInput.value);
}

function findPendingAdmission(){
  if(state.gate !== "OPEN") return null;

  for(const row of state.rows){
    for (const day of ["1","2","3"]){
      if(PENDING_STATES.includes(row.days[day])){
        return{
          ticketId: row.ticket_id, day: day
        };
      }
    }
  }

  return null;
}


function renderMealyTrace() {
  const list = $("mealy-trace");
  const count = $("mealy-trace-count");

  list.replaceChildren();

  // Find the current ticket and selected event day.
  const row = currentRow();
  const day = daySelect.value;

  // Read its saved Mealy history from the registry response.
  const steps = row?.mealy_trace?.[day] || [];

  count.textContent =
    `${steps.length} EVENT${steps.length === 1 ? "" : "S"}`;

  if (steps.length === 0) {
    list.append(
      el(
        "li",
        "mealy-trace-empty",
        "No Mealy transitions recorded for this ticket and day."
      )
    );
    return;
  }

  steps.forEach((step, index) => {
    const item = el("li", "mealy-trace-step");

    const event = el(
      "span",
      "mealy-trace-input",
      `${index + 1}. ${step.input}`
    );

    const transition = el(
      "strong",
      "mealy-trace-state",
      `${step.from} → ${step.to}`
    );

    const output = el(
      "span",
      "mealy-trace-output",
      step.outputs.join(" + ")
    );

    item.append(event, transition, output);
    list.append(item);
  });
}


function renderGatePanel() {
  const ticket = ticketInput.value;
  const day = daySelect.value;
  const row = currentRow();

  // Gate status
  const open = state.gate === "OPEN";
  // Change the gate image based on the flask gate status.
  const gateImage = $("gate-image");
  const imagePath = open ? "/gate-open.png" : "/gate-closed.png";
  // Only change the image if the gate status has changed to avoid unnecessary reloads.
  if(gateImage.getAttribute("src") !== imagePath){
    gateImage.src = imagePath;
  }
  gateImage.alt = open ? "Open entrance gate" : "Closed entrance gate";
  $("gate-status").className = `gate-status ${open ? "is-open" : "is-locked"}`;
  // Prevent another scan while the gate is processing a previous ticket.
  const verifyButton = $("verify-btn");
  verifyButton.disabled = open || Boolean(state.busy);
  const verifyWait = $("verify-wait");
  verifyWait.hidden = !open;
  $("gate-value").textContent = open ? "OPEN" : "LOCKED";
  const gateEvent = $("gate-event");
  gateEvent.textContent = state.gateEvent;
  gateEvent.hidden = !state.gateEvent;

  // Ticket summary: day access comes from the registry, or from the typed code's BBB part.
  $("summary-ticket").textContent = ticket || "—";
  const typedMask = /^EVT-([01]{3})-\d{5}$/.exec(ticket);
  const mask = row ? row.day_mask : typedMask ? typedMask[1] : "000";
  document.querySelectorAll(".day-chip").forEach((chip) => {
    const d = Number(chip.dataset.day);
    chip.classList.toggle("is-entitled", mask[d - 1] === "1");
    chip.classList.toggle("is-selected", String(d) === day);
  });

  // Ticket-day state from the registry
  const dayState = row ? row.days[day] : null;
  const pill = $("state-pill");
  pill.textContent = row ? dayState : "Not in registry";
  pill.classList.toggle("is-active", Boolean(row) && !["Unused", "Not entitled"].includes(dayState));

  // Sensor buttons: only the actions that make sense right now are enabled.
  const pending = PENDING_STATES.includes(dayState) && open;
  const inside = dayState === "Inside";
  setAction("passage", pending, true);
  setAction("timeout", pending, false);
  setAction("exit", inside, true);

  const pendingAdmission = findPendingAdmission();

  const differentTicket = pendingAdmission &&
    (
      pendingAdmission.ticketId !== ticket ||
      pendingAdmission.day !== day
    );

  const recoveryButton = $("return-pending");
  const pendingMessage = $("pending-message");

  recoveryButton.hidden = !differentTicket;
  pendingMessage.hidden = !differentTicket;

  if (differentTicket) {
    pendingMessage.textContent =
      `${pendingAdmission.ticketId} on Day ${pendingAdmission.day} ` +
      "is still waiting for passage or timeout.";
  }

  $("gate-caption").textContent = ticket
    ? `CURRENT STATE · ${ticket} / DAY ${day}`
    : "CURRENT STATE · NO TICKET ENTERED";

  renderMealyTrace();
}

$("return-pending").addEventListener("click", () => {
  const pending = findPendingAdmission();

  if (!pending) return;

  ticketInput.value = pending.ticketId;
  setDay(Number(pending.day));

  renderRegistry();
  renderGatePanel();
});

function setAction(kind, enabled, primary) {
  const button = document.querySelector(`[data-action="${kind}"]`);
  button.dataset.wasDisabled = !enabled;
  if (state.busy) return; // withBusy() re-applies the saved value when the request ends.
  button.disabled = !enabled;
  button.classList.toggle("is-primary", enabled && primary);
}

async function refreshRegistry() {
  const [tickets, status] = await Promise.all([api("/api/demo-tickets"), api("/api/status")]);
  state.rows = tickets.tickets;
  state.gate = status.gate;
  renderRegistry();
  renderGatePanel();
}

function renderRegistry() {
  const body = $("registry-body");
  body.replaceChildren();
  for (const row of state.rows) {
    const tr = document.createElement("tr");
    tr.classList.toggle("is-current", row.ticket_id === ticketInput.value);
    tr.title = `Load ${row.ticket_id}`;
    tr.addEventListener("click", () => {
      if (state.busy) return;
      ticketInput.value = row.ticket_id;
      ticketInput.parentElement.classList.remove("is-invalid");
      renderRegistry();
      renderGatePanel();
      ticketInput.focus();
    });

    const status = el("span", `badge ${row.status === "Active" ? "good" : "bad"}`, row.status);
    tr.append(
      el("td", "ticket", row.ticket_id),
      cell(status),
      el("td", "mask", row.day_mask),
      el("td", "", row.reentry_allowed ? "Allowed" : "Not allowed"),
    );
    for (const day of ["1", "2", "3"]) {
      const value = row.days[day];
      if (value === "Not entitled") tr.append(el("td", "not-entitled", value));
      else if (value === "Unused") tr.append(el("td", "", value));
      else tr.append(cell(el("span", "badge state", value)));
    }
    body.append(tr);
  }
  $("ticket-count").textContent = `${state.rows.length} SAMPLE TICKETS`;
  $("registry-updated").textContent = `Live snapshot · updated ${new Date().toLocaleTimeString()}`;
}

/* ---------- Small DOM helpers (textContent only, never innerHTML) ---------- */

function el(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
}

function cell(child) {
  const td = document.createElement("td");
  td.append(child);
  return td;
}

/* ---------- Start ---------- */
renderGatePanel();
refreshRegistry().catch((error) => showError(error.message));
