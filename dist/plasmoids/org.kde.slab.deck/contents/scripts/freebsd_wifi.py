"""FreeBSD Wi-Fi backend for slab_net_bt.py: talks to wpa_supplicant's control
socket (group wheel). Passwords never appear on a command line."""
from __future__ import annotations

import os
import re
import socket
import subprocess
import tempfile
import time

IFACE = "wlan0"
CTRL = f"/var/run/wpa_supplicant/{IFACE}"


def _wpa(cmd: str, timeout: float = 4.0) -> str:
    with tempfile.TemporaryDirectory() as d, socket.socket(socket.AF_UNIX, socket.SOCK_DGRAM) as s:
        s.settimeout(timeout)
        try:
            s.bind(os.path.join(d, "c"))
            s.connect(CTRL)
            s.send(cmd.encode("utf-8", "surrogateescape"))
            while True:
                reply = s.recv(65536).decode("utf-8", "replace")
                if not reply.startswith("<"):  # skip unsolicited events
                    return reply.strip()
        except OSError:
            return ""


def _unescape(s: str) -> str:
    """Undo wpa_supplicant's printf-style SSID escaping."""
    simple = {"n": "\n", "r": "\r", "t": "\t", "e": "\x1b"}
    raw = re.sub(rb"\\(x[0-9a-fA-F]{2}|.)",
                 lambda m: bytes([int(m[1][1:], 16)]) if len(m[1]) == 3
                 else simple.get(m[1].decode("latin1"), m[1].decode("latin1")).encode("latin1"),
                 s.encode("utf-8"))
    return raw.decode("utf-8", "replace")


def _status() -> dict[str, str]:
    return dict(l.split("=", 1) for l in _wpa("STATUS").splitlines() if "=" in l)


def _saved() -> dict[str, str]:
    """ssid -> network id"""
    rows = [l.split("\t") for l in _wpa("LIST_NETWORKS").splitlines()[1:]]
    return {_unescape(r[1]): r[0] for r in rows if len(r) > 1}


def _scan() -> list[tuple[str, int, str]]:
    out = []
    for line in _wpa("SCAN_RESULTS").splitlines()[1:]:
        cols = line.split("\t")
        if len(cols) >= 5 and cols[4]:
            dbm = int(cols[2])
            out.append((_unescape(cols[4]), max(0, min(100, 2 * (dbm + 100))), cols[3]))
    return out


def _wifi_iface() -> str:
    return IFACE if os.path.exists(CTRL) else ""


def _wifi_available() -> bool:
    return bool(_wifi_iface())


def _wifi_radio_enabled() -> bool:
    out = subprocess.run(["ifconfig", IFACE], capture_output=True, text=True).stdout
    m = re.search(r"flags=\w+<([^>]*)>", out)
    return bool(m and "UP" in m[1].split(","))


def _wifi_current() -> tuple[str, int]:
    st = _status()
    if st.get("wpa_state") != "COMPLETED":
        return "", 0
    ssid = _unescape(st.get("ssid", ""))
    return ssid, max((sig for s, sig, _ in _scan() if s == ssid), default=0)


def _security(flags: str) -> str:
    if "EAP" in flags:
        return "Enterprise"
    if "SAE" in flags:
        return "WPA2/WPA3" if "PSK" in flags else "WPA3"
    if "PSK" in flags:
        return "WPA2" if "WPA2" in flags else "WPA"
    return "WEP" if "WEP" in flags else "Open"


def _wifi_networks(rescan: bool = False) -> dict:
    if not _wifi_available():
        return {"ok": True, "wifi_available": False, "wifi_enabled": False, "networks": []}
    if not _wifi_radio_enabled():
        return {"ok": True, "wifi_available": True, "wifi_enabled": False, "networks": []}
    if rescan:
        _wpa("SCAN")
        time.sleep(3.5)
    saved, current = _saved(), _wifi_current()[0]
    best: dict[str, dict] = {}
    for ssid, sig, flags in _scan():
        if ssid in best and best[ssid]["signal"] >= sig:
            continue
        sec = _security(flags)
        best[ssid] = {"ssid": ssid, "signal": sig, "security": sec, "secured": sec != "Open",
                      "in_use": ssid == current, "saved": ssid in saved}
    nets = sorted(best.values(), key=lambda x: (not x["in_use"], -x["signal"], x["ssid"].lower()))
    return {"ok": True, "wifi_available": True, "wifi_enabled": True, "networks": nets}


