# wifi_ap.py - Network and link layer: start the WPA2 access point.
#
# The ESP32 becomes the access point (AP). Its built-in DHCP server hands out
# addresses 192.168.4.2, .3, ... to the phones, and the ESP32 itself is
# 192.168.4.1 (the default gateway of the little network).

import network
from compat import sleep_ms


def start_access_point(ssid, password, channel=6, max_clients=8):
    if len(password) < 8:
        raise ValueError("WPA2 password must have at least 8 characters")

    # Make sure the station interface is off so it cannot change the channel.
    try:
        network.WLAN(network.STA_IF).active(False)
    except Exception:
        pass

    ap = network.WLAN(network.AP_IF)
    ap.active(True)

    # WPA2-PSK: traffic between phone and ESP32 is encrypted with a key
    # derived from the password. (Newer firmware calls the option "ssid",
    # older firmware "essid" - try both.)
    try:
        ap.config(ssid=ssid, password=password, authmode=network.AUTH_WPA2_PSK,
                  channel=channel)
    except (TypeError, ValueError, OSError):
        ap.config(essid=ssid, password=password, authmode=network.AUTH_WPA2_PSK,
                  channel=channel)

    # ESP-IDF allows up to 10 clients; the default can be as low as 4.
    try:
        ap.config(max_clients=max_clients)
    except Exception:
        print("[wifi] note: firmware does not support max_clients, using default")

    for _ in range(50):          # wait up to 5 s for the AP to come up
        if ap.active():
            break
        sleep_ms(100)

    ip, mask, gw, dns = ap.ifconfig()
    print("[wifi] access point '%s' is up (WPA2), channel %d" % (ssid, channel))
    print("[wifi] ESP32 address %s / %s - phones get 192.168.4.x via DHCP" % (ip, mask))
    return ap
