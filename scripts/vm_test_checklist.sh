#!/usr/bin/env bash

set -euo pipefail

if [[ "${EUID:-$(id -u)}" -eq 0 ]]; then
  echo "ERROR: Run inside a normal KDE Plasma user session, never as root/sudo." >&2
  exit 1
fi

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"
OUT_DIR="${ROOT_DIR}/vm_test_output"
LOG_FILE="${OUT_DIR}/vm_diagnostics.log"

mkdir -p "$OUT_DIR"

{
  echo "=== Slab Light VM Test Diagnostics ($(date -Iseconds)) ==="
  echo "Host: $(uname -a)"
  if [[ -f /etc/os-release ]]; then
    grep -E "^(NAME|VERSION|VARIANT)=" /etc/os-release || true
  fi
  echo "Plasma: $(plasmashell --version 2>/dev/null || echo 'unknown')"
  echo "Session: ${XDG_CURRENT_DESKTOP:-unset} (${XDG_SESSION_TYPE:-unset})"
  echo "Scale/Font env: QT_SCALE_FACTOR=${QT_SCALE_FACTOR:-unset}"
  echo ""
} > "$LOG_FILE"

echo "[1/5] Installing Slab Light (core + extras) to user directory..."
bash "${ROOT_DIR}/install.sh" --with-extras --apply | tee -a "$LOG_FILE"

echo "[2/5] Validating KPackage visibility..."
{
  echo "--- kpackagetool6 Plasma/Theme ---"
  if command -v kpackagetool6 >/dev/null 2>&1; then
    kpackagetool6 --type Plasma/Theme --list 2>&1 | grep -i slab || echo "slab-light not listed"
    echo "--- kpackagetool6 Plasma/Wallpaper ---"
    kpackagetool6 --type Plasma/Wallpaper --list 2>&1 | grep -i slab || echo "slab-light wallpaper not listed"
  else
    echo "kpackagetool6 not found; skipped KPackage checks"
  fi
  echo "--- plasma-apply-aurorae --list-themes ---"
  AURORAE_APPLY_BIN="$(command -v plasma-apply-aurorae || true)"
  if [[ -z "${AURORAE_APPLY_BIN}" ]]; then
    for _acand in \
      /usr/libexec/plasma-apply-aurorae \
      /usr/lib64/libexec/plasma-apply-aurorae \
      /usr/lib/libexec/plasma-apply-aurorae \
      /usr/lib/*/libexec/plasma-apply-aurorae \
      /usr/lib/plasma-apply-aurorae \
      /usr/lib64/plasma-apply-aurorae; do
      if [[ -x "${_acand}" ]]; then
        AURORAE_APPLY_BIN="${_acand}"
        break
      fi
    done
  fi
  if [[ -n "${AURORAE_APPLY_BIN}" ]]; then
    "${AURORAE_APPLY_BIN}" --list-themes 2>&1 || true
  else
    echo "plasma-apply-aurorae not found; skipped Aurorae theme list"
  fi
  echo "--- kwinrc org.kde.kdecoration2 ---"
  if command -v kreadconfig6 >/dev/null 2>&1; then
    kreadconfig6 --file kwinrc --group org.kde.kdecoration2 --key library 2>&1 || true
    kreadconfig6 --file kwinrc --group org.kde.kdecoration2 --key theme 2>&1 || true
  else
    echo "kreadconfig6 not found; skipped kwinrc inspection"
  fi
} >> "$LOG_FILE"

echo "[3/5] Restarting plasma-plasmashell.service cleanly..."
if command -v systemctl >/dev/null 2>&1; then
  systemctl --user restart plasma-plasmashell.service 2>>"$LOG_FILE" || true
  sleep 3
fi

echo "[4/5] Capturing automated Spectacle screenshot (if graphical session active)..."
if command -v spectacle >/dev/null 2>&1 && [[ -n "${DISPLAY:-}${WAYLAND_DISPLAY:-}" ]]; then
  SHOT="${OUT_DIR}/vm_desktop_$(date +%Y%m%d_%H%M%S).png"
  spectacle -b -n -o "$SHOT" 2>>"$LOG_FILE" || true
  echo "Captured: $SHOT" | tee -a "$LOG_FILE"
else
  echo "No active GUI session detected; skipped spectacle capture." | tee -a "$LOG_FILE"
fi

echo "[5/5] Collecting recent Plasma / KWin / KSvg journal warnings..."
if command -v journalctl >/dev/null 2>&1; then
  {
    echo "--- Recent Plasma / KWin / Aurorae / KSvg Logs ---"
    journalctl --user -n 120 --no-pager 2>&1 | grep -iE "(plasma|kwin|aurorae|ksvg|slab-light|kpackage|warning|error)" || true
  } >> "$LOG_FILE"
fi

echo "Done! Inspect ${LOG_FILE} and screenshots in ${OUT_DIR}/."
