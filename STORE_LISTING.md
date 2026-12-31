# KDE Store (`store.kde.org`) Listing Pack: Slab KDE (`v1.2.6`)

**Creator:** Rohan Gadakh (`rohangadakh`)
**Source Repository:** `https://github.com/rohangadakh/slab-kde`
**KDE Store Dark Page:** https://www.opendesktop.org/p/2384864/
**KDE Store Light Page:** https://www.opendesktop.org/p/2384881
**Security & Trust Guarantee:** Zero `sudo` by default · Zero symlinks · Zero CRLF bytes · Every QML file passes offscreen Qt6 `QQmlComponent` compile verification.

---

## Ready-to-Upload Archive Mapping (`release/`)

| KDE Store Category | Product Name | Local Archive File | License |
| :--- | :--- | :--- | :--- |
| **121 Global Themes** | Slab Light (Global Theme) | `slab-light-cat121-global-theme.tar.gz` | `GPL-3.0` |
| **104 Plasma Styles** | Slab Light (Plasma Style) | `slab-light-cat104-plasma-style.tar.gz` | `GPL-3.0` |
| **112 Color Schemes** | Slab Light (Color Scheme) | `slab-light-cat112-color-scheme.tar.gz` | `GPL-3.0` |
| **114 Window Decorations (Aurorae)** | Slab Light (Aurorae) | `slab-light-cat114-aurorae.tar.gz` | `GPL-3.0` |
| **SDDM Login Themes (Opt-In)** | Slab Light (SDDM Qt6) | `slab-light-sddm-theme.tar.gz` | `GPL-3.0` |
| **121 Global Themes (Dark)** | Slab Dark (Global Theme) | `slab-dark-cat121-global-theme.tar.gz` | `GPL-3.0` |
| **104 Plasma Styles (Dark)** | Slab Dark (Plasma Style) | `slab-dark-cat104-plasma-style.tar.gz` | `GPL-3.0` |
| **112 Color Schemes (Dark)** | Slab Dark (Color Scheme) | `slab-dark-cat112-color-scheme.tar.gz` | `GPL-3.0` |
| **114 Window Decorations (Dark)** | Slab Dark (Aurorae) | `slab-dark-cat114-aurorae.tar.gz` | `GPL-3.0` |
| **SDDM Login Themes (Dark, Opt-In)** | Slab Dark (SDDM Qt6) | `slab-dark-sddm-theme.tar.gz` | `GPL-3.0` |
| **Extras Bundle** | Fastfetch, Konsole, Chrome MV3, Kate, Kitty, Alacritty | `slab-light-extras-bundle.tar.gz` | `GPL-3.0` |
| **Complete Suite** | Slab Light + Dark v1.2.6 Complete | `slab-light-v1.2.6-complete.tar.gz` | `GPL-3.0` + `CC-BY-SA-4.0` |

Every packaged theme/bundle directory (except flat `cat112` color scheme files, which must sit at archive root for KDE discovery) ships with `LICENSE`, `LICENSES/` (GPL-3.0, CC-BY-SA-4.0, MIT Hugeicons, OFL Plus Jakarta Sans, OFL JetBrains Mono), and `TRADEMARKS.md`.

---

## KDE Store vs. GitHub `./install.sh`

| What KDE Store Alone Installs (`cat121`) | What `./install.sh` from GitHub Adds |
| :--- | :--- |
| Look-and-Feel package (`org.kde.slab-light` or `org.kde.slab-dark`), Boot Splash (`Splash.qml`), Lock Screen (`LockScreen.qml`), OSD (`Osd.qml`), default Breeze cursor reference (`Breeze_Light` for Light, `breeze_cursors` for Dark) | Full color scheme, Plasma Style, Aurorae v2 window decoration, Slab icon themes, 4K wallpapers, Kvantum theme (auto-detected when installed), bundled Plus Jakarta Sans and JetBrains Mono fonts + `fc-cache`, custom top-bar and floating dock layout (`Slab Strip`, `Slab Deck`, `Slab Pager`, `Slab Hub`), 4 desktop widgets, Konsole profile, Fastfetch config, immutable backup snapshot, and clean Light/Dark switching |

Custom Slab cursors are parked out of v1.2.6 for a future redesign. Both variants use stock Breeze cursors by default (`Breeze_Light` for Light, `breeze_cursors` for Dark).

Standalone `cat121` archives deliberately do **not** set `widgetStyle=kvantum`, so they never break widget rendering on systems without Kvantum. Standalone `cat121` packages require Plasma `6.4+` (`aurorae.v2`), while `./install.sh` supports Plasma `6.2+` (including Debian 13 Plasma `6.3`). The standalone `org.kde.slab-dark` Global Theme requires installing the companion Dark packages below (or running `./install.sh --dark`). Companion packages:

- **112** Color Scheme (`SlabLight.colors` / `SlabDark.colors`)
- **104** Plasma Style (`slab-light` / `slab-dark`)
- **114** Window Decoration (`slab-light` / `slab-dark` Aurorae)

Recommended full installation from GitHub:

