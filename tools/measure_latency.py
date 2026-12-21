"""Measure round-trip time of GET /api/status from the laptop.

Usage (laptop connected to CN-TeamNN):
    python tools/measure_latency.py            # 10 requests
    python tools/measure_latency.py 30         # 30 requests
Works on Windows, macOS and Linux (standard library only).
"""
import sys
import time
import urllib.request

URL = "http://192.168.4.1/api/status"
n = int(sys.argv[1]) if len(sys.argv) > 1 else 10
times = []
for i in range(n):
    t0 = time.perf_counter()
    try:
        with urllib.request.urlopen(URL, timeout=3) as r:
            r.read()
    except Exception as e:
        print("#%d failed: %s" % (i + 1, e))
        continue
    ms = (time.perf_counter() - t0) * 1000
    times.append(ms)
    print("#%d: %.1f ms" % (i + 1, ms))
    time.sleep(0.2)

if times:
    print("\naverage %.1f ms   min %.1f   max %.1f   (%d/%d ok)"
          % (sum(times) / len(times), min(times), max(times), len(times), n))
