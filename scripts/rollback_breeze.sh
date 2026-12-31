#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"
BACKUP_DIR="${ROOT_DIR}/.backup/original_kde_config"
CONFIG_HOME="${XDG_CONFIG_HOME:-${HOME}/.config}"
DATA_HOME="${XDG_DATA_HOME:-${HOME}/.local/share}"
STATE_HOME="${XDG_STATE_HOME:-${HOME}/.local/state}"
CACHE_HOME="${XDG_CACHE_HOME:-${HOME}/.cache}"
QDBUS_BIN="$(command -v qdbus6 || command -v qdbus-qt6 || true)"

if [[ ! -d "${BACKUP_DIR}" ]]; then
  echo "ERROR: Backup directory not found at ${BACKUP_DIR}" >&2
  exit 1
fi

if [[ -n "${QDBUS_BIN}" ]]; then
  "${QDBUS_BIN}" org.kde.plasmashell /PlasmaShell org.kde.PlasmaShell.evaluateScript '
var ds = desktops();
var wtargets = ["org.kde.slab.widget.clock", "org.kde.slab.widget.weather", "org.kde.slab.widget.notes", "org.kde.slab.widget.media", "org.kde.slab.widget.timer", "org.kde.slab.widget.sticker", "org.kde.slab.widget.meters"];
for (var d = 0; d < ds.length; d++) {
  var dws = ds[d].widgets();
  for (var k = dws.length - 1; k >= 0; k--) {
    if (wtargets.indexOf(dws[k].type) >= 0) {
      dws[k].remove();
    }
  }
}
var ps = panels();
for (var i = ps.length - 1; i >= 0; i--) {
  var p = ps[i];
  var ws = p.widgets();
  for (var j = 0; j < ws.length; j++) {
    if (ws[j].type === "org.kde.slab.island" || ws[j].type === "org.kde.slab.deck" || ws[j].type === "org.kde.slab.pager" || ws[j].type === "org.kde.slab.hub") {
      p.remove();
      break;
    }
  }
}
' >/dev/null 2>&1 || true
fi

PLASMASHELL_STOPPED=0
restart_plasmashell_on_exit() {
  if [[ "${PLASMASHELL_STOPPED}" -eq 1 ]]; then
    systemctl --user start plasma-plasmashell.service >/dev/null 2>&1 || true
    PLASMASHELL_STOPPED=0
  fi
}
trap restart_plasmashell_on_exit EXIT
systemctl --user stop plasma-plasmashell.service >/dev/null 2>&1 || true
PLASMASHELL_STOPPED=1

mkdir -p "${CONFIG_HOME}"
for cfg in kdeglobals plasmarc kwinrc kcminputrc plasmashellrc plasma-org.kde.plasma.desktop-appletsrc; do
  if [[ -f "${BACKUP_DIR}/${cfg}" ]]; then
    cp "${BACKUP_DIR}/${cfg}" "${CONFIG_HOME}/${cfg}"
  fi
done
rm -rf "${DATA_HOME}/kwin/scripts/slab-krunner-pos"
rm -rf "${DATA_HOME}/kwin/scripts/slab-window-gaps"
rm -rf "${DATA_HOME}/plasma/look-and-feel/org.kde.slab-light"
rm -f "${DATA_HOME}/konsole/Slab Light.profile" "${DATA_HOME}/konsole/SlabLight.profile"
rm -f "${CONFIG_HOME}/fastfetch/slab-light.jsonc"
rm -rf "${DATA_HOME}/plasma/look-and-feel/org.kde.slab-dark"
rm -rf "${DATA_HOME}/plasma/desktoptheme/slab-dark"
rm -rf "${DATA_HOME}/aurorae/themes/slab-dark"
rm -rf "${DATA_HOME}/icons/slab-icons-dark"
rm -rf "${DATA_HOME}/wallpapers/SlabDark"
rm -rf "${DATA_HOME}/wallpapers/slab-dark"
rm -f "${DATA_HOME}/color-schemes/SlabDark.colors"
rm -f "${DATA_HOME}/konsole/SlabDark.colorscheme"
rm -f "${DATA_HOME}/konsole/Slab Dark.profile" "${DATA_HOME}/konsole/SlabDark.profile"
rm -rf "${CONFIG_HOME}/Kvantum/SlabDark"
rm -f "${CONFIG_HOME}/fastfetch/slab-dark.jsonc"
rm -f "${STATE_HOME}/slab-light/theme_mode.json"
rm -rf "${DATA_HOME}/slab-light"
if [[ -f "${CONFIG_HOME}/fastfetch/slab-light.jsonc.bak" ]]; then
  mv "${CONFIG_HOME}/fastfetch/slab-light.jsonc.bak" "${CONFIG_HOME}/fastfetch/slab-light.jsonc"