```bash
git clone https://github.com/rohangadakh/slab-kde.git
cd slab-kde
./install.sh
```

---

## Copy-Paste Description: Slab Light (https://www.opendesktop.org/p/2384881)

**Tagline:** High-contrast Neo-Brutalism for KDE Plasma 6. Warm Risograph Paper, crisp `#1C1B19` ink frames, hard offset shadows, and zero blur.

**Description:**
Slab Light (`slab-light`) v1.2.6 is a deterministic, WCAG 2.1 AA audited Neo-Brutalist Global Theme for KDE Plasma 6:

- **Verified Platform:** KDE Plasma 6.8.1 · Wayland (Fedora 45 KDE).
- **Requirements:** KDE Plasma 6.2+ (Qt 6.7+) via `./install.sh`; standalone `cat121` requires Plasma 6.4+ (`aurorae.v2`). Plasma 5 is rejected upfront by `install.sh`.
- **Network & Privacy:** Only the Weather view makes outbound requests (`get.geojs.io` / `ipwho.is` IP geolocation when no manual city is set, plus `api.open-meteo.com`). Setting a manual city disables IP lookup completely.
- **Cursors:** Uses stock `Breeze_Light` cursors by default (custom Slab cursors are parked for a future release).
- **What this KDE Store package installs:** `org.kde.slab-light` Global Theme (Warm Paper Boot Splash, Bento Flip-Clock Lock Screen, Neo-Brutalist OSD, and `Breeze_Light` cursor default). It does not force Kvantum.
- **Full desktop setup from GitHub:** Run `git clone https://github.com/rohangadakh/slab-kde.git && cd slab-kde && ./install.sh` to install both Light and Dark assets, fonts, Plasma Style, Aurorae v2, icons, wallpapers, widgets, top bar + floating dock layout, and an immutable backup snapshot (use `--keep-layout` to preserve existing panels or `--no-apply` to copy files only).
- **Uninstall:** `./uninstall.sh` removes Slab files, cleans legacy cursor/config entries, restores your previous layout backup, and restarts Plasma Shell without needing a reboot.
- **X11 Note:** Core theme, Dynamic Island, Control Center, and widgets work on X11. The full-screen Slab Hub overlay requires Wayland layer-shell (`layer-shell-qt`).

**Tags:** `neo-brutalism`, `brutalist`, `light`, `high-contrast`, `plasma6`, `global-theme`, `aurorae`, `lockscreen`, `sddm`, `wcag`

---

## Copy-Paste Description: Slab Dark (https://www.opendesktop.org/p/2384864/)

**Tagline:** High-contrast Warm Obsidian Neo-Brutalism for KDE Plasma 6. Deep matte ink surfaces, Hero Yellow `#FFE066` accents, hard offset shadows, and zero blur.

**Description:**
Slab Dark (`slab-dark`) v1.2.6 is a deterministic, WCAG 2.1 AA audited Neo-Brutalist Global Theme for KDE Plasma 6:

- **Verified Platform:** KDE Plasma 6.8.1 · Wayland (Fedora 45 KDE).
- **Requirements:** KDE Plasma 6.2+ (Qt 6.7+) via `./install.sh`; standalone `cat121` requires Plasma 6.4+ (`aurorae.v2`). Plasma 5 is rejected upfront by `install.sh`.
- **Network & Privacy:** Only the Weather view makes outbound requests (`get.geojs.io` / `ipwho.is` IP geolocation when no manual city is set, plus `api.open-meteo.com`). Setting a manual city disables IP lookup completely.
- **Companion Packages:** Installing standalone `org.kde.slab-dark` also requires the companion Dark packages (`112`, `104`, `114`) or running `./install.sh --dark`.
- **Cursors:** Uses stock `breeze_cursors` by default (custom Slab cursors are parked for a future release).
- **What this KDE Store package installs:** `org.kde.slab-dark` Global Theme (Warm Obsidian Boot Splash, Bento Flip-Clock Lock Screen, Neo-Brutalist OSD, and `breeze_cursors` default). It does not force Kvantum.
- **Full desktop setup from GitHub:** Run `git clone https://github.com/rohangadakh/slab-kde.git && cd slab-kde && ./install.sh --dark` (or bare `./install.sh` and choose Dark interactively) to install both Dark and Light assets, fonts, Plasma Style, Aurorae v2, icons, wallpapers, widgets, top bar + floating dock layout, and an immutable backup snapshot (use `--keep-layout` to preserve existing panels or `--no-apply` to copy files only).
- **Uninstall:** `./uninstall.sh` removes Slab files, cleans legacy cursor/config entries, restores your previous layout backup, and restarts Plasma Shell without needing a reboot.
- **X11 Note:** Core theme, Dynamic Island, Control Center, and widgets work on X11. The full-screen Slab Hub overlay requires Wayland layer-shell (`layer-shell-qt`).

**Tags:** `neo-brutalism`, `brutalist`, `dark`, `high-contrast`, `plasma6`, `global-theme`, `aurorae`, `lockscreen`, `sddm`, `wcag`
