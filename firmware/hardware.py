# hardware.py - the built-in LED and the capacitive touch pin.

from machine import Pin, TouchPad
from compat import ticks_ms, ticks_diff, sleep_ms


class Led:
    """The built-in LED on GPIO 2 (on = 1, off = 0)."""

    def __init__(self, pin_number):
        self.pin = Pin(pin_number, Pin.OUT)
        self.set(False)

    def set(self, on):
        self.is_on = bool(on)
        self.pin.value(1 if self.is_on else 0)

    def state(self):
        return "on" if self.is_on else "off"


class TouchCounter:
    """Counts touches on a TouchPad pin.

    How it works:
      1. At start-up (nobody touching) we average 20 readings -> baseline.
      2. Every TOUCH_SAMPLE_MS we read the pad again.
      3. If the reading moves more than press_ratio (30%) away from the
         baseline, the pad becomes "touched" and the counter goes up by ONE.
      4. It only counts again after the reading has come back within
         release_ratio (15%) of the baseline. These two different thresholds
         (hysteresis) stop one long or shaky touch from counting twice.
    The baseline slowly follows the untouched reading so temperature changes
    or someone moving the wire do not cause false touches.
    """

    def __init__(self, pin_number, sample_ms=100, press_ratio=0.30, release_ratio=0.15):
        self.pad = TouchPad(Pin(pin_number))
        self.sample_ms = sample_ms
        self.press_ratio = press_ratio
        self.release_ratio = release_ratio
        self.count = 0
        self.touched = False
        self.last_value = 0
        self.baseline = self._calibrate()
        self._last_sample = ticks_ms()
        print("[touch] GPIO %d baseline = %d" % (pin_number, self.baseline))

    def _calibrate(self, samples=20):
        total = 0
        good = 0
        for _ in range(samples):
            try:
                total += self.pad.read()
                good += 1
            except ValueError:   # rare failed read
                pass
            sleep_ms(20)
        return max(1, total // max(1, good))

    def poll(self):
        """Call often from the main loop. Returns True when a NEW touch was counted."""
        now = ticks_ms()
        if ticks_diff(now, self._last_sample) < self.sample_ms:
            return False
        self._last_sample = now

        try:
            value = self.pad.read()
        except ValueError:
            return False
        self.last_value = value

        change = abs(value - self.baseline) / self.baseline

        if not self.touched and change > self.press_ratio:
            self.touched = True
            self.count += 1
            return True

        if self.touched and change < self.release_ratio:
            self.touched = False

        if not self.touched:
            # follow slow drift: 98% old baseline + 2% new reading
            self.baseline = max(1, (self.baseline * 49 + value) // 50)
        return False