fi
if [[ -f "${BACKUP_DIR}/ksplashrc" ]]; then
  cp "${BACKUP_DIR}/ksplashrc" "${CONFIG_HOME}/ksplashrc"
elif [[ -f "${BACKUP_DIR}/ksplashrc.absent" ]]; then
  rm -f "${CONFIG_HOME}/ksplashrc"
else
  kwriteconfig6 --file ksplashrc --group KSplash --key Theme org.kde.breeze.desktop >/dev/null 2>&1 || true
fi
if [[ -f "${BACKUP_DIR}/kscreenlockerrc" ]]; then
  cp "${BACKUP_DIR}/kscreenlockerrc" "${CONFIG_HOME}/kscreenlockerrc"
elif [[ -f "${BACKUP_DIR}/kscreenlockerrc.absent" ]]; then
  rm -f "${CONFIG_HOME}/kscreenlockerrc"
fi
kpackagetool6 -t Plasma/Applet -r org.kde.slab.hub >/dev/null 2>&1 || true
kpackagetool6 -t Plasma/Applet -r org.kde.slab.widget.meters >/dev/null 2>&1 || true
rm -rf "${DATA_HOME}/plasma/plasmoids/org.kde.slab.widget.meters"
rm -f "${DATA_HOME}/slab-light/scripts/slab_stickers.py"
rm -rf "${DATA_HOME}/slab-light/sticker-venv"
rm -f "${CACHE_HOME}/slab-light/models/u2netp.onnx"
for _slab_widget in clock weather notes media timer sticker; do
  kpackagetool6 -t Plasma/Applet -r "org.kde.slab.widget.${_slab_widget}" >/dev/null 2>&1 || true
  rm -rf "${DATA_HOME}/plasma/plasmoids/org.kde.slab.widget.${_slab_widget}"
done
kwriteconfig6 --file kwinrc --group Plugins --key slab-window-gapsEnabled false >/dev/null 2>&1 || true

if [[ -f "${BACKUP_DIR}/krunnerrc" ]]; then
  cp "${BACKUP_DIR}/krunnerrc" "${CONFIG_HOME}/krunnerrc"
elif [[ -f "${BACKUP_DIR}/krunnerrc.absent" ]]; then
  rm -f "${CONFIG_HOME}/krunnerrc"
fi
kquitapp6 krunner >/dev/null 2>&1 || killall krunner >/dev/null 2>&1 || true

if [[ -f "${BACKUP_DIR}/fonts.conf" ]]; then
  mkdir -p "${CONFIG_HOME}/fontconfig"
  cp "${BACKUP_DIR}/fonts.conf" "${CONFIG_HOME}/fontconfig/fonts.conf"
elif [[ -f "${BACKUP_DIR}/fonts.conf.absent" ]]; then
  rm -f "${CONFIG_HOME}/fontconfig/fonts.conf"
fi

rm -rf "${DATA_HOME}/fonts/slab-light"
if command -v fc-cache >/dev/null 2>&1; then
  fc-cache -f "${DATA_HOME}/fonts" >/dev/null 2>&1 || true
fi

for gver in gtk-3.0 gtk-4.0; do
  gcss="${CONFIG_HOME}/${gver}/gtk.css"
  rm -f "${CONFIG_HOME}/${gver}/slab-light-override.css" "${CONFIG_HOME}/${gver}/slab-dark-override.css"
  from_backup=0
  if [[ -f "${BACKUP_DIR}/${gver}-gtk.css" ]]; then
    mkdir -p "${CONFIG_HOME}/${gver}"
    cp "${BACKUP_DIR}/${gver}-gtk.css" "${gcss}"
    from_backup=1
  fi
  if [[ -f "${gcss}" ]]; then
    python3 - "${gcss}" "${from_backup}" <<'PY'
import re
import sys
from pathlib import Path

p = Path(sys.argv[1])
from_backup = sys.argv[2] == "1"
if not p.is_file():
    raise SystemExit(0)
