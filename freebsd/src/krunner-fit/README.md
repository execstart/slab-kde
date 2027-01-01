# KRunner fit (plasma-workspace 6.8.4, krunner/)
fit.patch: floating KRunner starts at h/6 with an h/8 bottom margin, so it keeps
all borders and stays on screen below a top panel.
Build: cmake -S . -B build -DCMAKE_BUILD_TYPE=Release && cmake --build build
Installed: ~/.local/libexec/krunner-fit, wrapper ~/.local/bin/krunner-fit (falls
back to system krunner), ~/.local/share/dbus-1/services/org.kde.krunner.service.
krunnerrc: [General] FreeFloating=true. Undo: delete the service file and that key.
