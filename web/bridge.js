"use strict";

// Remove the legacy copy without reading or transmitting it.
try { localStorage.removeItem("hapa_janus_world_dev_token_v1"); } catch { /* Storage disabled. */ }

const el = {
  baseUrl: document.getElementById("baseUrl"),
  connection: document.getElementById("connection"),
  banner: document.getElementById("banner"),
  pillHealth: document.getElementById("pillHealth"),
  pillCaps: document.getElementById("pillCaps"),
  pillLatest: document.getElementById("pillLatest"),
  pillTime: document.getElementById("pillTime"),
  pillEventsCount: document.getElementById("pillEventsCount"),
  pillUnhandled: document.getElementById("pillUnhandled"),
  pillNodeSnaps: document.getElementById("pillNodeSnaps"),
  since: document.getElementById("since"),
  filter: document.getElementById("filter"),
  eventsList: document.getElementById("eventsList"),
  eventDetail: document.getElementById("eventDetail"),
  stateJson: document.getElementById("stateJson"),
  cmdType: document.getElementById("cmdType"),
  cmdId: document.getElementById("cmdId"),
  cmdActor: document.getElementById("cmdActor"),
  cmdData: document.getElementById("cmdData"),
  cmdRes: document.getElementById("cmdRes"),
  snapNodeId: document.getElementById("snapNodeId"),
  snapBaseUrl: document.getElementById("snapBaseUrl"),
  snapOk: document.getElementById("snapOk"),
  snapCaps: document.getElementById("snapCaps"),
  snapHealth: document.getElementById("snapHealth"),
  snapErr: document.getElementById("snapErr"),
  snapRes: document.getElementById("snapRes"),
};

const state = {
  controller: null,
  request: null,
  writing: false,
  connected: false,
  paused: false,
  events: [],
  selectedSeq: null,
  lastState: null,
  healthOk: null,
  capsOk: null,
  latestSeq: 0,
  timers: { health: null, events: null, snapshot: null },
};

function showBanner(msg) {
  el.banner.style.display = msg ? "block" : "none";
  el.banner.textContent = msg || "";
}

function setPill(pill, text, cls) {
  pill.className = "pill" + (cls ? " " + cls : "");
  pill.textContent = text;
}

function nowIso() {
  return new Date().toISOString();
}

async function httpJson(path, body) {
  const current = state.controller;
  if (!current) throw new Error("Disconnected");
  const response = path === "/health"
    ? await fetch(path, { mode: "same-origin", redirect: "error", cache: "no-store", signal: current.signal })
    : await state.request(path, body);
  if (!response.ok) throw new Error(path.split("?")[0] + " returned " + response.status);
  const data = await response.json();
  if (current.signal.aborted || !data) throw new Error("Request interrupted");
  return data;
}

function pretty(obj) {
  return JSON.stringify(obj, null, 2);
}

function copyText(text) {
  try {
    navigator.clipboard.writeText(String(text || ""));
  } catch {
    return;
  }
}

function renderEvents() {
  const filter = String(el.filter.value || "").trim().toLowerCase();
  el.eventsList.replaceChildren();

  const items = state.events.filter((e) => {
    if (!filter) return true;
    return String(e.type || "").toLowerCase().includes(filter);
  });

  for (const e of items.slice().reverse()) {
    const row = document.createElement("div");
    row.className = "eventRow" + (state.selectedSeq === e.seq ? " active" : "");
    row.onclick = () => {
      state.selectedSeq = e.seq;
      el.eventDetail.textContent = pretty(e);
      renderEvents();
    };

    const left = document.createElement("div");
    left.className = "eventSeq";
    left.textContent = String(e.seq);

    const right = document.createElement("div");
    const t = document.createElement("div");
    t.className = "eventType";
    t.textContent = String(e.type || "");

    const meta = document.createElement("div");
    meta.className = "eventMeta";
    const ts = e.ts ? new Date(Number(e.ts)).toISOString() : "—";
    const actor =
      e.actor && (e.actor.id || e.actor.kind) ? String((e.actor.kind || "actor") + ":" + (e.actor.id || "")) : "—";
    meta.textContent = "ts=" + ts + "  actor=" + actor;

    right.appendChild(t);
    right.appendChild(meta);

    row.appendChild(left);
    row.appendChild(right);
    el.eventsList.appendChild(row);
  }

  if (items.length === 0) {
    const empty = document.createElement("div");
    empty.className = "mini";
    empty.style.padding = "12px";
    empty.textContent = "No events (or filtered out).";
    el.eventsList.appendChild(empty);
  }
}