def cmd_wifi_toggle(state: str = "") -> dict:
    target = state if state in ("on", "off") else ("off" if _wifi_radio_enabled() else "on")
    p = subprocess.run(["doas", "-n", "ifconfig", IFACE, "down" if target == "off" else "up"],
                       capture_output=True, text=True, timeout=10)
    if target == "on" and p.returncode == 0:
        time.sleep(1)
        _wpa("ENABLE_NETWORK all")
        _wpa("RECONNECT")
    return {"ok": p.returncode == 0, "wifi_available": True,
            "wifi_enabled": _wifi_radio_enabled(), "error": p.stderr.strip()}


def _save() -> None:
    _wpa("SAVE_CONFIG")
    # wpa_supplicant rewrites the file world-readable; it holds passwords
    subprocess.run(["doas", "-n", "chmod", "600", "/etc/wpa_supplicant.conf"], capture_output=True)


def _prefer(nid: str) -> None:
    """Rank the chosen network above the rest, or wpa_supplicant moves to
    whichever saved network has the strongest signal."""
    others = [_wpa(f"GET_NETWORK {i} priority") for i in _saved().values() if i != nid]
    top = max((int(p) for p in others if p.isdigit()), default=0)
    _wpa(f"SET_NETWORK {nid} priority {top + 1}")


def _join(nid: str, ssid: str, wait: float = 20.0) -> bool:
    """Connect to one saved network; afterwards re-enable the others."""
    _wpa(f"SELECT_NETWORK {nid}")
    end = time.time() + wait
    ok = False
    while time.time() < end and not ok:
        time.sleep(0.5)
        st = _status()
        ok = st.get("wpa_state") == "COMPLETED" and st.get("id") == nid
    if ok:
        _prefer(nid)
    _wpa("ENABLE_NETWORK all")
    if not ok:
        _wpa("REASSOCIATE")  # go back to whatever else is in range
    return ok


def _ensure_on() -> None:
    if not _wifi_radio_enabled():
        cmd_wifi_toggle("on")


def cmd_wifi_connect(ssid: str) -> dict:
    _ensure_on()
    nid = _saved().get(ssid)
    if nid is not None:
        ok = _join(nid, ssid)
        if ok:
            _save()
        return {"ok": ok, "need_password": not ok, "error": "" if ok else "Connection failed"}
    nid = _wpa("ADD_NETWORK")
    _wpa(f"SET_NETWORK {nid} ssid {ssid.encode().hex()}")
    _wpa(f"SET_NETWORK {nid} key_mgmt NONE")
    ok = _join(nid, ssid)
    if ok:
        _save()
    else:
        _wpa(f"REMOVE_NETWORK {nid}")
    return {"ok": ok, "need_password": False, "error": "" if ok else "Connection failed"}


def cmd_wifi_connect_prompt(ssid: str, prompt) -> dict:
    _ensure_on()
    nid = _saved().get(ssid)
    if nid is not None and _join(nid, ssid):
        _save()
        return {"ok": True, "ssid": ssid, "prompted": False}
    flags = next((f for s, _, f in _scan() if s == ssid), "")
    sec = _security(flags)
    if sec in ("Enterprise", "WEP"):
        return {"ok": False, "ssid": ssid, "error": f"{sec} networks must be set up by hand"}
    if sec == "Open":
        return cmd_wifi_connect(ssid)
    prompted, cancelled, password = prompt(ssid)
    if cancelled:
        return {"ok": False, "ssid": ssid, "cancelled": True}
    if not prompted or not 8 <= len(password.encode()) <= 63 or "\n" in password:
        return {"ok": False, "ssid": ssid, "error": "The password must be 8 to 63 characters"}
    new = nid is None
    if new:
        nid = _wpa("ADD_NETWORK")
        _wpa(f"SET_NETWORK {nid} ssid {ssid.encode().hex()}")
    _wpa(f'SET_NETWORK {nid} psk "{password}"')
    if sec == "WPA3":
        _wpa(f"SET_NETWORK {nid} key_mgmt SAE")
        _wpa(f"SET_NETWORK {nid} ieee80211w 2")
    ok = _join(nid, ssid)
    if ok:
        _save()
    elif new:
        _wpa(f"REMOVE_NETWORK {nid}")
    else:
        _wpa("RECONFIGURE", 10)  # reload the file, restoring the old password
    return {"ok": ok, "ssid": ssid, "prompted": True, "error": "" if ok else "Could not connect; check the password"}


def cmd_wifi_disconnect(ssid: str) -> dict:
    ok = _wpa("DISCONNECT") == "OK"
    return {"ok": ok, "error": "" if ok else "Disconnect failed"}
