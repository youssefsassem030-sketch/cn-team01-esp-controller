# compat.py - tiny timing helpers.
#
# On the ESP32 (MicroPython) these are the real time.ticks_ms / ticks_diff /
# sleep_ms. The fallbacks only exist so the same code can run in the desktop
# simulator (desktop_sim/) with normal Python for testing without a board.

import time

try:
    ticks_ms = time.ticks_ms
    ticks_diff = time.ticks_diff
    sleep_ms = time.sleep_ms
except AttributeError:  # desktop Python
    def ticks_ms():
        return int(time.monotonic() * 1000)

    def ticks_diff(a, b):
        return a - b

    def sleep_ms(ms):
        time.sleep(ms / 1000)
