# access_control.py - find the MAC behind an IP and decide who is allowed.
#
# The TCP socket only tells us the client's IP address. The access point knows
# which MAC address got which IP from DHCP: ap.status('stations') returns one
# entry per connected device. (MicroPython 1.29+ includes the IP in that list;
# older versions only give the MAC, which is why 1.29+ is required.)
#
# The exact entry format differs between ports/versions, so _parse_station()
# accepts MAC as 6 raw bytes or "aa:bb:.." text and IP as text or 4 raw bytes.

import json


def normalize_mac(mac):
    """'AA-BB-CC-DD-EE-FF' or 'aa:bb:...' -> 'aa:bb:cc:dd:ee:ff', or None if invalid."""
    if not isinstance(mac, str):
        return None
    mac = mac.strip().lower().replace("-", ":")
    parts = mac.split(":")
    if len(parts) != 6:
        return None
    for p in parts:
        if len(p) != 2:
            return None
        try:
            int(p, 16)
        except ValueError:
            return None
    return mac


def mac_bytes_to_str(b):
    return ":".join("%02x" % x for x in b)


def _parse_station(entry):
    mac = None
    ip = None
    items = entry if isinstance(entry, (tuple, list)) else (entry,)
    for item in items:
        if isinstance(item, (bytes, bytearray)):
            if len(item) == 6:
                mac = mac_bytes_to_str(item)
            elif len(item) == 4:
                ip = ".".join(str(x) for x in item)
        elif isinstance(item, str):
            if item.count(".") == 3:
                ip = item
            elif normalize_mac(item):
                mac = normalize_mac(item)
    return mac, ip


class AccessControl:
    def __init__(self, ap, initial_macs, save_file):
        self.ap = ap
        self.save_file = save_file
        self.allowed = set()
        for m in initial_macs:
            n = normalize_mac(m)
            if n:
                self.allowed.add(n)
        self._load()
        print("[acl] %d MAC address(es) on the allow-list" % len(self.allowed))

    # ------------------------------------------------------------ stations
    def stations(self):
        """List of (mac, ip) for every device connected to the access point."""
        result = []
        try:
            entries = self.ap.status("stations")
        except Exception as e:
            print("[acl] cannot read station list:", e)
            return result
        for entry in entries:
            mac, ip = _parse_station(entry)
            if mac:
                result.append((mac, ip))
        return result

    def mac_for_ip(self, ip):
        """MAC address of the device using this IP, or None if unknown."""
        for mac, station_ip in self.stations():
            if station_ip == ip:
                return mac
        return None

    # ------------------------------------------------------------ allow-list
    def is_allowed(self, mac):
        return mac is not None and mac in self.allowed

    def allow(self, mac):
        mac = normalize_mac(mac)
        if not mac:
            return False
        self.allowed.add(mac)
        self._save()
        return True

    def remove(self, mac):
        mac = normalize_mac(mac)
        if not mac or mac not in self.allowed:
            return False
        self.allowed.discard(mac)
        self._save()
        return True

    def clients(self):
        """Data for GET /api/clients."""
        return [{"mac": mac, "ip": ip, "allowed": self.is_allowed(mac)}
                for mac, ip in self.stations()]

    # ------------------------------------------------------------ persistence
    def _load(self):
        try:
            with open(self.save_file) as f:
                for m in json.load(f):
                    n = normalize_mac(m)
                    if n:
                        self.allowed.add(n)
        except (OSError, ValueError):
            pass   # no file yet (first boot) or broken file

    def _save(self):
        try:
            with open(self.save_file, "w") as f:
                json.dump(sorted(self.allowed), f)
        except OSError as e:
            print("[acl] could not save allow-list:", e)
