# controller.py - wires everything together and runs the main loop.
#
# One loop does two jobs:
#   * server.step(20): serve network clients (waits at most 20 ms)
#   * touch.poll():    read the touch pad every TOUCH_SAMPLE_MS (100 ms)

import gc
import config
from wifi_ap import start_access_point
from hardware import Led, TouchCounter
from access_control import AccessControl
from http_server import HttpServer
from api import App


def run():
    print("\n=== ESP Controller - team %s ===" % config.TEAM_NUMBER)

    ap = start_access_point(config.WIFI_SSID, config.WIFI_PASSWORD,
                            config.WIFI_CHANNEL, config.WIFI_MAX_CLIENTS)
    led = Led(config.LED_PIN)
    touch = TouchCounter(config.TOUCH_PIN, config.TOUCH_SAMPLE_MS,
                         config.TOUCH_PRESS_RATIO, config.TOUCH_RELEASE_RATIO)
    acl = AccessControl(ap, config.ALLOWED_MACS, config.ALLOWLIST_FILE)
    app = App(led, touch, acl, config.WWW_DIR)

    server = HttpServer(app.handle, config.HTTP_PORT, config.CLIENT_TIMEOUT_MS,
                        config.MAX_REQUEST_BYTES, config.MAX_CONNECTIONS)
    server.start()
    print("Open http://192.168.4.1/ on a registered phone.\n")

    loops = 0
    while True:
        try:
            server.step(20)
            if touch.poll():
                print("[touch] touch #%d" % touch.count)
            loops += 1
            if loops % 500 == 0:
                gc.collect()               # keep RAM tidy (~every 10 s)
        except KeyboardInterrupt:          # Ctrl+C / Stop in Thonny
            print("stopped")
            break
        except Exception as e:             # never let one error end the server
            print("[main] error:", e)
