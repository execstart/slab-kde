#!/bin/sh
# Slab Coral on FreeBSD. Run as your own user inside a Plasma Wayland session:
#   ./freebsd/install.sh STEP...
# Main steps, in this order:
#   packages   install what is needed (doas)
#   files      copy themes, widgets, icons and scripts into your home
#   build      compile window frames, search box and tray helper
#   system     login screen, fonts, small QML patches, Bluetooth helper (doas)
#   theme      switch to Slab Coral
#   panels     REPLACE all panels with the top bar, dock and desktop widgets
#   dock       dock follows the focused window and slides (doas)
#   menuicon   FreeBSD logo on the application menu
#   check      report what is in place
# Optional: spectacle-fps tablet screen-off brightness-keys
set -eu
F=$(cd "$(dirname "$0")" && pwd)
D=$(dirname "$F")/dist
[ $# -gt 0 ] || { sed -n '2,15p' "$0"; exit 2; }
[ "$(id -u)" != 0 ] || { echo "run as your own user, not root" >&2; exit 1; }
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
S=$HOME/.local/share

home_copy() { # folder laid out like $HOME; @HOME@ is replaced
	rm -rf "$T/h"; cp -R "$1" "$T/h"
	grep -rl '@HOME@' "$T/h" | while read -r f; do sed -i '' "s|@HOME@|$HOME|g" "$f"; done
	tar -C "$T/h" -cf - . | tar -C "$HOME" -xf -
}

restart_plasma() {
	kquitapp6 plasmashell
	sleep 3
	# apps opened from the panel inherit its environment: login shell, home folder
	(
		for v in $(env | sed -nE 's/^(CLAUDE[A-Za-z0-9_]*|AI_AGENT|GIT_EDITOR|NoDefaultCurrentDirectoryInExePath|SHLVL|OLDPWD)=.*/\1/p'); do unset "$v"; done
		SHELL=$(getent passwd "$(id -un)" | cut -d: -f7); export SHELL
		cd "$HOME" && daemon -f kstart plasmashell
	)
	sleep 6
}

plasma_js() { qdbus6 org.kde.plasmashell /PlasmaShell org.kde.PlasmaShell.evaluateScript "$1"; }

packages() {
	doas pkg install -y plasma6-plasma Kvantum fcitx5 ja-fcitx5-anthy librsvg2-rust fastfetch ghostty \
	    konsole python3 qt6-tools sddm cmake-core gmake pkgconf kf6-extra-cmake-modules \
	    plasma6-layer-shell-qt libepoll-shim libxkbcommon pango cairo wayland virtual_oss_bluetooth
}

copy_into() { mkdir -p "$2"; tar -C "$1" -cf - . | tar -C "$2" -xf -; }

files() {
	copy_into "$D/plasmoids" "$S/plasma/plasmoids"
	copy_into "$D/plasma/desktoptheme" "$S/plasma/desktoptheme"
	copy_into "$D/plasma/look-and-feel" "$S/plasma/look-and-feel"
	copy_into "$D/aurorae/themes" "$S/aurorae/themes"
	copy_into "$D/color-schemes" "$S/color-schemes"
	copy_into "$D/konsole" "$S/konsole"
	copy_into "$D/wallpapers" "$S/wallpapers"
	copy_into "$D/Kvantum" "$HOME/.config/Kvantum"
	for d in "$D"/icons/slab-*/; do copy_into "$d" "$S/icons/$(basename "$d")"; done
	mkdir -p "$S/slab-freebsd"
	cp "$F/coral.py" "$F/colours.py" "$S/slab-freebsd/"
	# keep your own fastfetch settings
	[ ! -f "$HOME/.config/fastfetch/config.jsonc" ] ||
	    cp -n "$HOME/.config/fastfetch/config.jsonc" "$HOME/.config/fastfetch/config.jsonc.before-slab" || true
	home_copy "$F/home"
	# Ghostty reads the file slab-theme writes
	g=$HOME/.config/ghostty/config.ghostty
	[ -f "$g" ] || g=$HOME/.config/ghostty/config
	mkdir -p "${g%/*}"
	grep -qs 'slab.ghostty' "$g" || printf 'minimum-contrast = 3\nconfig-file = ?slab.ghostty\n' >>"$g"
	echo "files: done"
}

cmake_build() { # source-dir name
	cmake -S "$1" -B "$T/$2" -DCMAKE_BUILD_TYPE=Release >"$T/$2.log" 2>&1 &&
	    cmake --build "$T/$2" -j"$(sysctl -n hw.ncpu)" >>"$T/$2.log" 2>&1 || { tail -30 "$T/$2.log"; exit 1; }
}

build() {
	mkdir -p "$HOME/.local/libexec"
	for n in krunner-fit:krunner xembedsniproxy-64:xembedsniproxy; do
		d=${n%:*} bin=${n#*:}
		cmake_build "$F/src/$d" "$d"
		install -m 755 "$(find "$T/$d" -type f -name $bin -perm +111 | head -1)" "$HOME/.local/libexec/$d"
	done
	cmake_build "$F/src/slabdeco" slabdeco
	doas install -o root -g wheel -m 555 "$T/slabdeco/plugins/org.kde.kdecoration3/org.slab.frame.so" \
	    /usr/local/lib/qt6/plugins/org.kde.kdecoration3/
	# your own list of app colours is never overwritten
	[ -f "$HOME/.config/slabframerc" ] || cp "$F/src/slabdeco/slabframerc" "$HOME/.config/slabframerc"
	echo "build: done"
}

system() {
	doas mkdir -p /usr/local/share/sddm/themes /usr/local/share/fonts/slab /usr/local/share/icons /usr/local/etc/sddm.conf.d
	doas cp -R "$D"/sddm/slab-* /usr/local/share/sddm/themes/
	doas cp "$D"/fonts/*.ttf /usr/local/share/fonts/slab/
	doas cp -R "$F"/system/icons/slab-* /usr/local/share/icons/
	c=/usr/local/etc/sddm.conf.d/kde_settings.conf
	[ -f $c ] || printf '[Theme]\nCurrent=slab-coral\n' | doas tee $c >/dev/null
	grep -q '^\[Theme\]' $c || printf '\n[Theme]\nCurrent=slab-coral\n' | doas tee -a $c >/dev/null
	for kv in Current=slab-coral CursorTheme=slab-paper; do
		grep -q "^${kv%=*}=" $c || doas sed -i '' "s/^\[Theme\]/&\\
$kv/" $c
		doas sed -i '' "s/^${kv%=*}=.*/$kv/" $c
	done
	d=/usr/local/share/icons/default
	doas mkdir -p $d
	[ ! -f $d/index.theme ] || doas cp -n $d/index.theme $d/index.theme.before-slab || true
	printf '[Icon Theme]\nInherits=slab-paper\n' | doas tee $d/index.theme >/dev/null
	# logout screen dim and popup tab highlight; Plasma upgrades revert these
	q=/usr/local/share/plasma/shells/org.kde.plasma.desktop/contents/logout/Logout.qml
	doas cp -n $q $q.before-slab || true
	doas sed -i '' '/id: backgroundRect/,/}/ { s|color: "black"|color: Kirigami.Theme.backgroundColor|; s|opacity: 0.85|opacity: 0.94|; }' $q
	d=/usr/local/lib/qt6/qml/org/kde/plasma/components
	doas cp -n $d/TabBar.qml $d/TabBar.qml.before-slab || true
	doas cp -n $d/qmldir $d/qmldir.before-slab || true
	doas sed -i '' 's|prefix: control.position == T.TabBar.Header ? "north-active-tab" : "south-active-tab"$|prefix: ["slab-tab", control.position == T.TabBar.Header ? "north-active-tab" : "south-active-tab"]|' $d/TabBar.qml
	doas sed -i '' '/^prefer /d' $d/qmldir
	doas install -o root -g wheel -m 555 "$F/slab-bt-helper" /usr/local/libexec/slab-bt
	fc-cache -f
	echo "system: done"
}

theme() {
	"$HOME/.local/bin/slab-theme" coral
	kwriteconfig6 --file krunnerrc --group General --key FreeFloating true
	# top panel slides out and in around fullscreen windows
	kwriteconfig6 --file kwinrc --group Plugins --key slab-panel-fullscreenEnabled true
	qdbus6 org.kde.KWin /Effects org.kde.kwin.Effects.loadEffect slab-panel-fullscreen >/dev/null || true
	echo "theme: done"
}

panels() {
	c=$HOME/.config/plasma-org.kde.plasma.desktop-appletsrc
	[ ! -f "$c" ] || cp "$c" "$c.before-slab.$(date +%Y%m%d%H%M%S)"
	l=
	for a in systemsettings org.kde.dolphin org.kde.plasma-systemmonitor com.mitchellh.ghostty ghostty org.kde.kwrite waterfox; do
		[ ! -f "/usr/local/share/applications/$a.desktop" ] && [ ! -f "$S/applications/$a.desktop" ] || l="$l\"applications:$a.desktop\", "
	done
	plasma_js "panels().forEach(function (p) { p.remove(); }); $(sed "s|@LAUNCHERS@|${l%, }|" "$F/layout.js")"
	# four workspaces for the pager
	n=$(qdbus6 org.kde.KWin /VirtualDesktopManager org.kde.KWin.VirtualDesktopManager.count)
	while [ "$n" -lt 4 ]; do
		qdbus6 org.kde.KWin /VirtualDesktopManager createDesktop "$n" "Desktop $((n + 1))"
		n=$((n + 1))
	done
	echo "panels: done"
}

dock() {
	doas python3 -I "$F/src/dock/apply.py"
	restart_plasma
	echo "dock: done"
}

menuicon() {
	i=$S/icons/hicolor/scalable/apps/slab-menu-freebsd-coral.svg
	plasma_js "panels().forEach(function (p) { p.widgets('org.kde.plasma.kickoff').forEach(function (w) { w.currentConfigGroup = ['General']; w.writeConfig('icon', '$i'); w.reloadConfig(); }); });"
	echo "menuicon: done"
}

spectacle_fps() {
	v=$(pkg query %v plasma6-kpipewire | cut -d_ -f1)
	[ "$v" = 6.8.4 ] || { echo "spectacle-fps: made for kpipewire 6.8.4, you have $v; skipped"; return; }
	f=kpipewire-6.8.4.tar.xz
	fetch -q -o "$T/$f" "https://download.kde.org/stable/plasma/6.8.4/$f"
	[ "$(sha256 -q "$T/$f")" = 46ac2f7ddb4e2b4ea7580174cc52341b0702904a4e40edfc6e3aad5d859f52ce ] ||
	    { echo "spectacle-fps: checksum mismatch"; exit 1; }
	tar -C "$T" -xf "$T/$f"
	for p in fps color; do patch -s -d "$T/kpipewire-6.8.4" -p1 <"$F/optional/spectacle-fps/$p.patch"; done
	cmake_build "$T/kpipewire-6.8.4" kpw
	mkdir -p "$HOME/.local/lib/spectacle-fps"
	install -m 755 "$T/kpw/bin/libKPipeWireRecord.so.6.8.4" "$HOME/.local/lib/spectacle-fps/"
	ln -sf libKPipeWireRecord.so.6.8.4 "$HOME/.local/lib/spectacle-fps/libKPipeWireRecord.so.6"
	home_copy "$F/optional/spectacle-fps/home"
	echo "spectacle-fps: done (log out and in)"
}

tablet() { # ThinkPad X13 Yoga Gen 2
	home_copy "$F/optional/tablet/home"
	cp -R "$F/optional/tablet/wvkbd-kde/src" "$T/wvkbd"
	gmake -C "$T/wvkbd" LAYOUT=deskintl PKGS="wayland-client xkbcommon pangocairo epoll-shim" \
	    wvkbd-deskintl >"$T/wvkbd.log" 2>&1 || { tail -30 "$T/wvkbd.log"; exit 1; }
	install -m 755 "$T/wvkbd/wvkbd-deskintl" "$HOME/.local/bin/wvkbd-kde"
	install -m 755 "$T/wvkbd/wvkbd-deskintl" "$HOME/.local/bin/wvkbd-handle"
	cp "$F"/optional/tablet/yogatablet/* "$T/"
	make -C "$T"
	doas install -m 555 "$T/yogatablet.ko" /boot/modules/
	sysrc -c kld_list | grep -qw yogatablet || doas sysrc kld_list+=yogatablet
	kldstat -qm yogatablet || doas kldload yogatablet
	echo "tablet: done (log out and in)"
}

screen_off() {
	doas install -o root -g wheel -m 555 "$F/optional/screen-off/slab_screen.rc" /usr/local/etc/rc.d/slab_screen
	echo "screen-off: done"
}

brightness_keys() { # ThinkPad only
	[ -n "$(sysctl -qn dev.acpi_ibm.0.events)" ] || { echo "brightness-keys: no acpi_ibm here; skipped"; return; }
	K=$F/optional/brightness-keys
	doas install -o root -g wheel -m 755 "$K/thinkpad-brightness" /usr/local/libexec/thinkpad-brightness
	doas install -o root -g wheel -m 644 "$K/thinkpad-brightness.conf" /etc/devd/thinkpad-brightness.conf
	doas sysrc -f /etc/sysctl.conf dev.acpi_ibm.0.handlerevents="0x10 0x11" >/dev/null
	doas service devd restart
	echo "brightness-keys: done (reboot)"
}

check() {
	has() { if [ -e "$2" ]; then echo "ok       $1"; else echo "MISSING  $1"; fi; }
	has widgets "$S/plasma/plasmoids/org.kde.slab.deck"
	has "theme switcher" "$HOME/.local/bin/slab-theme"
	has "window frames" /usr/local/lib/qt6/plugins/org.kde.kdecoration3/org.slab.frame.so
	has "search box" "$HOME/.local/libexec/krunner-fit"
	has "tray helper" "$HOME/.local/libexec/xembedsniproxy-64"
	has "panel slide" "$S/kwin/effects/slab-panel-fullscreen/metadata.json"
	has "login theme" /usr/local/share/sddm/themes/slab-coral
	has "Bluetooth helper" /usr/local/libexec/slab-bt
	if grep -q 'slab: own slide-in' /usr/local/share/plasma/shells/org.kde.plasma.desktop/contents/views/Panel.qml
	then echo "ok       dock patch"; else echo "MISSING  dock patch"; fi
	echo "colour scheme: $(kreadconfig6 --group General --key ColorScheme)"
}

for step in "$@"; do
	case $step in
	packages|files|build|system|theme|panels|dock|menuicon|tablet|check) $step ;;
	spectacle-fps) spectacle_fps ;;
	screen-off) screen_off ;;
	brightness-keys) brightness_keys ;;
	*) echo "unknown step: $step" >&2; exit 2 ;;
	esac
done