function updateHud() {
  const latest = state.latestSeq || 0;
  setPill(el.pillLatest, "latest_seq: " + latest, latest > 0 ? "ok" : "");

  if (state.healthOk === true) setPill(el.pillHealth, "health: ok", "ok");
  else if (state.healthOk === false) setPill(el.pillHealth, "health: bad", "bad");
  else setPill(el.pillHealth, "health: unknown", "");

  if (state.capsOk === true) setPill(el.pillCaps, "caps: ok", "ok");
  else if (state.capsOk === false) setPill(el.pillCaps, "caps: bad", "bad");
  else setPill(el.pillCaps, "caps: unknown", "");

  setPill(el.pillTime, "last: " + nowIso(), "");

  const evCount =
    state.lastState && state.lastState.counts && typeof state.lastState.counts.events === "number" ? state.lastState.counts.events : "—";
  const unhandled =
    state.lastState && state.lastState.state && Array.isArray(state.lastState.state.unhandled)
      ? state.lastState.state.unhandled.length
      : "—";
  const nodeSnaps = state.lastState && state.lastState.node_snapshots ? Object.keys(state.lastState.node_snapshots).length : "—";

  setPill(el.pillEventsCount, "events: " + evCount, typeof evCount === "number" ? "" : "");
  setPill(el.pillUnhandled, "unhandled: " + unhandled, typeof unhandled === "number" && unhandled > 0 ? "warn" : "");
  setPill(el.pillNodeSnaps, "node_snapshots: " + nodeSnaps, typeof nodeSnaps === "number" && nodeSnaps > 0 ? "ok" : "");
}

async function refreshHealth() {
  const data = await httpJson("/health");
  state.healthOk = data.ok === true;
  if (typeof data.latest_seq === "number") state.latestSeq = data.latest_seq;
  updateHud();
  if (!state.healthOk) throw new Error("Health check failed");
}

async function refreshCaps() {
  const data = await httpJson("/ui/capabilities");
  state.capsOk = data.service === "hapa-janus-world-node";
  updateHud();
  if (!state.capsOk) throw new Error("Unexpected service");
}

async function refreshState() {
  const data = await httpJson("/ui/world/state");
  state.lastState = data;
  el.stateJson.textContent = pretty(data);
  if (typeof data.latest_seq === "number") state.latestSeq = data.latest_seq;
  updateHud();
}

async function tailEventsOnce() {
  if (state.paused) return;
  const since = Math.max(0, parseInt(String(el.since.value || "0"), 10) || 0);
  const data = await httpJson("/ui/world/events?since=" + since + "&limit=200");
  if (state.paused) return;
  for (const event of data.events || []) {
    if (!event || typeof event.seq !== "number") continue;
    if (!state.events.some(e => e.seq === event.seq)) state.events.push(event);
  }
  state.events.sort((a, b) => a.seq - b.seq);
  const last = state.events[state.events.length - 1];
  if (last) el.since.value = String(last.seq);
  renderEvents();
  if (typeof data.latest_seq === "number") state.latestSeq = data.latest_seq;
  updateHud();
}

const writes = ["btnSendCmd", "btnSendSnap", "btnSelfTest"];
function controls() {
  document.getElementById("btnConnect").disabled = !!state.controller || state.writing;
  document.getElementById("btnDisconnect").disabled = !state.controller;
  for (const id of writes) document.getElementById(id).disabled = !state.connected || state.writing;
  for (const id of ["btnTail", "btnPause", "btnRefreshState"]) {
    document.getElementById(id).disabled = !state.connected;
  }
}

function disconnect() {
  state.connected = false;
  state.controller?.abort();
  state.controller = null;
  for (const timer of Object.values(state.timers)) clearTimeout(timer);
  el.connection.textContent = "Disconnected. Displayed data may be stale.";
  controls();
}

// Each stream waits for its preceding read. A failure stops all timers.
async function read(action) {
  const current = state.controller;
  if (!current) return;
  try {
    await action();
  } catch (error) {
    if (current !== state.controller) return;
    disconnect();
    showBanner("Updates stopped. Check the local address and cookies, then connect again. " + error.message);
  }
}

function schedule(key, action, delay) {
  const current = state.controller;
  state.timers[key] = setTimeout(async () => {
    if (current !== state.controller) return;
    await read(action);
    if (current === state.controller) schedule(key, action, delay);
  }, delay);
}

