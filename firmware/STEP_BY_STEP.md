# Step-by-step guide — from unboxing to the demo

## Part 0 — Admin (do first)
1. Submit the team form **before 3 Dec** (https://forms.gle/PNB3cw3FB54VRVyr5). If you missed it, contact the instructor now.
2. Buy one ESP32 dev board (classic ESP32, e.g. ESP32-WROOM-32 DevKit). You also need a **data** USB cable and one jumper wire.
3. One member creates a GitHub repository (e.g. `cn-team-NN-esp-controller`) and adds the other two as collaborators.

## Part 1 — Laptop software
1. Install **Thonny** (thonny.org) and **Python 3**.
2. Optional: install **VS Code**, and **Git** (Windows: "Git for Windows", which also gives Git Bash).
3. Check that curl works: `curl --version` (built into Windows 10/11, macOS and Linux).
4. If the board is not detected when plugged in, install the USB driver: **CP210x** (Silicon Labs) or **CH340**, depending on the chip next to the USB port.

## Part 2 — Flash MicroPython 1.29+
1. Plug in the ESP32.
2. In Thonny: **Tools → Options → Interpreter** → choose *MicroPython (ESP32)* → pick the port → **Install or update MicroPython (esptool)**.
3. Family **ESP32**, variant **Espressif • ESP32 / WROOM**, version **1.29.0 or newer** → Install. If it hangs on "Connecting…", hold the **BOOT** button until it starts.
4. In the Thonny shell, type `import os; os.uname()` and check that the version is ≥ 1.29.

## Part 3 — Put the code on the board
1. Unzip the project. Open `firmware/config.py` and set:
   - `TEAM_NUMBER = "07"` (your number) → SSID becomes `CN-Team07`
   - `WIFI_PASSWORD = "..."` (8+ characters)
2. In Thonny: **View → Files**. Top pane = laptop, bottom = board. In the top pane, go to the `firmware` folder, select **all files and the `www` folder**, right-click → **Upload to /**.
   (Alternative: `pip install mpremote`, then `mpremote cp -r firmware/. :`)
3. The board should now contain `main.py, controller.py, config.py, wifi_ap.py, http_server.py, api.py, access_control.py, hardware.py, compat.py` and `www/index.html, www/style.css, www/app.js`.
4. Press the **EN/RST** button on the board. The Thonny shell should show:
   ```
   [wifi] access point 'CN-Team07' is up (WPA2), channel 6
   [touch] GPIO 4 baseline = ...
   [tcp] listening on port 80
   ```
   Don't touch the wire during the first second after reset, because that is when it calibrates.
5. Plug the jumper wire into **GPIO 4** (pin labelled D4/G4). Wrap a bit of aluminium foil around the free end.

## Part 4 — Register the phones and the laptop
1. On every phone, first open the Wi-Fi settings for CN-TeamNN and switch off MAC randomization:
   - **iPhone:** Settings → Wi-Fi → (i) next to CN-TeamNN → *Private Wi-Fi Address* → **Off**
   - **Android:** Wi-Fi → CN-TeamNN → gear → Privacy → **Use device MAC**
   - **Windows laptop:** Settings → Network → Wi-Fi → *Random hardware addresses* → **Off**
   - **Mac laptop:** Wi-Fi details → *Private Wi-Fi address* → **Off**
2. Join CN-TeamNN. If the phone says "No internet, stay connected?" choose **Yes / Keep**. On Android, also **turn off mobile data**, otherwise the browser may try to use 4G/5G instead.
3. Open **http://192.168.4.1/** (type the `http://`). You get the red **403** page with your MAC. Write it down.
4. Add all MACs to `ALLOWED_MACS` in `config.py`, upload `config.py` again, and press reset.
5. Reload the page. The dashboard should appear.

## Part 5 — Test everything (do each test, tick it off)
| # | Test | Expected |
|---|---|---|
| 1 | Phone joins, dashboard opens | badge "online" |
| 2 | Power ON / Power OFF on phone A | blue LED on board on/off, pill shows ON/OFF |
| 3 | Watch phone B while pressing on phone A | B changes within ~0.5 s |
| 4 | Touch the wire 10 times slowly | counter goes up by exactly 10 on both phones |
| 5 | Laptop: `bash tools/demo_tests.sh` | 200, 200, 200, 400, 400, 404, 404, 200 |
| 6 | Laptop: `nc 192.168.4.1 80`, type `GET /`, press Ctrl+C | dashboards keep working |
| 7 | A 4th phone that is **not** registered opens 192.168.4.1 | 403 page with its MAC |
| 8 | That phone: `/api/status` | 403 JSON |
| 9 | On a registered phone, press **Allow** next to that phone in the device list | 4th phone reloads → dashboard |
| 10 | Serial console in Thonny | one ALLOW/DENY line per request |

Windows has no `nc`. Use Git Bash with ncat (from nmap.org), or `telnet 192.168.4.1 80` after enabling the Telnet client.
Touch counts double or miss touches? Change `TOUCH_PRESS_RATIO` in config.py (0.2–0.4). The board prints `[touch] touch #N` for every counted touch.

## Part 6 — Measure the two metrics (2 points)
**Latency**
1. Stand 1 m from the board. Press **Measure 10×** on the dashboard and write down the 10 values and the average (screenshot it).
2. Repeat at the far end of the room.
3. Laptop cross-check: `python tools/measure_latency.py`.
4. Put the numbers in README section 6.1 and write one or two sentences comparing them.

**Touch delay**
1. Film the wire and the phone screen together in one shot, at 60 fps if possible (slow-motion is even better).
2. Touch the wire 10 times, 2 s apart.
3. In a video player that steps frame by frame, count the frames from the finger touching to the number changing. Delay = frames × (1000 / fps) ms.
4. Average the 10 values and compare with the 500 ms polling interval + 100 ms touch sampling (expected ≈ 300–350 ms on average, at most ~650 ms).
5. Put the numbers in README section 6.2.

## Part 7 — GitHub (every member must commit!)
Commits are graded per person, so each member commits **their own part from their own account**:
1. Member 1: `wifi_ap.py`, `http_server.py`, `compat.py`, README sections 4.1–4.3
2. Member 2: `api.py`, `www/*`, `controller.py`, README section 4.4 + API table
3. Member 3: `access_control.py`, `hardware.py`, `tools/*`, `desktop_sim/*`, README sections 5–6

Spread the work over several commits with clear messages (e.g. "Add non-blocking poll loop", "Handle client disconnects"). Don't dump everything in one commit.
```
git clone https://github.com/<you>/cn-team-NN-esp-controller.git
cd cn-team-NN-esp-controller
git add firmware/http_server.py
git commit -m "Add non-blocking TCP server with select.poll"
git push
```
Fill in names, team number and the measured numbers in README.md. Make sure the real Wi-Fi password is not the one shown in the repo if you care about that.

## Part 8 — Demo day
**Before you walk in:** board powered (a power bank works) and running for ≥ 1 min, both phones registered and on the dashboard, laptop on CN-TeamNN with a terminal open in the repo, Thonny serial console visible, GitHub link ready.

**Order the TA will probably follow (20 pts):**
1. Phones on WPA2 network with DHCP IPs → show the device list (2)
2. Two phones + laptop at once → both phones polling while running curl (2)
3. `nc` half request → dashboards still update (2)
4. Dashboard on phone (2)
5. Power ON/OFF, state shown (2)
6. 10 touches → +10 within 2 s (3)
7. Change on phone A shows on B (2)
8. `hello` body → 400, `/nothing-here` → 404 (1)
9. TA's phone → 403 page (1); TA's laptop/phone curl → 403 JSON (1)
10. Add TA's phone: TA turns off private address, opens page, reads MAC → you press **Allow** in the device list (or type the MAC in the "Allow MAC" box) → TA reloads → dashboard (1)

## Part 9 — Oral defence (each member ≈ 1 min)
Every member should be able to answer all of these, pointing at the code:
- Why can't a TCP server simply call `accept()` and `recv()` in a blocking loop? (one slow client would block everyone → poll + non-blocking sockets, `http_server.py`)
- How do you know a request is complete? (`\r\n\r\n` + Content-Length, `parse_request`)
- What happens when the client disconnects in the middle? (`recv` returns `b''` → `_close`; try/except; 5 s idle timeout)
- How does the server get the MAC when the socket only gives an IP? (`ap.status('stations')`, needs 1.29+, `access_control.py`)
- Why 403 before 404? (don't tell strangers which paths exist)
- Three limitations of MAC filtering? (spoofing, randomization, only one link / no user identity)
- How is "real time" done and what is the worst-case delay? (500 ms polling + 100 ms sampling)
- How does the touch counter avoid counting a touch twice? (two thresholds, hysteresis, `hardware.py`)
- What does WPA2 protect, and what does DHCP do? (encryption + authentication with the PSK; automatic IP leases from 192.168.4.2)
- What does `Connection: close` mean and why did you choose it?
