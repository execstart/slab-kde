#!/usr/local/bin/python3
"""Patch Plasma's Panel.qml so a Dodge Windows dock slides in after a desktop switch.
Run as root. usage: apply.py [slide_ms] [delay_ms] | apply.py --restore"""
import os, re, shutil, sys
P = '/usr/local/share/plasma/shells/org.kde.plasma.desktop/contents/views/Panel.qml'
B = P + '.before-delay'
C = '/usr/local/etc/slab-dock-anim.conf'   # "slide delay", or "off"
MARK = 'slab: own slide-in'
if sys.argv[1:] == ['--restore']:
    shutil.copy2(B, P); open(C, 'w').write('off\n'); sys.exit(print('original restored'))
saved = open(C).read().split() if os.path.exists(C) else []
if len(saved) != 2:
    saved = ['250', '0']
slide = int(sys.argv[1]) if len(sys.argv) > 1 else int(saved[0])
delay = int(sys.argv[2]) if len(sys.argv) > 2 else int(saved[1])
if not (0 <= slide <= 2000 and 0 <= delay <= 2000):
    sys.exit('values must be 0-2000 ms')
cur = open(P).read()
if MARK not in cur:          # unpatched (first run, or a package update): refresh the backup
    shutil.copy2(P, B)
s = open(B).read()
def rep(old, new):
    global s
    if s.count(old) != 1:
        sys.exit('Panel.qml changed upstream; not patching: ' + old.strip())
    s = s.replace(old, new)
