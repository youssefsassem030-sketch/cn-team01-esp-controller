# ESP Controller — CSEN B403 Course Project (Team NN)

An ESP32 that runs its own WPA2 Wi-Fi network and its own web server. Registered phones open
`http://192.168.4.1/` and get a dashboard with **Power ON / Power OFF** buttons for the built-in LED,
a live **touch counter** for the wire on GPIO 4, and a list of connected devices. Unregistered devices
get **403 Forbidden**, with their own MAC address shown.

|Member|Name|Main responsibility|
|-|-|-|
|1|*youssef sherif*|Network + transport layer (`wifi\_ap.py`, `http\_server.py`)|
|2|*ahmed hassan*|Application layer + dashboard (`api.py`, `www/`)|
|3|*name*|Access control, monitoring, hardware, metrics (`access\_control.py`, `hardware.py`, `tools/`)|

\---

## 1\. Repository layout

```
firmware/              <- everything here is uploaded to the ESP32
  main.py              runs automatically at boot, calls controller.run()
  controller.py        creates all parts and runs the main loop
  config.py            team number, Wi-Fi password, allow-list, pins, timeouts
  wifi\_ap.py           Network/link layer: WPA2 access point (+ built-in DHCP)
  http\_server.py       Transport layer: non-blocking TCP server with select.poll()
  api.py               Application layer: HTTP routes, JSON API, status codes, logging
  access\_control.py    IP -> MAC lookup and the MAC allow-list
  hardware.py          LED and touch counter
  compat.py            timing helpers (lets the code also run in the simulator)
  www/index.html, style.css, app.js   the dashboard served by the ESP32
tools/
  demo\_tests.sh        all TA curl commands in one script
  measure\_latency.py   10x round-trip time of GET /api/status from the laptop
desktop\_sim/           run the firmware on a laptop without a board (for development)
docs/STEP\_BY\_STEP.md   setup, testing, measuring and demo guide
```

## 2\. Setup steps

