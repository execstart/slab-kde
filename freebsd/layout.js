// Top bar, dock and desktop widgets. install.sh removes the old panels first.
var d = desktopForScreen(0);
d.widgets().forEach(function (w) { if (w.type.indexOf("org.kde.slab.widget.") === 0) w.remove(); });
var g = screenGeometry(0);
d.addWidget("org.kde.slab.widget.notes", Math.round((g.width - 640) / 2), 240, 640, 416);
d.addWidget("org.kde.slab.widget.clock", 48, 352, 400, 128);

var top = new Panel;
top.screen = 0; top.location = "top"; top.alignment = "center"; top.lengthMode = "fill";
top.floating = false; top.floatingApplets = true; top.opacity = "translucent"; top.hiding = "none"; top.height = 44;
function spacer(expanding, length) {
  var s = top.addWidget("org.kde.plasma.panelspacer");
  s.currentConfigGroup = ["General"];
  s.writeConfig("expanding", expanding);
  if (length) s.writeConfig("length", length);
}
spacer(false, 12);
var k = top.addWidget("org.kde.plasma.kickoff");
k.globalShortcut = "Meta+S";
top.addWidget("org.kde.slab.pager");
top.addWidget("org.kde.slab.hub").globalShortcut = "Meta+Shift+D";
spacer(true);
top.addWidget("org.kde.slab.island").globalShortcut = "Alt+F9";
spacer(true);
var tray = top.addWidget("org.kde.plasma.systemtray");
tray.globalShortcut = "Meta+D";
top.addWidget("org.kde.slab.deck").globalShortcut = "Meta+A";
spacer(false, 6);

var dock = new Panel;
dock.screen = 0; dock.location = "bottom"; dock.alignment = "center"; dock.lengthMode = "fit";
dock.floating = true; dock.opacity = "opaque"; dock.hiding = "dodgewindows"; dock.height = 58;
var it = dock.addWidget("org.kde.plasma.icontasks");
it.currentConfigGroup = ["General"];
it.writeConfig("launchers", [@LAUNCHERS@]);
it.writeConfig("iconSpacing", 0);
it.writeConfig("showOnlyCurrentDesktop", false); // apps from all workspaces
it.writeConfig("fill", false);
panels().forEach(function (p) {
  print(p.id + " " + p.location + " screen" + p.screen + ": " + p.widgets().map(function (w) { return w.type; }).join(" ") + "\n");
});
