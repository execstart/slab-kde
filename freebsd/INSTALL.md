# Slab Coral on FreeBSD

A port of [slab-kde](https://github.com/rohangadakh/slab-kde) (from commit
3ef54fa) to FreeBSD, with a Coral variant. Made on FreeBSD 15.1, KDE Plasma
6.8 (Wayland), ThinkPad X13 Yoga Gen 2. Upstream's `install.sh` is for Linux:
**do not use it here.** Read [LIMITATIONS.md](LIMITATIONS.md) first.

## 1. Before you start

- A working Plasma 6.8 Wayland session, and your user in group `wheel`.
- `doas` installed (`pkg install doas`), with rules in `/usr/local/etc/doas.conf`:

      permit persist :wheel
      # used by the quick settings tiles, which cannot ask for a password
      permit nopass :wheel as root cmd ifconfig
      permit nopass :wheel as root cmd chmod args 600 /etc/wpa_supplicant.conf
      permit nopass :wheel as root cmd /usr/local/libexec/slab-bt

  Switching the login screen along with the theme also needs passwordless
  `sed`. That is effectively full root, so it is not in the list: without it
  only the login screen stays as it was.
- Wi-Fi through `wpa_supplicant` on `wlan0`, with these lines at the top of
  `/etc/wpa_supplicant.conf` so the quick settings tile can talk to it:

      ctrl_interface=/var/run/wpa_supplicant
      ctrl_interface_group=wheel
      update_config=1

- A snapshot or boot environment, so you can go back: `doas bectl create pre-slab`.
  It does not cover your home directory; copy `~/.config` too.

## 2. Install

Run inside the Plasma session, as your own user:

    git clone -b freebsd https://github.com/execstart/slab-kde
    cd slab-kde
    ./freebsd/install.sh packages files build
    ./freebsd/install.sh system theme
    ./freebsd/install.sh panels        # REPLACES all your panels (old config is backed up)
    ./freebsd/install.sh dock menuicon
    ./freebsd/install.sh check

Log out and back in.

## 3. Optional

| Step | What it does | For |
|---|---|---|
| `spectacle-fps` | 60 fps screen recording with right colours | kpipewire 6.8.4 only |
| `screen-off` | screen goes dark as soon as suspend starts | laptops |
| `brightness-keys` | brightness keys show the KDE popup | ThinkPads |
| `tablet` | tablet mode and on-screen keyboard | X13 Yoga Gen 2 only |

## 4. Finishing by hand

- **Terminal font:** the screenshots use Maple Mono NF CN at size 12. Add
  `font-family = Maple Mono NF CN` to the Ghostty config if you install it.
- **Shortcuts:** Meta+S menu, Meta+A quick settings, Meta+D tray,
  Meta+Shift+D hub, Alt+F9 island. If Meta+D still shows the desktop, change
  it in System Settings > Keyboard > Shortcuts.
- **Japanese input:** choose Fcitx 5 under Virtual Keyboard and add Anthy.

## Everyday use

    slab-theme coral | coral-dark | light | dark
    doas python3 -I freebsd/src/dock/apply.py 250 0   # dock slide time and delay in ms

**Dark apps in the light theme:** apps that draw their own dark content (mpv,
Aeri) show a thin light line inside the window frame. Give them a colour in
`~/.config/slabframerc`:

    qdbus6 org.kde.KWin /KWin queryWindowInfo | grep resourceClass   # then click the window
    # add a line NAME=#RRGGBB under [Inside], then:
    qdbus6 org.kde.KWin /KWin reconfigure

The Dark Mode tile in quick settings switches between Coral and Coral Dark.
Ghostty follows the light/dark setting by itself.

## Undo

- Panels: copy `~/.config/plasma-org.kde.plasma.desktop-appletsrc.before-slab.*`
  back while plasmashell is stopped.
- Dock: `doas python3 -I freebsd/src/dock/apply.py --restore`.
- Top panel sliding for fullscreen windows: turn off "Panel slide for fullscreen
  windows" in System Settings > Desktop Effects.
- Other patched system files have a `.before-slab` copy beside them.
- Theme: System Settings > Colors & Themes > Global Theme > Breeze.
