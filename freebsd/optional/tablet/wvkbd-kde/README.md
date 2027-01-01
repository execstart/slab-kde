# wvkbd-kde: full on-screen keyboard for KDE Plasma (FreeBSD)

wvkbd 0.21.1 (GPL-3.0) patched to send keys through KWin's
`org_kde_kwin_fake_input`, since KWin lacks `zwp_virtual_keyboard_v1`.

Status: typing and the floating show/hide button confirmed by the user (2026-12-29).
Extra binary: ~/.local/bin/wvkbd-handle (same build, one-key "handle" layer).

Build:  cd src && gmake LAYOUT=deskintl PKGS="wayland-client xkbcommon pangocairo epoll-shim" wvkbd-deskintl
Files:  kwin-fake-input.patch, kwin_input.[ch] (src.orig is upstream)
Installed: ~/.local/bin/{wvkbd-kde,tablet-keyboard.sh,tablet-keyboard-toggle},
           ~/.local/share/applications/{wvkbd-kde,tablet-keyboard-toggle}.desktop,
           ~/.config/autostart/tablet-keyboard.desktop
Fallback to Maliit: touch ~/.config/tablet-keyboard-maliit, then log out and in.
Limitation: keys are interpreted with the system keymap (US); the non-Latin
layouts built into wvkbd will not type their own script.

Theme (2026-12-30): ~/.local/bin/slab-osk starts keyboard and button in the Coral
(or Coral Dark) colours. Patches: drw.c WVKBD_OUTLINE / WVKBD_SHADOW, main.c
WVKBD_MARGIN_BOTTOM, padded one-key handle layer. slab-theme runs `slab-osk restart`.
