# Fake "network" module (testing only). Every client on this computer is
# 127.0.0.1; SIM_MAC is the MAC it pretends to have.
import os

STA_IF, AP_IF, AUTH_WPA2_PSK = 0, 1, 3
SIM_MAC = os.environ.get("SIM_MAC", "aa:bb:cc:dd:ee:01")


class WLAN:
    def __init__(self, iface):
        self.iface = iface

    def active(self, on=None):
        return True

    def config(self, **kw):
        pass

    def ifconfig(self):
        return ("192.168.4.1", "255.255.255.0", "192.168.4.1", "192.168.4.1")

    def status(self, what=None):
        mac = bytes(int(x, 16) for x in SIM_MAC.split(":"))
        return [(mac, "127.0.0.1")]