1. **Flash MicroPython 1.29.0 or newer.** In Thonny: *Tools → Options → Interpreter →
MicroPython (ESP32) → Install or update MicroPython*. Pick the ESP32 variant and the newest
version. Check it in the shell: `import os; os.uname()`.
2. **Edit `firmware/config.py`:** `TEAM\_NUMBER`, `WIFI\_PASSWORD` (8+ characters).
3. **Upload** every file in `firmware/` to the board, **including the `www` folder**. In Thonny:
*View → Files*, select the files, right-click, *Upload to /*.
Or: `mpremote cp -r firmware/. :`
4. Press the **EN/RST** button. The serial console shows the access point and `listening on port 80`.
5. On each phone, **turn off MAC randomization** for `CN-TeamNN`: iPhone → *Private Wi-Fi Address: Off*;
Android → *Privacy: Use device MAC*. Join the network and open `http://192.168.4.1/`.
You get the 403 page with your MAC on it.
6. Add those MACs to `ALLOWED\_MACS` in `config.py`, upload `config.py` again and reset.
You can also add one from an already-allowed phone with the **Allow** button.
7. Plug a jumper wire into **GPIO 4**. Aluminium foil on the free end works well.

Test without hardware: `python desktop\_sim/run\_sim.py` and open `http://127.0.0.1:8080/`.
To simulate a touch, create a file `desktop\_sim/TOUCH`, then delete it.

## 3\. API

|Request|Reply|
|-|-|
|`GET /api/status`|`200 {"led": "on"/"off", "touches": N}`|
|`POST /api/led` body `{"state":"on"}` or `{"state":"off"}`|`200 {"led": "on"}`|
|`GET /api/clients`|`200 \[{"mac": "...", "ip": "...", "allowed": true}, ...]`|
|`POST /api/allow` body `{"mac":"aa:bb:.."}` *(extra)*|`200 {"mac": "...", "allowed": true}`|
|`POST /api/remove` body `{"mac":"aa:bb:.."}` *(extra)*|`200 {"mac": "...", "allowed": false}`|

|Code|When|
|-|-|
|200|request worked|
|400|body is not JSON, JSON is not an object, `state` is not `"on"`/`"off"`, malformed or oversized HTTP request|
|403|the MAC address is not on the allow-list **or cannot be found** (HTML page for pages, JSON for `/api/\*`)|
|404|any other path, or a wrong method on a known path (e.g. `GET /api/led`)|

Checks run in this order: **access control (403) → malformed request (400) → route (404 / handler)**.
An unregistered device therefore never learns which paths exist.

Each request writes one line to the serial console:

```
ALLOW 192.168.4.2 a4:c3:f0:11:22:33 GET /api/status 200
DENY 192.168.4.5 5e:01:9a:44:55:66 GET / 403
```

## 4\. Design decisions, layer by layer

### 4.1 Wi-Fi and WPA2 (link layer)

* The ESP32 runs in **access-point mode** (`network.AP\_IF`). The station interface is turned off,
so the board never needs university Wi-Fi or the internet.
* SSID `CN-TeamNN`, `authmode=AUTH\_WPA2\_PSK`. WPA2-PSK runs a 4-way handshake that derives
per-session keys from the password. Frames are AES-CCMP encrypted, so neighbours cannot read
the traffic or join without the password.
* The channel is fixed (6) so it is predictable. `max\_clients` is raised to 8, because the ESP-IDF
default can be too low for 2 phones + laptop + TA phone + an unregistered test phone.

### 4.2 IP and DHCP (network layer)

* The ESP32 is `192.168.4.1/24` and the gateway. Its **built-in DHCP server** (part of the lwIP
stack) leases `192.168.4.2, .3, …` to clients, so phones need no manual configuration.
* The access point keeps a table of associated stations. On MicroPython ≥ 1.29,
`ap.status('stations')` returns each station's **MAC together with its DHCP IP**. That table is
the only link between the IP we see on the socket and the MAC we authorize.

### 4.3 TCP and the server loop (transport layer)

* Our own server on top of `socket`: `socket() → setsockopt(SO\_REUSEADDR) → bind(0.0.0.0:80) → listen(5)`, all **non-blocking**.
* **One thread + `select.poll()`.** The listening socket and every client socket are registered.
One loop accepts new connections, reads available bytes, and sends responses in pieces when the
socket is full (`POLLOUT`). No client can block another, so two phones and a laptop are served
at the same time. We chose this over threads because MicroPython threads on ESP32 are limited
and use a lot of RAM.
* **Per-client buffer.** TCP is a byte stream, so a request may arrive in several segments. We
buffer until we have `\\r\\n\\r\\n` plus `Content-Length` body bytes.
* **Robustness.** `recv()` returning `b''`, `ECONNRESET`, `POLLHUP/POLLERR`, or no data for 5 s
closes only that socket. Requests over 4 KB get 400, and at most 8 sockets are open at once.
Every socket call and the handler are wrapped in `try/except`, so a client that disconnects in
the middle of a request (the `nc` test) never stops the server.
* The same loop reads the touch pad every 100 ms (`poll()` waits at most 20 ms), so no extra
thread or timer interrupt is needed.

### 4.4 HTTP and the JSON API (application layer)

* We parse HTTP/1.1 by hand: request line, headers, body by `Content-Length`. The query string is
ignored. Every response has `Content-Type`, `Content-Length`, `Cache-Control: no-store` and
`Connection: close` (one request per connection, which keeps server state simple).
* The dashboard (`index.html`, `style.css`, `app.js`) is stored on the ESP32's flash and served
from `/`. It uses no external libraries, because the phones have no internet on this network.
* **Real time by polling.** Each phone requests `GET /api/status` every **500 ms**, so a change made
on one phone (or a touch) shows on all phones within about 0.5 s. That is well inside the 2 s
requirement, and a few requests per second are easy for the ESP32. WebSockets would be faster
but need an upgrade handshake and framing on top of our own server. That is more code and more
RAM for little gain.
* **Touch counting.** The baseline is the average of 20 readings at boot. A touch is counted once,
when the reading moves more than 30 % from the baseline. The pad must come back within 15 %
before another touch can count (hysteresis), so one long or shaky touch counts exactly once.
The baseline slowly follows the untouched value to compensate for drift.

## 5\. MAC-based access control

**How it works.** For every request: take the client IP from `accept()` → look it up in the AP's
station table → get the MAC → check the allow-list (set of normalized `aa:bb:cc:dd:ee:ff`
strings). If the MAC is not on the list, or cannot be found at all, the reply is 403. The 403 page
shows the visitor's MAC so it can be registered. The list starts from `config.ALLOWED\_MACS`.
Devices added at run time (dashboard **Allow** button / `POST /api/allow`) are saved to
`allowlist.json` on flash and survive a reboot. Only allowed devices can change the list.

**Limitations**

1. **MAC spoofing.** The MAC is sent in clear text in every Wi-Fi frame header. Anyone in range can
sniff an allowed MAC and copy it onto their device. It identifies a device, but it does not prove it.
2. **MAC randomization.** Modern phones use a random "private" MAC per network and may rotate it.
Users must turn it off, otherwise a registered phone locks itself out.
3. **Only works inside one link.** The ESP32 can see MACs only because the clients are directly
associated with it. Behind a router, every request would carry the router's MAC.
4. **No user identity, no encryption at the HTTP level.** Anyone using an allowed phone is
allowed. HTTP is plain text, protected only by WPA2, and anyone who knows the Wi-Fi password
can read other clients' traffic.
5. **IP-to-MAC mapping can be stale or spoofed.** A device that sets a static IP equal to an allowed
phone's DHCP lease could, in some situations, be mistaken for it.

## 6\. Performance metrics

Measured on *date*, at least 10 measurements each. Fill in your own numbers.

### 6.1 Latency — round-trip time of `GET /api/status`

Measured with the dashboard's **Latency test** button (`performance.now()` around `fetch()`).
Laptop cross-check: `tools/measure\_latency.py`.

|Position|Run 1–10 (ms)|Average|Min|Max|
|-|-|-|-|-|
|Phone 1 m from ESP32|…|**66 ms**|51|106|
|Phone at far end of room (\~… m)|…|**189 ms**|92|691|
|Laptop (curl), 1 m|…|**… ms**|…|…|

Comparison: *e.g. "Far end was X ms slower on average and had higher variance. A weaker signal
means lower data rates and more retransmissions at the link layer."*

### 6.2 Touch delay — from touching the wire to the counter changing on the phone

We filmed the wire and the phone screen together in slow motion at 240 fps

(1 frame = 4.17 ms) and counted the frames from the finger touching the wire

until the counter on the phone changed. 10 touches were measured.

|Touch|1|2|3|4|5|6|7|8|9|10|**Average**|
|-|-|-|-|-|-|-|-|-|-|-|-|
|Delay (ms)|258|333|171|83|250|375|188|496|288|104|**255**|

Comparison with our polling interval: the ESP32 reads the touch pin every 100 ms and the dashboard polls GET /api/status every 500 ms, so we expected a delay between about 0 and 650 ms, with an average of about 300 ms. Our measured average of 255 ms and maximum of 496 ms fit this expectation. The values vary a lot because the delay depends on when the touch happens within the 500 ms polling cycle: a touch just before a poll appears almost immediately, a touchjust after a poll waits almost the full 500 ms. All touches appeared well

within the 2-second requirement. A shorter polling interval would reduce the

delay, but each phone would then send more requests to the ESP32.



7\. Demo checklist (rehearse before the appointment)



