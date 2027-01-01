#!/usr/bin/env python3
"""Report or toggle dark mode for the quick settings widget."""
import json, os, subprocess, sys
from pathlib import Path

# the light look to come back to (coral or light)
DAY = Path.home() / ".local/state/slab-theme-day"

def scheme():
    return subprocess.run(["kreadconfig6", "--file", "kdeglobals", "--group", "General",
                           "--key", "ColorScheme"], capture_output=True, text=True).stdout.strip()

args = [a for a in sys.argv[1:] if not a.startswith("--")]
mode = "dark" if "Dark" in scheme() else "light"
if args[:1] in (["toggle"], ["set"]):
    target = args[1] if args[0] == "set" else ("light" if mode == "dark" else "dark")
    if target == "dark":
        if mode != "dark":
            DAY.parent.mkdir(parents=True, exist_ok=True)
            DAY.write_text("light" if scheme() == "SlabLight" else "coral")
        look = "dark" if DAY.exists() and DAY.read_text().strip() == "light" else "coral-dark"
    else:
        look = DAY.read_text().strip() if DAY.exists() else "coral"
        look = look if look in ("light", "coral") else "coral"
    # detached: slab-theme restarts plasmashell, which would otherwise kill it
    subprocess.run(["daemon", "-f", os.path.expanduser("~/.local/bin/slab-theme"), look])
    mode = target
print(json.dumps({"mode": mode, "ok": True}))
