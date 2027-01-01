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
            if ((!touching && slabSlideIn.running) || (touching && slabSlideOut.running)) {
                return
            }
            if (touching !== root.touchingWindow && desktopSwitchTimer.running
                    && panel.visibilityMode === Panel.DodgeWindows && root.bottomEdge) {
                slabSlideIn.stop()
                slabSlideOut.stop()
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
            root.slabOffset = 0
            root.touchingWindow = touching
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
        ScriptAction { script: root.touchingWindow = true }
        PauseAnimation { duration: 100 }
        ScriptAction { script: root.slabOffset = 0 }
    }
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
