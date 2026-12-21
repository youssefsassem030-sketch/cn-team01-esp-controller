# Fake "machine" module so the firmware runs on a normal computer (testing only).
# Create a file called TOUCH inside desktop_sim/ to "touch" the pin, delete it to release.
import os

TOUCH_FLAG = os.path.join(os.path.dirname(os.path.abspath(__file__)), "TOUCH")


class Pin:
    OUT = 1
    IN = 0

    def __init__(self, number, mode=None):
        self.number = number
        self._v = 0

    def value(self, v=None):
        if v is None:
            return self._v
        if v != self._v:
            print("  [sim] GPIO %d LED -> %s" % (self.number, "ON" if v else "off"))
        self._v = v


class TouchPad:
    def __init__(self, pin):
        self.pin = pin

    def read(self):
        return 120 if os.path.exists(TOUCH_FLAG) else 400
