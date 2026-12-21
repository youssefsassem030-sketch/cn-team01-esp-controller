# config.py - every setting your team may need to change lives here.
#
# Edit TEAM_NUMBER, WIFI_PASSWORD and ALLOWED_MACS before the first upload.

# ---------------------------------------------------------------- Wi-Fi (link layer)
TEAM_NUMBER = "01"                 # <-- your team number, e.g. "07"
WIFI_SSID = "CN-Team" + TEAM_NUMBER
WIFI_PASSWORD = "12345678"   # <-- WPA2 needs at least 8 characters
WIFI_CHANNEL = 6                   # 1, 6 or 11 avoid overlapping channels
WIFI_MAX_CLIENTS = 8               # 2 phones + laptop + TA phone + a test phone fit

# ---------------------------------------------------------------- Hardware
LED_PIN = 2                        # built-in LED
TOUCH_PIN = 4                      # jumper wire = touch pad (never GPIO 0 or 2)
TOUCH_SAMPLE_MS = 100              # read the pad ~10 times per second
TOUCH_PRESS_RATIO = 0.30           # a touch = reading moves >30% from the baseline
TOUCH_RELEASE_RATIO = 0.15         # released again when it is back within 15%

# ---------------------------------------------------------------- TCP / HTTP
HTTP_PORT = 80
CLIENT_TIMEOUT_MS = 5000           # drop a client that sends nothing for 5 s
MAX_REQUEST_BYTES = 4096           # bigger requests are refused with 400
MAX_CONNECTIONS = 8                # open sockets served at the same time

# ---------------------------------------------------------------- Access control
# MAC addresses that may use the dashboard and the API (lower or upper case).
# Turn OFF "Private Wi-Fi address" / "Randomized MAC" for CN-TeamNN on every phone
# first, otherwise the address changes and you lock yourself out.
ALLOWED_MACS = [
     "60:0f:6b:d5:dd:f7",   # member 1 phone
     "f4:a3:10:8a:08:50",   # member 2 phone
    # "aa:bb:cc:dd:ee:03",   # member 3 phone
    # "aa:bb:cc:dd:ee:04",   # laptop used for curl
]

# Devices added from the dashboard at run time are saved here so they survive a reboot.
ALLOWLIST_FILE = "allowlist.json"

# Folder on the board that holds index.html, style.css and app.js
WWW_DIR = "www"
