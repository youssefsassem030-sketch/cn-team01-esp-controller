// app.js - the client side of the dashboard.
//
// "Real time" is done with polling: every POLL_MS the page asks the ESP32
// GET /api/status. When any phone changes the LED or someone touches the pin,
// every phone sees it at its next poll (at most POLL_MS later).

const POLL_MS = 500;          // status refresh interval
const CLIENTS_MS = 3000;      // device list refresh interval

const $ = (id) => document.getElementById(id);
let lastTouches = null;

function setConn(ok, text) {
  const b = $("conn");
  b.textContent = text;
  b.className = "badge " + (ok ? "ok" : "bad");
}

function showStatus(s) {
  const led = $("led-state");
  led.textContent = s.led.toUpperCase();
  led.className = "pill " + s.led;

  const t = $("touches");
  if (lastTouches !== null && s.touches !== lastTouches) {
    t.classList.remove("bump"); void t.offsetWidth; t.classList.add("bump");
  }
  t.textContent = s.touches;
  lastTouches = s.touches;
}

// fetch with a timeout so a lost request never freezes the page
async function api(path, options = {}) {
  const ctrl = new AbortController();
  const timer = setTimeout(() => ctrl.abort(), 3000);
  try {
    const r = await fetch(path, { ...options, signal: ctrl.signal, cache: "no-store" });
    if (r.status === 403) { location.reload(); }   // lost access -> show 403 page
    const data = await r.json();
    return { ok: r.ok, status: r.status, data };
  } finally {
    clearTimeout(timer);
  }
}

async function pollStatus() {
  try {
    const r = await api("/api/status");
    if (r.ok) { showStatus(r.data); setConn(true, "online"); }
  } catch (e) {
    setConn(false, "offline");
  }
  setTimeout(pollStatus, POLL_MS);     // schedule next poll after this one finished
}

async function setLed(state) {
  try {
    const r = await api("/api/led", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ state }),
    });
    if (r.ok) showStatus({ led: r.data.led, touches: lastTouches ?? 0 });
  } catch (e) {
    setConn(false, "offline");
  }
}

async function allowMac(mac) {
  const r = await api("/api/allow", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ mac }),
  });
  if (!r.ok) alert(r.data.error || "failed");
  loadClients();
}

async function loadClients() {
  try {
    const r = await api("/api/clients");
    if (!r.ok) return;
    const body = $("clients");
    body.innerHTML = "";
    if (r.data.length === 0) {
      body.innerHTML = '<tr><td colspan="3">no devices</td></tr>';
    }
    for (const c of r.data) {
      const tr = document.createElement("tr");
      const access = c.allowed
        ? '<span class="yes">allowed</span>'
        : '<span class="no">denied</span><button data-mac="' + c.mac + '">Allow</button>';
      tr.innerHTML = '<td class="mac">' + c.mac + "</td><td>" + (c.ip || "-") + "</td><td>" + access + "</td>";
      body.appendChild(tr);
    }
  } catch (e) { /* next round */ }
}

async function measureLatency() {
  const out = $("latency-out");
  const times = [];
  out.textContent = "measuring…";
  for (let i = 0; i < 10; i++) {
    const t0 = performance.now();
    try { await api("/api/status"); } catch (e) { continue; }
    times.push(performance.now() - t0);
  }
  if (!times.length) { out.textContent = "all requests failed"; return; }
  const avg = times.reduce((a, b) => a + b, 0) / times.length;
  out.textContent =
    times.map((t, i) => "#" + (i + 1) + ": " + t.toFixed(1) + " ms").join("\n") +
    "\n\naverage: " + avg.toFixed(1) + " ms  (min " + Math.min(...times).toFixed(1) +
    ", max " + Math.max(...times).toFixed(1) + ")";
}

// ---- wire up the page
$("btn-on").onclick = () => setLed("on");
$("btn-off").onclick = () => setLed("off");
$("btn-latency").onclick = measureLatency;
$("clients").onclick = (e) => {
  const mac = e.target.dataset && e.target.dataset.mac;
  if (mac) allowMac(mac);
};
$("allow-form").onsubmit = (e) => {
  e.preventDefault();
  const mac = $("allow-mac").value.trim();
  if (mac) { allowMac(mac); $("allow-mac").value = ""; }
};
$("poll-ms").textContent = POLL_MS;

pollStatus();
loadClients();
setInterval(loadClients, CLIENTS_MS);