rep('''    property ContainmentItem containment
''', '''    property ContainmentItem containment

    // slab: own slide-in, because KWin skips the panel slide during the desktop slide
    property int slabSlideMs: %d
    property int slabDelayMs: %d
    property real slabOffset: 0
    transform: Translate { y: root.slabOffset }
''' % (slide, delay))
rep('''        onTriggered: root.touchingWindow = !KWindowSystem.showingDesktop && root.touchingWindowDirect
    }
''', '''        onTriggered: {
            const touching = !KWindowSystem.showingDesktop && root.touchingWindowDirect
            // A window that left fullscreen or was closed: KWin slides the dock in by itself
            // then, and a second slide from here would throw it out again.
            const leftFullScreen = !touching && root.slabFullScreenWindow !== ""
                && (root.slabFullScreenWindow === root.slabActiveWindow()
                    || !root.slabWindowExists(root.slabFullScreenWindow))
            root.slabFullScreenWindow = touching && root.slabActiveIsFullScreen() ? root.slabActiveWindow() : ""
            if (touching && root.slabPinned && !desktopSwitchTimer.running) {
                return // slabUnpin() decides once the preview is gone
            }
            if (touching && root.slabParked) {
                return // already out of sight
            }
            if ((!touching && slabSlideIn.running) || (touching && slabSlideOut.running)) {
                return
            }
            if (touching !== root.touchingWindow && desktopSwitchTimer.running
                    && panel.visibilityMode === Panel.DodgeWindows && root.bottomEdge
                    && (touching || (!leftFullScreen && !root.slabHeld()))) { // no slide-in for a dock already showing
                slabSlideIn.stop()
                slabSlideOut.stop()
                slabRise.stop()
                root.slabParked = false
                if (touching) {
                    slabSlideOut.start()
                } else {
                    root.slabOffset = root.height
                    slabSlideIn.start()
                }
                return
            }
            slabSlideOut.stop()
            slabSlideIn.stop()
            slabRise.stop()
            root.slabParked = false
            root.slabOffset = 0
            root.touchingWindow = touching
        }
    }
    // Is the dock showing although a window touches it? Same rule as Plasma's
    // PanelView::restoreAutoHide(): pointer on it, or one of its previews open.
    property real slabLastHeld: 0
    property string slabFullScreenWindow: ""
    function slabActiveWindow() {
        const task = focusModel.activeTask
        return task.valid ? String(focusModel.data(task, TaskManager.AbstractTasksModel.WinIdList)) : ""
    }
    TaskManager.TasksModel { // every window, on all desktops
        id: everyWindowModel
        groupMode: TaskManager.TasksModel.GroupDisabled
    }
    function slabWindowExists(id) {
        for (let i = 0; i < everyWindowModel.count; i++) {
            if (String(everyWindowModel.data(everyWindowModel.makeModelIndex(i), TaskManager.AbstractTasksModel.WinIdList)) === id) {
                return true
            }
        }
        return false
    }
    function slabActiveIsFullScreen() {
        const task = focusModel.activeTask
        return task.valid && focusModel.data(task, TaskManager.AbstractTasksModel.IsFullScreen) === true
    }
    function slabPreviewOpen(item) {
        if (item.toolTipOpen === true) {
            return true
        }
        for (const child of item.children) {
            if (slabPreviewOpen(child)) {
                return true
            }
        }
        return false
    }
    function slabHeld() { // 300 ms: a click closes the preview just before the switch
        return !slabParked && (slabHover.hovered || slabPreviewOpen(root) || Date.now() - slabLastHeld < 300)
    }
    // Plasma hides the dock the moment a preview closes. When that was a click on
    // a window elsewhere, the dock would blink: hidden, then shown again by the
    // switch. So while a preview is open, pretend no window touches the dock, and
    // undo that shortly after it closed.
    property bool slabPinned: false
    function slabPin() {
        if (touchingWindow && bottomEdge && panel.visibilityMode === Panel.DodgeWindows
                && !slabSlideIn.running && !slabSlideOut.running) {
            slabPinned = true
            touchingWindow = false
        }
    }
    function slabUnpin() {
        if (!slabPinned) {
            return
        }
        slabPinned = false
        if (touchingWindow || slabSlideOut.running || KWindowSystem.showingDesktop || !touchingWindowDirect) {
            return
        }
        if (slabHover.hovered) {
            touchingWindow = true // Plasma keeps it up while the pointer is on it
        } else {
            slabSlideOut.start()
        }
    }
    // After sliding out, Plasma does not hide the dock while the pointer is still
    // over its window, so putting the content back at once would make it pop up
    // again. Keep the content out of sight until the pointer has left; the bottom
    // screen edge brings it back, as for a hidden dock.
    property bool slabParked: false
    property int slabAway: 0
    function slabPark() {
        slabParked = true
        slabAway = 0
        touchingWindow = true
        slabParkTimer.restart()
    }
    function slabPointerMoved() {
        if (slabParked && slabHover.hovered && slabHover.point.position.y >= height - 2) {
            slabParked = false
            slabRise.restart()
        }
    }
    Timer {
        id: slabParkTimer
        interval: 100
        repeat: true
        onTriggered: {
            root.slabAway = slabHover.hovered ? 0 : root.slabAway + 1
            if (!root.slabParked) {
                stop()
            } else if (root.slabAway >= 8) { // hidden by now, also after a desktop slide
                stop()
                root.slabParked = false
                root.slabOffset = 0
            }
        }
    }
    HoverHandler {
        id: slabHover
        parent: root.parent // the window, which does not move with slabOffset
        onPointChanged: root.slabPointerMoved()
        onHoveredChanged: {
            if (!hovered && !root.slabParked) {
                root.slabLastHeld = Date.now()
                if (root.slabPreviewOpen(root)) {
                    root.slabPin()
                }
                slabHeldTimer.start()
            }
        }
    }
    Timer { // runs only while a preview is open and the pointer is off the dock
        id: slabHeldTimer
        interval: 100
        repeat: true
        onTriggered: {
            if (slabHover.hovered) {
                stop()
                root.slabUnpin()
            } else if (root.slabPreviewOpen(root)) {
                root.slabLastHeld = Date.now()
                root.slabPin()
            } else if (Date.now() - root.slabLastHeld >= 300) {
                stop()
                root.slabUnpin()
            }
        }
    }
    TaskManager.VirtualDesktopInfo {
        onCurrentDesktopChanged: desktopSwitchTimer.restart()
    }
    Timer {
        id: desktopSwitchTimer
        interval: 300
    }
    SequentialAnimation {
        id: slabSlideOut
        NumberAnimation { target: root; property: "slabOffset"; to: root.height; duration: root.slabSlideMs; easing.type: Easing.InCubic }
        ScriptAction { script: root.slabPark() }
    }
    NumberAnimation { id: slabRise; target: root; property: "slabOffset"; to: 0; duration: root.slabSlideMs; easing.type: Easing.OutCubic }
    SequentialAnimation {
        id: slabSlideIn
        PauseAnimation { duration: 32 + root.slabDelayMs }
        ScriptAction { script: root.touchingWindow = false }
        NumberAnimation { target: root; property: "slabOffset"; to: 0; duration: root.slabSlideMs; easing.type: Easing.OutCubic }
    }
''')
# dodge only the focused window; with no focused window, keep Plasma's any-window rule
rep('''    property bool touchingWindowDirect: visibleWindowsModel.count > 0
''', '''    property bool touchingWindowDirect: visibleWindowsModel.count > 0
        && (panel.visibilityMode !== Panel.DodgeWindows
            || !focusModel.activeTask.valid || visibleWindowsModel.activeTask.valid)
    TaskManager.TasksModel {
        id: focusModel
        filterByCurrentVirtualDesktop: true
        filterByActivity: true
        filterHidden: true
        filterMinimized: true
        activity: activityInfo.currentActivity
        virtualDesktop: visibleWindowsModel.virtualDesktop
        groupMode: TaskManager.TasksModel.GroupDisabled
    }
''')
open(P, 'w').write(s)
open(C, 'w').write('%d %d\n' % (slide, delay))
print('slide %d ms, delay %d ms' % (slide, delay))
