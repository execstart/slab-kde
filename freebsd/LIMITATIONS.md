# Limitations and fixes

| Limitation | Fix or workaround |
|---|---|
| A Plasma or KDE upgrade reverts the patched system files (dock, logout dim, tab highlight). | Run `install.sh system dock` again. If the dock patch says upstream changed, edit `freebsd/src/dock/apply.py`. |
| An upgrade can stop the window frames, search box or tray helper loading. | Run `install.sh build` again. Without the frame plugin, image-based frames are used. |
| After a kernel upgrade the tablet driver may not load. | Run `install.sh tablet`, then reboot. |
| Spectacle patch is for kpipewire 6.8.4 only. | The step skips other versions. Normal recording still works. |
| Quick settings Wi-Fi handles open and WPA-PSK networks, not EAP or WEP. | Edit `/etc/wpa_supplicant.conf` by hand. |
| Quick settings Wi-Fi and Bluetooth need `doas -n`. | Add the rules in INSTALL.md. |
| Bluetooth: audio playback only, PIN pairing only, no Bluetooth LE, no microphone. Made for Intel USB adapters. | No fix. Use the built-in or a wired microphone. Install `iwmbt-firmware` for Intel adapters. |
| Never kill `virtual_oss` while Bluetooth audio is set up: a stuck one can block suspend. | Reboot if it happens. |
| Login screen does not follow `slab-theme` without passwordless `sed`. | Set it in System Settings > Login Screen. |
| IP-based weather location is off (it would send your address to a third party). | Set your city in the island and hub widget settings. |
| On-screen keyboard types with the US layout only. | No fix yet. |
| Screen auto-rotation is not part of this theme. | On the X13 Yoga Gen 2 install it from [freebsd-x13yoga-fixes](https://github.com/execstart/freebsd-x13yoga-fixes/tree/main/input/auto-rotation). Other machines need their own sensor driver. |
| Light look wants the Hackneyed-Dark cursor. | Install it if you like; otherwise Breeze is used. |
| Upstream's KWin scripts and GTK styling are not installed by this port. | Install by hand from `dist/kwin` and `dist/gtk` (untested on FreeBSD). |
| Layout was made for a 1536x960 logical screen (1920x1200 at 125%). | Drag the desktop widgets where you want them. |
| Dock patch changes Dodge Windows to look at the focused window only. | `apply.py --restore`, or skip the `dock` step. |

## Tested

The installer has not been run from start to finish on a second machine or a
fresh account. Treat the first run as a test.

Fedora and FreeBSD logos are trademarks of their owners.
