# Run the firmware on your computer:   python desktop_sim/run_sim.py
# then open http://127.0.0.1:8080/  (fake MAC aa:bb:cc:dd:ee:01 is allowed)
#   SIM_MAC=11:22:33:44:55:66 python desktop_sim/run_sim.py   -> you get 403
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
FIRMWARE = os.path.join(HERE, "..", "firmware")
sys.path.insert(0, HERE)        # fake machine/network first
sys.path.insert(1, FIRMWARE)
os.chdir(FIRMWARE)              # so www/ is found

import config
config.HTTP_PORT = int(os.environ.get("SIM_PORT", "8080"))
config.ALLOWED_MACS = ["aa:bb:cc:dd:ee:01"]
config.ALLOWLIST_FILE = os.path.join(HERE, "sim_allowlist.json")
config.WIFI_PASSWORD = "simulator-pass"

import controller
controller.run()
