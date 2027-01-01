"""FreeBSD Bluetooth for the Slab quick settings (replaces the BlueZ calls).
Status is read as the user; changes go through `doas /usr/local/libexec/slab-bt`."""
import fcntl, json, re, subprocess, sys, time
from pathlib import Path

HELPER = "/usr/local/libexec/slab-bt"
CACHE = Path.home() / ".cache/slab-bt.json"         # devices seen and paired
SINK = Path.home() / ".local/state/slab-bt-sink"    # output to return to
HOLD = Path.home() / ".local/state/slab-bt-hold"    # disconnected by hand: leave alone
LOCK = Path.home() / ".cache/slab-bt.lock"
MAC = re.compile(r"(?:[0-9a-f]{2}:){5}[0-9a-f]{2}")

def _run(*cmd, timeout=5):
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, errors="replace", timeout=timeout)
        return p.returncode, p.stdout.strip()
    except (OSError, subprocess.TimeoutExpired):
        return 1, ""

def _helper(*args):
    rc, out = _run("doas", "-n", HELPER, *args, timeout=150)
    try:
        return json.loads(out)
    except ValueError:
        return {"ok": False, "error": "Bluetooth helper failed"}

def _cache():
    try:
        return json.loads(CACHE.read_text())
    except (OSError, ValueError):
        return {}

def _save(data):
    CACHE.parent.mkdir(parents=True, exist_ok=True)
    CACHE.write_text(json.dumps(data))

def _bt_state():
    available = _run("sysctl", "-n", "dev.ubt.0.%desc")[0] == 0
    on = (available and _run("pgrep", "-x", "hcsecd")[0] == 0
          and _run("hccontrol", "-n", "ubt0hci", "read_bd_addr")[0] == 0)
    return available, on

def _connected():
    if _run("pgrep", "-f", r"virtual_oss .*-d dsp\.bluetooth")[0] != 0:
        return []
    links = _run("hccontrol", "-N", "-n", "ubt0hci", "read_connection_list")[1]
    return [mac for mac in _cache() if mac in links]

def _app_streams():
    """Playback streams of applications. Filter outputs (the Dolby effect chains have a
    node.link-group) must stay on their own device, or the effect goes silent."""
    ids, current, filters = [], None, set()
    for line in _run("pactl", "list", "sink-inputs")[1].splitlines():
        if line.startswith("Sink Input #"):
            current = line.split("#")[1]
            ids.append(current)
        elif "node.link-group" in line:
            filters.add(current)
    return [i for i in ids if i not in filters]

def _set_output(sink):
    _run("pactl", "set-default-sink", sink)
    for stream in _app_streams():
        _run("pactl", "move-sink-input", stream, sink)

def _output_to_earbuds():
    for _ in range(20):
        if "dsp.bluetooth.play" in _run("pactl", "list", "short", "sinks")[1]:
            old = _run("pactl", "get-default-sink")[1]
            if old and not old.startswith("dsp."):
                SINK.parent.mkdir(parents=True, exist_ok=True)
                SINK.write_text(old)
            _set_output("dsp.bluetooth.play")
            return
        time.sleep(0.5)

def _output_back():
    if SINK.exists():
        _set_output(SINK.read_text().strip())
        SINK.unlink()

def summary():
    """(available, on, names of connected devices); tidies up after a lost link."""
    available, on = _bt_state()
    macs = _connected() if on else []
    if SINK.exists() and not macs:
        _helper("disconnect")
        _output_back()
    return available, on, [_cache()[m]["name"] for m in macs]

def devices():
    available, on = _bt_state()
    out = []
    if on:
        linked = _connected()
        for mac, d in _cache().items():
            kind = "audio-headphones" if d.get("audio") else "bluetooth"
            out.append({"mac": mac, "name": d["name"] or mac, "kind": kind,
                        "paired": bool(d.get("paired")), "connected": mac in linked})
        out.sort(key=lambda d: (not d["connected"], not d["paired"], d["name"].lower()))
    return {"ok": True, "bt_available": available, "bt_enabled": on, "devices": out}

def toggle(state=""):
    available, on = _bt_state()
    target = state if state in ("on", "off") else ("off" if on else "on")
    if target == "off":
        _output_back()
    res = _helper(target)
    available, on = _bt_state()
    if on:
        HOLD.unlink(missing_ok=True)
        _start_watcher()
    return {"ok": res["ok"], "bt_available": available, "bt_enabled": on, "error": res.get("error", "")}

def scan():
    if _bt_state()[1]:
        found = _helper("scan").get("devices", [])
        cache = {m: d for m, d in _cache().items() if d.get("paired")}
        for d in found:
            old = cache.get(d["mac"], {})
            cache[d["mac"]] = {"name": d["name"] or old.get("name", ""), "audio": d["audio"],
                               "paired": old.get("paired", False)}
        _save(cache)
    return devices()

def _locked(function, *args):
    """One connect or disconnect at a time (the watcher and the panel both call)."""
    LOCK.parent.mkdir(parents=True, exist_ok=True)
    with open(LOCK, "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        return function(*args)

def _connect(mac):
    if mac in _connected():
        return {"ok": True, "error": ""}
    res = _helper("connect", mac, _cache().get(mac, {}).get("name", ""))
    if res["ok"]:
        cache = _cache()
        cache.setdefault(mac, {"name": mac, "audio": True})["paired"] = True
        _save(cache)
        _output_to_earbuds()
    return res

def connect(mac):
    if not MAC.fullmatch(mac):
        return {"ok": False, "error": "Bad address"}
    HOLD.unlink(missing_ok=True)
    res = _locked(_connect, mac)
    _start_watcher()
    return res

def disconnect(mac):
    HOLD.parent.mkdir(parents=True, exist_ok=True)
    HOLD.write_text(mac)
    def stop():
        _output_back()
        return _helper("disconnect")
    return _locked(stop)

def _start_watcher():
    subprocess.Popen([sys.executable, "-I", str(Path(__file__).resolve()), "watch"], start_new_session=True,
                     stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

def watch():
    """While Bluetooth is on, connect paired audio devices as soon as they answer."""
    LOCK.parent.mkdir(parents=True, exist_ok=True)
    single = open(LOCK.with_suffix(".watch"), "w")
    try:
        fcntl.flock(single, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        return  # already watching
    retry_after, failures, recovered = {}, 0, 0.0
    while _run("pgrep", "-x", "hcsecd")[0] == 0:   # stopped only by switching off
        if not _bt_state()[1]:                     # on, but the adapter is silent
            failures += 1
            if failures >= 3 and time.time() - recovered > 600:
                recovered, failures = time.time(), 0
                _output_back()
                _locked(_helper, "recover")
            time.sleep(8)
            continue
        failures = 0
        if not _locked(summary)[2]:  # also returns the sound after a lost link
            held = HOLD.read_text() if HOLD.exists() else ""
            for mac, d in _cache().items():
                if not (d.get("paired") and d.get("audio")):
                    continue
                here = "Name:" in _run("hccontrol", "-N", "-n", "ubt0hci", "remote_name_request", mac, timeout=12)[1]
                if mac == held:
                    if not here:  # put away: connect again next time it appears
                        HOLD.unlink(missing_ok=True)
                elif here and time.time() >= retry_after.get(mac, 0) and _bt_state()[1]:
                    if _locked(_connect, mac)["ok"]:
                        break
                    retry_after[mac] = time.time() + 60  # busy elsewhere: don't hammer it
        time.sleep(8)

if __name__ == "__main__" and sys.argv[1:] == ["watch"]:
    watch()
