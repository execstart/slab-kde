# xembedsniproxy: themed icon name for NetworkMgr
plasma-workspace 6.8.4 xembed-sni-proxy, patched (iconname.patch) to recognise
NetworkMgr's small tray picture and publish IconName, so Plasma draws the SVG.
(The directory name is from the first, abandoned 64px approach.)
Build (from this folder): cmake -S . -B build -DCMAKE_BUILD_TYPE=Release && cmake --build build
Installed: ~/.local/libexec/xembedsniproxy-64, used by ~/.local/bin/xembedsniproxy-keepalive
(original: xembedsniproxy-keepalive.orig; falls back to the system binary).
Needs the nm-*.svg icon themes (installed by install.sh system).
