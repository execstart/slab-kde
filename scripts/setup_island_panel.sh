#!/usr/bin/env bash
set -euo pipefail

QDBUS_BIN="$(command -v qdbus6 || command -v qdbus-qt6 || command -v qdbus || true)"
if [[ -z "${QDBUS_BIN}" ]]; then
  echo "ERROR: qdbus6, qdbus-qt6, or qdbus is required." >&2
  exit 1
fi

if ! "${QDBUS_BIN}" org.kde.plasmashell /PlasmaShell org.freedesktop.DBus.Peer.Ping >/dev/null 2>&1; then
  echo "WARNING: Cannot connect to a running Plasma session; skipping island panel changes (headless or TTY session)." >&2
  exit 0
fi

JS_SCRIPT='
(function() {
  var knownList = (typeof knownWidgetTypes !== "undefined" && knownWidgetTypes) ? knownWidgetTypes : [];
  var hasIsland = false;
  for (var ki = 0; ki < knownList.length; ki++) {
    if (String(knownList[ki]) === "org.kde.slab.island") {
      hasIsland = true;
      break;
    }
  }
  if (!hasIsland) {
    print("SLAB_ISLAND_ABORT: required widget org.kde.slab.island is not installed.");
    return;
  }

  var ps = panels();
  var primaryScreen = 0;
  var sawScreenZero = false;
  for (var si = 0; si < ps.length; si++) {
    if (ps[si].screen === 0) {
      sawScreenZero = true;
      break;
    }
  }
  if (!sawScreenZero) {
    for (var si = 0; si < ps.length; si++) {
      if (ps[si].location === "top" || ps[si].location === "bottom") {
        primaryScreen = ps[si].screen;
        break;
      }
    }
  }

  var existing = null;
  for (var i = 0; i < ps.length; i++) {
    var p = ps[i];
    var isIsland = false;
    var ws = p.widgets();
    for (var j = 0; j < ws.length; j++) {
      if (ws[j].type === "org.kde.slab.island") {
        isIsland = true;
        break;
      }
    }
    if (isIsland) {
      if (!existing || p.screen === primaryScreen) {
        existing = p;
      }
    } else if (p.screen === primaryScreen && p.location === "bottom") {
      p.opacity = "opaque";
    }
  }

  if (!existing) {
    existing = new Panel("org.kde.panel");
    existing.screen = primaryScreen;
    existing.addWidget("org.kde.slab.island");
  }
  existing.location = "top";
  existing.alignment = "center";
  existing.lengthMode = "fit";
  existing.floating = false;
  existing.opacity = "translucent";
  existing.hiding = "dodgewindows";
  existing.height = 42;

  var out = [];
  ps = panels();
  for (var i = 0; i < ps.length; i++) {
    var p2 = ps[i];
    var isIsland2 = false;
    var ws2 = p2.widgets();
    for (var j = 0; j < ws2.length; j++) {
      if (ws2[j].type === "org.kde.slab.island") {
        isIsland2 = true;
        break;
      }
    }
    if (isIsland2 || (p2.screen === primaryScreen && p2.location === "bottom")) {
      out.push({ id: p2.id, kind: isIsland2 ? "island" : String(p2.location) });
    }
  }
  print("SLAB_ISLAND_PANELS:" + JSON.stringify(out));
})();
'

if ! SCRIPT_OUTPUT="$("${QDBUS_BIN}" org.kde.plasmashell /PlasmaShell org.kde.PlasmaShell.evaluateScript "${JS_SCRIPT}")"; then
  echo "ERROR: Plasma island panel scripting failed; existing panels were left untouched." >&2
  exit 1
fi

if [[ "${SCRIPT_OUTPUT}" == *"SLAB_ISLAND_ABORT"* ]]; then
  echo "ERROR: ${SCRIPT_OUTPUT}" >&2
  exit 1
fi

KWRITECONFIG_BIN="$(command -v kwriteconfig6 || command -v kwriteconfig5 || true)"
if [[ -z "${KWRITECONFIG_BIN}" ]]; then
  echo "WARNING: Neither kwriteconfig6 nor kwriteconfig5 found; skipping plasmashellrc panelOpacity updates." >&2
else
  PARSED_ENTRIES="$(python3 -c '
import json, sys
text = sys.stdin.read()
marker = "SLAB_ISLAND_PANELS:"
lines = [l for l in text.splitlines() if marker in l]
if not lines:
    raise SystemExit(0)
payload = lines[-1].split(marker, 1)[1].strip()
try:
    items = json.loads(payload)
except json.JSONDecodeError:
    raise SystemExit(1)
if not isinstance(items, list):
    raise SystemExit(1)
allowed = {"island", "bottom"}
for item in items:
    if not isinstance(item, dict):
        continue
    pid = item.get("id")
    kind = item.get("kind")
    if isinstance(pid, bool) or not isinstance(pid, (int, str)):
        continue
    pid_s = str(pid)
    if pid_s.isdigit() and kind in allowed:
        print(f"{pid_s}:{kind}")
' <<< "${SCRIPT_OUTPUT}")" || {
    echo "ERROR: Failed to parse panel IDs from Plasma scripting output." >&2
    exit 1
  }

  while IFS=: read -r pid kind; do
    [[ -n "${pid}" && "${pid}" =~ ^[0-9]+$ ]] || continue
    if [[ "${kind}" == "island" ]]; then
      "${KWRITECONFIG_BIN}" --file plasmashellrc --group "PlasmaViews" --group "Panel ${pid}" --key panelOpacity 2
      "${KWRITECONFIG_BIN}" --file plasmashellrc --group "PlasmaViews" --group "Panel ${pid}" --key floating 0
    elif [[ "${kind}" == "bottom" ]]; then
      "${KWRITECONFIG_BIN}" --file plasmashellrc --group "PlasmaViews" --group "Panel ${pid}" --key panelOpacity 1
    fi
  done <<< "${PARSED_ENTRIES}"
fi

echo "Configured Slab Island top panel (translucent/zero-wrapper) and bottom panel (opaque)."
