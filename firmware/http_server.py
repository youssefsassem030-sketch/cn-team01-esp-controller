# http_server.py - Transport layer: our own TCP server on plain sockets.
#
# Design: ONE thread, NON-BLOCKING sockets and select.poll().
#   * The listening socket and every client socket are registered with poll().
#   * poll() tells us which sockets have data (POLLIN) or room to send (POLLOUT),
#     so one slow client never blocks the others -> 2 phones + 1 laptop are
#     served "at the same time".
#   * Each client has its own buffer. We keep reading until a full HTTP
#     request (headers + Content-Length bytes of body) has arrived.
#   * A client that disconnects in the middle (recv() returns b'' or raises)
#     or sends nothing for CLIENT_TIMEOUT_MS is simply closed. Every socket
#     operation is wrapped in try/except, so one bad client never stops the loop.
#   * We answer with "Connection: close" (one request per TCP connection).
#     Simple, and the browser just opens a new connection for the next request.

import socket
import select
from compat import ticks_ms, ticks_diff

EAGAIN_CODES = (11, 35, 115, 119)   # EAGAIN / EWOULDBLOCK / EINPROGRESS on ESP32 and desktop

REASONS = {
    200: "OK",
    400: "Bad Request",
    403: "Forbidden",
    404: "Not Found",
    500: "Internal Server Error",
}


class Request:
    def __init__(self, method, path, headers, body, malformed=False):
        self.method = method
        self.path = path
        self.headers = headers
        self.body = body
        self.malformed = malformed   # True -> the server must answer 400


def build_response(status, body, content_type="application/json"):
    """Return the raw bytes of an HTTP/1.1 response."""
    if isinstance(body, str):
        body = body.encode()
    head = ("HTTP/1.1 %d %s\r\n"
            "Content-Type: %s\r\n"
            "Content-Length: %d\r\n"
            "Cache-Control: no-store\r\n"
            "Connection: close\r\n"
            "\r\n") % (status, REASONS.get(status, "OK"), content_type, len(body))
    return head.encode() + body


def parse_request(buf):
    """Return a Request when buf holds a whole request, None if more bytes are needed."""
    end = buf.find(b"\r\n\r\n")
    sep = 4
    alt = buf.find(b"\n\n")               # tolerate bare \n (e.g. typed into nc)
    if alt >= 0 and (end < 0 or alt < end):
        end, sep = alt, 2
    if end < 0:
        return None                        # headers not complete yet

    try:
        head = buf[:end].decode()
        lines = head.replace("\r\n", "\n").split("\n")
        parts = lines[0].split(" ")
        if len(parts) < 2 or not parts[1].startswith("/"):
            raise ValueError("bad request line")
        method = parts[0].upper()
        path = parts[1].split("?")[0]      # ignore ?query
        headers = {}
        for line in lines[1:]:
            if ":" in line:
                k, v = line.split(":", 1)
                headers[k.strip().lower()] = v.strip()
        length = int(headers.get("content-length", "0") or "0")
        if length < 0:
            raise ValueError("negative length")
    except (ValueError, UnicodeError):
        return Request("?", "?", {}, b"", malformed=True)

    body = buf[end + sep:]
    if len(body) < length:
        return None                        # body not complete yet
    return Request(method, path, headers, body[:length])


def _key(obj):
    # MicroPython's poll() returns socket objects, desktop Python returns file
    # descriptors (ints). This turns both into the same dictionary key.
    if isinstance(obj, int):
        return obj
    try:
        return obj.fileno()
    except Exception:
        return obj


class _Client:
    def __init__(self, sock, ip):
        self.sock = sock
        self.ip = ip
        self.inbuf = b""
        self.out = None          # memoryview of the response while sending
        self.sent = 0
        self.last_activity = ticks_ms()


class HttpServer:
    def __init__(self, handler, port=80, timeout_ms=5000, max_request=4096, max_conns=8):
        """handler(ip, request) -> raw response bytes"""
        self.handler = handler
        self.port = port
        self.timeout_ms = timeout_ms
        self.max_request = max_request
        self.max_conns = max_conns
        self.clients = {}
        self.listener = None
        self.poller = None

    # ------------------------------------------------------------ setup
    def start(self):
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        s.bind(("0.0.0.0", self.port))
        s.listen(5)
        s.setblocking(False)
        self.listener = s
        self.listener_key = _key(s)
        self.poller = select.poll()
        self.poller.register(s, select.POLLIN)
        print("[tcp] listening on port %d" % self.port)

    # ------------------------------------------------------------ main step
    def step(self, wait_ms=20):
        """Handle whatever is ready, waiting at most wait_ms. Call in a loop."""
        try:
            events = self.poller.poll(wait_ms)
        except OSError:
            events = []

        for obj, ev in events:
            k = _key(obj)
            if k == self.listener_key:
                self._accept()
                continue
            client = self.clients.get(k)
            if client is None:
                continue
            if ev & (select.POLLHUP | select.POLLERR):
                self._close(client)        # client vanished
                continue
            if ev & select.POLLIN and client.out is None:
                self._read(client)
            if ev & select.POLLOUT and client.out is not None:
                self._write(client)

        self._drop_idle()

    # ------------------------------------------------------------ helpers
    def _accept(self):
        try:
            sock, addr = self.listener.accept()
        except OSError:
            return
        if len(self.clients) >= self.max_conns:
            # too many open connections: refuse this one politely
            try:
                sock.close()
            except Exception:
                pass
            return
        sock.setblocking(False)
        client = _Client(sock, addr[0])
        self.clients[_key(sock)] = client
        self.poller.register(sock, select.POLLIN)

    def _read(self, client):
        try:
            data = client.sock.recv(1024)
        except OSError as e:
            if e.args and e.args[0] in EAGAIN_CODES:
                return                     # nothing yet, try later
            self._close(client)            # connection reset etc.
            return
        if not data:
            self._close(client)            # client closed in the middle of a request
            return

        client.last_activity = ticks_ms()
        client.inbuf += data

        if len(client.inbuf) > self.max_request:
            req = Request("?", "?", {}, b"", malformed=True)
        else:
            req = parse_request(client.inbuf)
            if req is None:
                return                     # wait for the rest of the request

        client.inbuf = b""
        try:
            response = self.handler(client.ip, req)
        except Exception as e:             # a bug in a handler must not kill the server
            print("[tcp] handler error:", e)
            response = build_response(500, '{"error": "internal"}')
        client.out = memoryview(response)
        client.sent = 0
        self._write(client)

    def _write(self, client):
        try:
            n = client.sock.send(client.out[client.sent:])
        except OSError as e:
            if e.args and e.args[0] in EAGAIN_CODES:
                n = 0
            else:
                self._close(client)
                return
        client.sent += n or 0
        client.last_activity = ticks_ms()
        if client.sent >= len(client.out):
            self._close(client)            # whole response sent
        else:
            try:                           # rest goes out when the socket is ready
                self.poller.modify(client.sock, select.POLLOUT)
            except Exception:
                self._close(client)

    def _drop_idle(self):
        now = ticks_ms()
        for client in list(self.clients.values()):
            if ticks_diff(now, client.last_activity) > self.timeout_ms:
                self._close(client)

    def _close(self, client):
        k = _key(client.sock)
        if k not in self.clients:
            return
        del self.clients[k]
        try:
            self.poller.unregister(client.sock)
        except Exception:
            pass
        try:
            client.sock.close()
        except Exception:
            pass
