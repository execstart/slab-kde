#!/bin/sh
# In tablet mode, run the full on-screen keyboard (wvkbd-kde) and show it only
# while a text field is focused. Stop it in laptop mode.
# Fallback: if ~/.config/tablet-keyboard-maliit exists, use Maliit as KWin's
# input method while in tablet mode instead.
apps=/usr/local/share/applications
osk=$HOME/.local/bin/slab-osk # keyboard and floating button, themed
log=${XDG_RUNTIME_DIR:-/tmp}/tablet-keyboard.log
mode=
text=

# Only one copy per session.
if [ "$1" != --locked ]; then
	exec /usr/bin/lockf -s -t 0 "${XDG_RUNTIME_DIR:-/tmp}/tablet-keyboard.lock" "$0" --locked
fi

prop() { # object interface property
	dbus-send --session --print-reply --dest=org.kde.KWin "$1" \
	    org.freedesktop.DBus.Properties.Get "string:$2" "string:$3" |
	    awk '/boolean/ {print $NF}'
}

set_im() {
	kwriteconfig6 --notify --file kwinrc --group Wayland --key InputMethod "$apps/$1"
}

set_mode() {
	[ "$1" = "$mode" ] && return
	mode=$1 text=
	pkill -x 'wvkbd-kde|wvkbd-handle'
	if [ "$mode" = true ] && [ -e "$HOME/.config/tablet-keyboard-maliit" ]; then
		set_im com.github.maliit.keyboard.desktop
		return
	fi
	set_im fcitx5-wayland-launcher.desktop
	if [ "$mode" = true ]; then
		"$osk" keyboard 9>&- &
		"$osk" handle 9>&- &
		sleep 1
	fi
}

sync_state() {
	set_mode "$(prop /org/kde/KWin org.kde.KWin.TabletModeManager tabletMode)"
	[ "$mode" = true ] || return
	new=$(prop /VirtualKeyboard org.kde.kwin.VirtualKeyboard activeClientSupportsTextInput)
	echo "$(date +%T) text=$new" >>"$log"
	# Every focus event on a text field shows the keyboard, so it comes back
	# after a manual hide. Hide only when focus really leaves text.
	if [ "$new" = true ]; then
		pkill -USR2 -x wvkbd-kde
	elif [ "$new" != "$text" ]; then
		pkill -USR1 -x wvkbd-kde
	fi
	text=$new
}

: >"$log"
sync_state
dbus-monitor --session \
    "type='signal',interface='org.kde.KWin.TabletModeManager',member='tabletModeChanged'" \
    "type='signal',interface='org.kde.kwin.VirtualKeyboard',member='activeClientSupportsTextInputChanged'" |
while read -r first rest; do
	[ "$first" = signal ] && sync_state
done
