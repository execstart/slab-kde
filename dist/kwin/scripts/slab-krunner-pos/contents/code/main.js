var attachedRunners = {};
var adjustingRunners = {};

function positionKRunner(w) {
    if (!w || w.minimized || w.notification === true || w.popupWindow || w.onScreenDisplay) {
        return;
    }
    var cls = String(w.resourceClass || "").toLowerCase();
    var rname = String(w.resourceName || "").toLowerCase();
    if (cls !== "krunner" && rname !== "krunner") {
        return;
    }
    var id = String(w.internalId);
    if (adjustingRunners[id]) {
        return;
    }
    var g = w.frameGeometry;
    if (!g || g.width <= 0) {
        return;
    }
    var area = workspace.clientArea(KWin.PlacementArea, w);
    var outRect = w.output ? w.output.geometry : area;
    var targetY = Math.round(area.y + 32);
    var targetX = Math.round(outRect.x + (outRect.width - g.width) * 0.5);
    if (Math.abs(g.x - targetX) > 1 || Math.abs(g.y - targetY) > 1) {
        adjustingRunners[id] = true;
        try {
            w.frameGeometry = {
                x: targetX,
                y: targetY,
                width: g.width,
                height: g.height
            };
        } finally {
            adjustingRunners[id] = false;
        }
    }
}

function attachRunner(w) {
    if (!w || w.notification === true || w.popupWindow || w.onScreenDisplay) {
        return;
    }
    var cls = String(w.resourceClass || "").toLowerCase();
    var rname = String(w.resourceName || "").toLowerCase();
    if (cls !== "krunner" && rname !== "krunner") {
        return;
    }
    var id = String(w.internalId);
    if (attachedRunners[id]) {
        return;
    }
    attachedRunners[id] = true;
    positionKRunner(w);
    w.frameGeometryChanged.connect(function () {
        positionKRunner(w);
    });
    w.closed.connect(function () {
        delete attachedRunners[id];
        delete adjustingRunners[id];
    });
}

workspace.windowAdded.connect(attachRunner);

var existing = workspace.windowList();
for (var i = 0; i < existing.length; i++) {
    attachRunner(existing[i]);
}