orig = p.read_text(encoding="utf-8", errors="ignore")
txt = re.sub(r"(\})([ \t]*@import\b)", r"\1\n\2", orig.replace("\r\n", "\n"))
cleaned = re.sub(
    r"/\* BEGIN SLAB(?: (?:LIGHT|DARK))? OVERRIDE \*/.*?/\* END SLAB(?: (?:LIGHT|DARK))? OVERRIDE \*/[ \t]*\r?\n?",
    "",
    txt,
    flags=re.S,
)
cleaned = re.sub(
    r"""^[ \t]*@import\s+(?:url\(\s*(['"]?)slab-(?:light|dark)-override\.css\1\s*\)|(['"])slab-(?:light|dark)-override\.css\2)\s*;[ \t]*\r?\n?""",
    "",
    cleaned,
    flags=re.M,
)
if (
    "@define-color headerbar_bg_color #FFE066;" in cleaned
    and ".sidebar, placessidebar {" in cleaned
    and "entry:focus, searchentry:focus {" in cleaned
):
    start = cleaned.find("@define-color window_bg_color ")
    if start >= 0:
        end_m = re.search(r"scrollbar slider:hover\s*\{[^}]*\}[ \t]*\r?\n?", cleaned[start:], flags=re.S)
        if end_m is not None:
            cleaned = cleaned[:start] + cleaned[start + end_m.end() :]
if not from_backup and cleaned == txt:
    raise SystemExit(0)
if cleaned.strip():
    p.write_text(cleaned.strip() + "\n", encoding="utf-8", newline="\n")
else:
    p.unlink()
PY
  fi
done

if [[ -f "${BACKUP_DIR}/kvantum.kvconfig" ]]; then
  mkdir -p "${CONFIG_HOME}/Kvantum"
  cp "${BACKUP_DIR}/kvantum.kvconfig" "${CONFIG_HOME}/Kvantum/kvantum.kvconfig"
fi

if command -v python3 >/dev/null 2>&1; then
  python3 - "${CONFIG_HOME}" <<'PY'
import configparser, os, sys, tempfile
from pathlib import Path
config_home = Path(sys.argv[1])
for ver in ("gtk-3.0", "gtk-4.0"):
    ini_path = config_home / ver / "settings.ini"
    if not ini_path.is_file():
        continue
    parser = configparser.ConfigParser(interpolation=None, strict=False)
    parser.optionxform = str
    try:
        parser.read(ini_path, encoding="utf-8")
    except Exception:
        continue
    if parser.has_section("Settings"):
        parser.set("Settings", "gtk-application-prefer-dark-theme", "false")
        fd, tmp_name = tempfile.mkstemp(prefix=".settings.", suffix=".tmp", dir=str(ini_path.parent))
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as handle:
            parser.write(handle)
        os.replace(tmp_name, ini_path)
PY
fi
if command -v gsettings >/dev/null 2>&1; then
  gsettings set org.gnome.desktop.interface color-scheme 'default' >/dev/null 2>&1 || true
fi

rm -f "${CACHE_HOME}"/plasma* "${CACHE_HOME}/icon-cache.kcache" "${CACHE_HOME}"/ksycoca6* 2>/dev/null || true
if command -v kbuildsycoca6 >/dev/null 2>&1; then
  kbuildsycoca6 --noincremental >/dev/null 2>&1 || true
fi
if command -v plasma-apply-cursortheme >/dev/null 2>&1 && [[ -f "${BACKUP_DIR}/kcminputrc" ]]; then
  ORIG_CURSOR="$(grep -E '^cursorTheme=' "${BACKUP_DIR}/kcminputrc" | head -n 1 | cut -d= -f2- || true)"
  if [[ -n "${ORIG_CURSOR}" ]]; then
    plasma-apply-cursortheme "${ORIG_CURSOR}" >/dev/null 2>&1 || true
  fi
fi

kwriteconfig6 --file kwinrc --group Plugins --key slidingpopupsEnabled true >/dev/null 2>&1 || true
kwriteconfig6 --file kwinrc --group Plugins --key fadingpopupsEnabled true >/dev/null 2>&1 || true
kwriteconfig6 --file kwinrc --group Effect-slidingpopups --key SlideInTime --delete >/dev/null 2>&1 || true
kwriteconfig6 --file kwinrc --group Effect-slidingpopups --key SlideOutTime --delete >/dev/null 2>&1 || true

if [[ -n "${QDBUS_BIN}" ]]; then
  "${QDBUS_BIN}" org.kde.KWin /Effects org.kde.kwin.Effects.loadEffect fadingpopups >/dev/null 2>&1 || true
  "${QDBUS_BIN}" org.kde.KWin /Effects org.kde.kwin.Effects.loadEffect slidingpopups >/dev/null 2>&1 || true
  "${QDBUS_BIN}" org.kde.KWin /KWin org.kde.KWin.reconfigure || true
fi

systemctl --user start plasma-plasmashell.service || true
PLASMASHELL_STOPPED=0
trap - EXIT
echo "Restored original KDE config from ${BACKUP_DIR}."