async function connect() {
  if (state.controller || state.writing) return;
  const current = new AbortController();
  state.controller = current;
  state.request = createJanusSession(fetch, current.signal);
  state.events = [];
  state.selectedSeq = null;
  state.healthOk = state.capsOk = state.lastState = null;
  state.latestSeq = 0;
  el.eventDetail.textContent = "{}";
  el.stateJson.textContent = "{}";
  el.since.value = "0";
  el.connection.textContent = "Connecting…";
  showBanner("");
  controls();
  renderEvents();
  updateHud();
  for (const action of [refreshCaps, refreshHealth, refreshState, tailEventsOnce]) {
    await read(action);
    if (current !== state.controller) return;
  }
  state.connected = true;
  el.connection.textContent = "Connected to local Janus";
  controls();
  schedule("health", refreshHealth, 2500);
  schedule("snapshot", refreshState, 3500);
  schedule("events", tailEventsOnce, 1200);
}

function safeJsonParse(text, fallback) {
  const raw = String(text || "").trim();
  if (!raw) return fallback;
  return JSON.parse(raw);
}

async function sendCommand() {
  const type = String(el.cmdType.value || "").trim();
  if (!type) throw new Error("Missing command type");
  const data = safeJsonParse(el.cmdData.value, {});
  const actor = safeJsonParse(el.cmdActor.value, null);

  const body = { type, data };
  const cmdId = String(el.cmdId.value || "").trim();
  if (cmdId) body.command_id = cmdId;
  if (actor) body.actor = actor;

  const res = await httpJson("/ui/world/commands", body);
  el.cmdRes.textContent = pretty(res);

  const ev = res && res.event;
  if (ev && typeof ev.seq === "number") {
    const s = Math.max(0, ev.seq - 1);
    el.since.value = String(s);
  }

  await read(tailEventsOnce);
  await read(refreshState);
}

async function sendSnapshot() {
  const nodeId = String(el.snapNodeId.value || "").trim();
  if (!nodeId) throw new Error("Missing node_id");
  const body = { node_id: nodeId };

  const bu = String(el.snapBaseUrl.value || "").trim();
  if (bu) body.base_url = bu;

  const okRaw = String(el.snapOk.value || "").trim();
  if (okRaw === "true") body.ok = true;
  if (okRaw === "false") body.ok = false;

  const caps = String(el.snapCaps.value || "").trim();
  if (caps) body.capabilities = JSON.parse(caps);

  const health = String(el.snapHealth.value || "").trim();
  if (health) body.health = JSON.parse(health);

  const err = String(el.snapErr.value || "").trim();
  if (err) body.error = JSON.parse(err);

  const res = await httpJson("/ui/world/node-snapshots", body);
  el.snapRes.textContent = pretty(res);

  await read(tailEventsOnce);
  await read(refreshState);
}

async function write(action, output) {
  if (!state.connected || state.writing) return;
  state.writing = true;
  controls();
  output.textContent = "Sending…";
  try {
    await action();
  } catch (error) {
    output.textContent = "Write unconfirmed. Check the event tape before submitting again.";
    if (state.controller) disconnect();
    showBanner(error.message);
  } finally {
    state.writing = false;
    controls();
  }
}

document.getElementById("btnConnect").onclick = connect;
document.getElementById("btnDisconnect").onclick = disconnect;
document.getElementById("btnTail").onclick = () => {
  state.paused = false;
  document.getElementById("btnPause").textContent = "Pause";
  read(tailEventsOnce);
};
document.getElementById("btnPause").onclick = () => {
  state.paused = !state.paused;
  document.getElementById("btnPause").textContent = state.paused ? "Resume" : "Pause";
};
document.getElementById("btnClearEvents").onclick = () => {
  state.events = [];
  state.selectedSeq = null;
  el.eventDetail.textContent = "{}";
  renderEvents();
};
document.getElementById("btnCopyEvent").onclick = () => copyText(el.eventDetail.textContent);
document.getElementById("btnRefreshState").onclick = () => read(refreshState);
document.getElementById("btnCopyState").onclick = () => copyText(el.stateJson.textContent);
document.getElementById("btnSendCmd").onclick = () => write(sendCommand, el.cmdRes);
document.getElementById("btnCopyCmdRes").onclick = () => copyText(el.cmdRes.textContent);
document.getElementById("btnSendSnap").onclick = () => write(sendSnapshot, el.snapRes);
document.getElementById("btnCopySnapRes").onclick = () => copyText(el.snapRes.textContent);
document.getElementById("btnSelfTest").onclick = () => write(async () => {
  await refreshHealth();
  await refreshCaps();
  await sendCommand();
}, el.cmdRes);

el.baseUrl.value = window.location.origin;
connect();
