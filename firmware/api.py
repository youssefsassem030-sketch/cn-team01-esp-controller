# api.py - Application layer: HTTP routes, JSON API, access control, logging.
#
# Order of checks for EVERY request:
#   1. Look up the client's MAC from its IP.  Unknown MAC -> 403 (refuse).
#   2. MAC not on the allow-list                         -> 403 (page or JSON).
#   3. Malformed HTTP request                            -> 400.
#   4. Route by method + path; unknown path or method    -> 404.
# Then one line is printed on the serial console:
#   ALLOW 192.168.4.2 aa:bb:cc:dd:ee:ff GET /api/status 200

import json
from http_server import build_response
from access_control import normalize_mac

JSON = "application/json"
STATIC_FILES = {
    "/": ("index.html", "text/html; charset=utf-8"),
    "/index.html": ("index.html", "text/html; charset=utf-8"),
    "/style.css": ("style.css", "text/css"),
    "/app.js": ("app.js", "application/javascript"),
}


def _json(status, obj):
    return status, build_response(status, json.dumps(obj), JSON)


def _parse_json_body(req):
    """Decoded JSON object (dict) from the body, or None if it is not valid JSON."""
    try:
        data = json.loads(req.body.decode())
    except (ValueError, UnicodeError):
        return None
    return data if isinstance(data, dict) else None


class App:
    def __init__(self, led, touch, acl, www_dir="www"):
        self.led = led
        self.touch = touch
        self.acl = acl
        self.www_dir = www_dir

    # ------------------------------------------------------------ entry point
    def handle(self, ip, req):
        mac = self.acl.mac_for_ip(ip)
        allowed = self.acl.is_allowed(mac)

        if not allowed:
            status, response = self._forbidden(req, ip, mac)
        elif req.malformed:
            status, response = _json(400, {"error": "malformed HTTP request"})
        else:
            status, response = self._route(req, mac)

        print("%s %s %s %s %s %d" % ("ALLOW" if allowed else "DENY", ip,
                                     mac or "unknown-mac", req.method, req.path, status))
        return response

    # ------------------------------------------------------------ routing
    def _route(self, req, mac):
        m, p = req.method, req.path

        if m == "GET" and p in STATIC_FILES:
            return self._static(p)
        if m == "GET" and p == "/api/status":
            return _json(200, self._status())
        if m == "POST" and p == "/api/led":
            return self._set_led(req)
        if m == "GET" and p == "/api/clients":
            return _json(200, self.acl.clients())
        if m == "POST" and p == "/api/allow":       # extra endpoint
            return self._change_allow(req, add=True)
        if m == "POST" and p == "/api/remove":      # extra endpoint
            return self._change_allow(req, add=False)
        return _json(404, {"error": "not found", "method": m, "path": p})

    # ------------------------------------------------------------ handlers
    def _status(self):
        return {"led": self.led.state(), "touches": self.touch.count}

    def _set_led(self, req):
        data = _parse_json_body(req)
        if data is None:
            return _json(400, {"error": "body must be JSON like {\"state\": \"on\"}"})
        state = data.get("state")
        if state == "on":
            self.led.set(True)
        elif state == "off":
            self.led.set(False)
        else:
            return _json(400, {"error": "state must be \"on\" or \"off\""})
        return _json(200, {"led": self.led.state()})

    def _change_allow(self, req, add):
        data = _parse_json_body(req)
        mac = normalize_mac(data.get("mac")) if data else None
        if not mac:
            return _json(400, {"error": "body must be JSON like {\"mac\": \"aa:bb:cc:dd:ee:ff\"}"})
        ok = self.acl.allow(mac) if add else self.acl.remove(mac)
        if not ok:
            return _json(400, {"error": "MAC was not on the allow-list"})
        print("[acl] %s %s" % ("added" if add else "removed", mac))
        return _json(200, {"mac": mac, "allowed": add})

    def _static(self, path):
        name, ctype = STATIC_FILES[path]
        try:
            with open(self.www_dir + "/" + name, "rb") as f:
                body = f.read()
        except OSError:
            return _json(404, {"error": "file missing on board: " + name})
        return 200, build_response(200, body, ctype)

    def _forbidden(self, req, ip, mac):
        # API calls get JSON, everything else gets a readable HTML page.
        if req.path.startswith("/api/"):
            return _json(403, {"error": "forbidden", "mac": mac, "ip": ip,
                               "reason": "MAC not on allow-list" if mac else "MAC address unknown"})
        if mac:
            mac_html = "<p class='mac'>%s</p><p>Ask the team to add this address to the allow-list.</p>" % mac
        else:
            mac_html = ("<p class='mac'>unknown</p><p>The server could not find the MAC address "
                        "of your device, so the request is refused.</p>")
        page = ("<!DOCTYPE html><html><head><meta charset='utf-8'>"
                "<meta name='viewport' content='width=device-width,initial-scale=1'>"
                "<title>403 Forbidden</title><style>"
                "body{font-family:system-ui,sans-serif;background:#1b1d23;color:#eee;"
                "display:flex;min-height:90vh;align-items:center;justify-content:center;margin:0}"
                ".box{background:#2a2d36;padding:28px;border-radius:16px;max-width:340px;text-align:center}"
                "h1{color:#ff6b6b;margin:0 0 8px}.mac{font:600 1.3em monospace;background:#111;"
                "padding:10px;border-radius:8px;letter-spacing:1px}</style></head><body><div class='box'>"
                "<h1>403 Forbidden</h1><p>This device is not registered.</p>"
                "<p>Your MAC address:</p>%s<p>Your IP: %s</p></div></body></html>") % (mac_html, ip)
        return 403, build_response(403, page, "text/html; charset=utf-8")
