import QtQuick
import QtQuick.Layouts
import QtQuick.Window
import org.kde.plasma.plasmoid
import org.kde.plasma.core as PlasmaCore
import org.kde.kirigami as Kirigami
import org.kde.plasma.plasma5support as Plasma5Support
import QtQuick.Controls as QQC2

PlasmoidItem {
    id: root
    Plasmoid.backgroundHints: PlasmaCore.Types.NoBackground
    preferredRepresentation: fullRepresentation
    toolTipMainText: ""
    toolTipSubText: ""
    implicitWidth: 274
    implicitHeight: 412
    Layout.minimumWidth: 274
    Layout.preferredWidth: 274
    Layout.maximumWidth: 274
    Layout.minimumHeight: 412
    Layout.preferredHeight: 412
    Layout.maximumHeight: 412
    readonly property bool isDark: (Kirigami.Theme.backgroundColor.r * 0.299 + Kirigami.Theme.backgroundColor.g * 0.587 + Kirigami.Theme.backgroundColor.b * 0.114) < 0.5
    readonly property color cCanvas: isDark ? "#181715" : "#FBF7F0"
    readonly property color cCard: isDark ? "#24221F" : "#FFFFFF"
    readonly property color cTrack: isDark ? "#2F2C27" : "#F2ECE1"
    readonly property color cBorder: isDark ? "#6E675C" : "#1C1B19"
    readonly property color cInnerBorder: isDark ? "#3E3A34" : "#DDD4C5"
    readonly property color cShadow: isDark ? "#090908" : "#1C1B19"
    readonly property color cInk: isDark ? "#F4EFE6" : "#1C1B19"
    readonly property color cInkMuted: isDark ? "#B3AA9C" : "#4E4942"
    readonly property color cInkOnAccent: "#1C1B19"
    readonly property color cHoverNeutral: isDark ? "#33302B" : "#FFF3BF"
    readonly property string monoFont: "JetBrains Mono"
    readonly property string uiFont: "Plus Jakarta Sans"
    readonly property string plannerScript: (function() { var s = Qt.resolvedUrl("../scripts/slab_planner.py").toString(); if (s.indexOf("file://") === 0) s = s.substring(7); try { return decodeURIComponent(s) } catch (e) { return s } })()
    function shellQuote(s) {
        return "'" + String(s).replace(/'/g, "'\\''") + "'"
    }
    property var taskItems: []
    property int openCount: 0
    property bool scratchUpdating: false
    property string scratchDraft: ""
    property bool scratchSavedVisible: false
    function plannerCmd(rest) {
        var base = "python3 " + shellQuote(plannerScript) + " " + rest
        var xdgPath = "${XDG_DATA_HOME:-$HOME/.local/share}/slab-light/scripts/slab_planner.py"
        var xdg = "python3 \"" + xdgPath + "\" " + rest
        return "if test -f \"" + xdgPath + "\"; then " + xdg + "; else " + base + "; fi"
    }
    function encodeUtf8Base64(text) {
        var s = String(text || "")
        var utf8 = []
        for (var i = 0; i < s.length; i++) {
            var code = s.charCodeAt(i)
            if (code < 0x80) {
                utf8.push(code)
            } else if (code < 0x800) {
                utf8.push(0xC0 | (code >> 6), 0x80 | (code & 0x3F))
            } else if (code >= 0xD800 && code <= 0xDBFF && i + 1 < s.length) {
                var next = s.charCodeAt(i + 1)
                if (next >= 0xDC00 && next <= 0xDFFF) {
                    code = 0x10000 + (((code - 0xD800) << 10) | (next - 0xDC00))
                    i++
                    utf8.push(0xF0 | (code >> 18), 0x80 | ((code >> 12) & 0x3F), 0x80 | ((code >> 6) & 0x3F), 0x80 | (code & 0x3F))
                } else {
                    utf8.push(0xEF, 0xBF, 0xBD)
                }
            } else if (code >= 0xD800 && code <= 0xDFFF) {
                utf8.push(0xEF, 0xBF, 0xBD)
            } else {
                utf8.push(0xE0 | (code >> 12), 0x80 | ((code >> 6) & 0x3F), 0x80 | (code & 0x3F))
            }
        }
        var alphabet = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/"
        var out = ""
        for (var j = 0; j < utf8.length; j += 3) {
            var b0 = utf8[j]
            var hasB1 = (j + 1) < utf8.length
            var hasB2 = (j + 2) < utf8.length
            var b1 = hasB1 ? utf8[j + 1] : 0
            var b2 = hasB2 ? utf8[j + 2] : 0
            var triplet = (b0 << 16) | (b1 << 8) | b2
            out += alphabet.charAt((triplet >> 18) & 0x3F)
            out += alphabet.charAt((triplet >> 12) & 0x3F)
            out += hasB1 ? alphabet.charAt((triplet >> 6) & 0x3F) : "="
            out += hasB2 ? alphabet.charAt(triplet & 0x3F) : "="
        }
        return out
    }
    function saveScratchFile() {
        var b64 = ""
        try { b64 = encodeUtf8Base64(root.scratchDraft) } catch (e) { return }
        if (b64.length > 120000) return
        var code = "import base64,os,sys,tempfile\nd=os.path.join(os.environ.get('XDG_DATA_HOME',os.path.expanduser('~/.local/share')),'slab-light')\nos.makedirs(d,exist_ok=True)\np=os.path.join(d,'scratch_note.txt')\ndata=base64.b64decode(sys.stdin.buffer.read().strip(),validate=True)\nfd,t=tempfile.mkstemp(dir=d,prefix='.scratch_note.',suffix='.tmp')\ntry:\n with os.fdopen(fd,'wb') as fh:\n  fd=-1\n  fh.write(data)\n  fh.flush()\n  os.fsync(fh.fileno())\n os.replace(t,p)\nexcept BaseException:\n if fd>=0:\n  os.close(fd)\n try:\n  os.unlink(t)\n except OSError:\n  pass\n raise\n"
        scratchDs.connectSource("printf '%s' " + shellQuote(b64) + " | python3 -c " + shellQuote(code))
    }
    function plannerRun(rest) { plannerDs.connectSource(plannerCmd(rest)) }
    function applyPlanner(obj) {
        if (!obj) return
        var tasks = obj.tasks || []
        taskItems = tasks
        var n = 0
        for (var i = 0; i < tasks.length; i++) { if (!tasks[i].done) n++ }
        openCount = n
    }
    Component.onCompleted: plannerRun("load")
    Timer {
        interval: 60000
        running: true
        repeat: true
        onTriggered: plannerRun("load")
    }
    Timer {
        id: scratchDebounce
        interval: 600
        running: false
        repeat: false
        onTriggered: {
            Plasmoid.configuration.scratchNote = root.scratchDraft
            saveScratchFile()
            scratchSavedVisible = true
            savedHideTimer.restart()
        }
    }
    Timer {
        id: savedHideTimer
        interval: 1600
        running: false
        repeat: false
        onTriggered: scratchSavedVisible = false
    }
    Plasma5Support.DataSource {
        id: plannerDs
        engine: "executable"
        connectedSources: []
        onNewData: function(sourceName, data) {
            var out = (data && data["stdout"]) ? String(data["stdout"]).trim() : ""
            if (out.length > 0) { try { applyPlanner(JSON.parse(out)) } catch (e) {} }
            disconnectSource(sourceName)
        }
    }
    Plasma5Support.DataSource {
        id: scratchDs
        engine: "executable"
        connectedSources: []
        onNewData: function(sourceName, data) { disconnectSource(sourceName) }
    }

    fullRepresentation: Item {
        implicitWidth: 274
        implicitHeight: 412
        Repeater {
            model: 6
            Rectangle {
                required property int index
                x: 36 + index * 40
                y: 8
                width: 11
                height: 29
                radius: 6
                color: Qt.rgba(0, 0, 0, 0)
                border.width: 2
                border.color: root.isDark ? "#D8D1C4" : "#1C1B19"
                z: 20
            }
        }
        Rectangle {
            x: 9
            y: 23
            width: 257
            height: 380
            radius: 20
            color: root.cShadow
            border.width: 0
        }
        Rectangle {
            x: 6
            y: 20
            width: 257
            height: 380
            radius: 20
            color: root.cCanvas
            border.width: 2
            border.color: root.cBorder
            clip: true
            Rectangle {
                x: 2
                y: 2
                width: parent.width - 4
                height: 50
                topLeftRadius: 18
                topRightRadius: 18
                bottomLeftRadius: 0
                bottomRightRadius: 0
                color: "#63E6BE"
            }
            Rectangle {
                x: 2
                y: 52
                width: parent.width - 4
                height: 2
                color: "#1C1B19"
            }
            Repeater {
                model: 6
                Rectangle {
                    required property int index
                    x: 30 + index * 40
                    y: 6
                    width: 11
                    height: 11
                    radius: 5
                    color: "#1C1B19"
                    z: 5
                }
            }
            Text {
                x: 16
                y: 30
                text: "DESK PAD"
                color: root.cInkOnAccent
                font.family: root.monoFont
                font.pixelSize: 11
                font.weight: Font.Bold
                font.hintingPreference: Font.PreferDefaultHinting
                renderType: Text.NativeRendering
            }
            Rectangle {
                x: 178
                y: 26
                width: 66
                height: 20
                radius: 8
                color: "#FBF7F0"
                border.width: 1
                border.color: "#1C1B19"
                Text {
                    anchors.centerIn: parent
                    text: root.openCount + " OPEN"
                    color: root.cInkOnAccent
                    font.family: root.monoFont
                    font.pixelSize: 9
                    font.weight: Font.Bold
                    font.hintingPreference: Font.PreferDefaultHinting
                    renderType: Text.NativeRendering
                }
            }
            Flickable {
                x: 12
                y: 64
                width: 233
                height: 168
                contentHeight: taskColumn.height
                clip: true
                boundsBehavior: Flickable.StopAtBounds
                Column {
                    id: taskColumn
                    width: 233
                    Repeater {
                        model: root.taskItems
                        Item {
                            id: taskRow
                            required property var modelData
                            width: 233
                            height: 34
                            property bool rowHover: taskRowMouse.containsMouse
                            Rectangle {
                                id: checkBox
                                x: 2
                                y: 9
                                width: 16
                                height: 16
                                radius: 4
                                color: modelData.done ? "#63E6BE" : root.cCard
                                border.width: modelData.done ? 2 : 1
                                border.color: modelData.done ? "#1C1B19" : root.cBorder
                                Image {
                                    anchors.centerIn: parent
                                    width: 12
                                    height: 12
                                    visible: modelData.done
                                    source: Qt.resolvedUrl("../icons/check.svg")
                                    sourceSize.width: Math.max(1, Math.round(width * (Screen.devicePixelRatio || 1)))
                                    sourceSize.height: Math.max(1, Math.round(height * (Screen.devicePixelRatio || 1)))
                                    smooth: true
                                }
                                MouseArea {
                                    anchors.fill: parent
                                    cursorShape: Qt.PointingHandCursor
                                    onClicked: root.plannerRun("toggle-task " + root.shellQuote(String(modelData.id || "")))
                                }
                            }
                            Text {
                                x: 26
                                anchors.verticalCenter: parent.verticalCenter
                                width: 172
                                elide: Text.ElideRight
                                text: String(modelData.text || "")
                                color: modelData.done ? root.cInkMuted : root.cInk
                                font.family: root.uiFont
                                font.pixelSize: 12
                                font.weight: Font.DemiBold
                                font.strikeout: Boolean(modelData.done)
                                font.hintingPreference: Font.PreferDefaultHinting
                                renderType: Text.NativeRendering
                            }
                            Rectangle {
                                x: 201
                                y: 6
                                width: 22
                                height: 22
                                radius: 6
                                color: delMouse.containsMouse ? "#FF8080" : Qt.rgba(0, 0, 0, 0)
                                border.width: 0
                                Behavior on color { ColorAnimation { duration: 110; easing.type: Easing.OutCubic } }
                                Image {
                                    anchors.centerIn: parent
                                    width: 12
                                    height: 12
                                    opacity: delMouse.containsMouse ? 1.0 : 0.55
                                    source: Qt.resolvedUrl((root.isDark && !delMouse.containsMouse) ? "../icons/close-chalk.svg" : "../icons/close.svg")
                                    sourceSize.width: Math.max(1, Math.round(width * (Screen.devicePixelRatio || 1)))
                                    sourceSize.height: Math.max(1, Math.round(height * (Screen.devicePixelRatio || 1)))
                                    smooth: true
                                }
                                MouseArea {
                                    id: delMouse
                                    anchors.fill: parent
                                    hoverEnabled: true
                                    cursorShape: Qt.PointingHandCursor
                                    onClicked: root.plannerRun("delete-task " + root.shellQuote(String(modelData.id || "")))
                                }
                            }
                            Row {
                                x: 2
                                y: 33
                                spacing: 4
                                Repeater {
                                    model: 26
                                    Rectangle { width: 5; height: 1; color: root.cInnerBorder; opacity: 0.7 }
                                }
                            }
                            MouseArea {
                                id: taskRowMouse
                                anchors.fill: parent
                                hoverEnabled: true
                                acceptedButtons: Qt.NoButton
                            }
                        }
                    }
                    Text {
                        visible: root.taskItems.length === 0
                        text: "No open tasks"
                        color: root.cInkMuted
                        font.family: root.uiFont
                        font.pixelSize: 12
                        font.weight: Font.Medium
                        font.hintingPreference: Font.PreferDefaultHinting
                        renderType: Text.NativeRendering
                    }
                }
            }
            Rectangle {
                x: 12
                y: 238
                width: 233
                height: 84
                radius: 12
                color: root.cTrack
                border.width: 1
                border.color: root.cBorder
                Text {
                    x: 12
                    y: 8
                    text: "SCRATCH NOTE"
                    color: root.cInkMuted
                    font.family: root.monoFont
                    font.pixelSize: 9
                    font.weight: Font.Bold
                    font.hintingPreference: Font.PreferDefaultHinting
                    renderType: Text.NativeRendering
                }
                Text {
                    anchors.right: parent.right
                    anchors.rightMargin: 12
                    y: 8
                    visible: root.scratchSavedVisible
                    text: "SAVED"
                    color: root.cInkMuted
                    font.family: root.monoFont
                    font.pixelSize: 9
                    font.weight: Font.Bold
                    font.hintingPreference: Font.PreferDefaultHinting
                    renderType: Text.NativeRendering
                }
                Flickable {
                    id: scratchFlick
                    x: 8
                    y: 24
                    width: 217
                    height: 52
                    clip: true
                    boundsBehavior: Flickable.StopAtBounds
                    flickableDirection: Flickable.VerticalFlick
                    contentWidth: width
                    contentHeight: Math.max(height, scratchArea.implicitHeight)
                    interactive: contentHeight > height
                    onContentHeightChanged: {
                        var maxY = Math.max(0, contentHeight - height)
                        if (contentY > maxY) contentY = maxY
                    }
                    QQC2.ScrollBar.vertical: QQC2.ScrollBar {
                        id: scratchScrollBar
                        policy: scratchFlick.contentHeight > scratchFlick.height ? QQC2.ScrollBar.AlwaysOn : QQC2.ScrollBar.AlwaysOff
                        width: 4
                        anchors.right: parent.right
                        contentItem: Rectangle {
                            implicitWidth: 4
                            radius: 2
                            color: root.cBorder
                            opacity: scratchScrollBar.active ? 0.85 : 0.45
                        }
                        background: Item {}
                    }
                    QQC2.TextArea {
                        id: scratchArea
                        width: scratchFlick.width - 8
                        height: Math.max(scratchFlick.height, implicitHeight)
                        leftPadding: 2
                        rightPadding: 2
                        topPadding: 2
                        bottomPadding: 4
                        color: root.cInk
                        font.family: root.uiFont
                        font.pixelSize: 12
                        wrapMode: TextEdit.Wrap
                        textFormat: TextEdit.PlainText
                        selectByMouse: true
                        background: Rectangle { color: Qt.rgba(0, 0, 0, 0) }
                        onCursorRectangleChanged: {
                            if (scratchFlick.contentHeight <= scratchFlick.height) return
                            var cy = cursorRectangle.y
                            var ch = cursorRectangle.height
                            var maxY = Math.max(0, scratchFlick.contentHeight - scratchFlick.height)
                            if (cy < scratchFlick.contentY) {
                                scratchFlick.contentY = Math.max(0, cy)
                            } else if (cy + ch > scratchFlick.contentY + scratchFlick.height) {
                                scratchFlick.contentY = Math.min(maxY, cy + ch - scratchFlick.height + 4)
                            }
                        }
                        Component.onCompleted: {
                            var savedNote = String(Plasmoid.configuration.scratchNote || "")
                            if (savedNote.length > 0 && text !== savedNote) {
                                root.scratchUpdating = true
                                root.scratchDraft = savedNote
                                deselect()
                                text = savedNote
                                root.scratchUpdating = false
                            }
                        }
                        onTextChanged: {
                            root.scratchDraft = text
                            if (!root.scratchUpdating) scratchDebounce.restart()
                        }
                    }
                }
            }
            Item {
                x: 12
                y: 332
                width: 233
                height: 36
                Rectangle {
                    y: 2
                    width: 197
                    height: 32
                    radius: 10
                    color: root.cTrack
                    border.width: 1
                    border.color: root.cBorder
                    QQC2.TextField {
                        id: addField
                        anchors.fill: parent
                        anchors.margins: 3
                        color: root.cInk
                        font.family: root.uiFont
                        font.pixelSize: 12
                        placeholderText: "Add task..."
                        background: Rectangle { color: Qt.rgba(0, 0, 0, 0) }
                        onAccepted: {
                            var t = text.trim()
                            if (t.length > 0) { root.plannerRun("add-task " + root.shellQuote(t)); deselect(); clear() }
                        }
                    }
                }
                Item {
                    x: 203
                    y: 2
                    width: 32
                    height: 32
                    Rectangle {
                        x: 2
                        y: 2
                        width: 30
                        height: 30
                        radius: 8
                        color: root.cShadow
                        border.width: 0
                    }
                    Rectangle {
                        id: addBtnFace
                        width: 30
                        height: 30
                        radius: 8
                        x: addBtnMouse.pressed ? 2 : (addBtnMouse.containsMouse ? -1 : 0)
                        y: addBtnMouse.pressed ? 2 : (addBtnMouse.containsMouse ? -1 : 0)
                        color: addBtnMouse.containsMouse ? "#FFEB99" : "#FFE066"
                        border.width: 2
                        border.color: "#1C1B19"
                        Behavior on x { NumberAnimation { duration: addBtnMouse.pressed ? 55 : 130; easing.type: addBtnMouse.pressed ? Easing.OutQuad : Easing.OutCubic } }
                        Behavior on y { NumberAnimation { duration: addBtnMouse.pressed ? 55 : 130; easing.type: addBtnMouse.pressed ? Easing.OutQuad : Easing.OutCubic } }
                        Image {
                            anchors.centerIn: parent
                            width: 16
                            height: 16
                            source: Qt.resolvedUrl("../icons/plus.svg")
                            sourceSize.width: Math.max(1, Math.round(width * (Screen.devicePixelRatio || 1)))
                            sourceSize.height: Math.max(1, Math.round(height * (Screen.devicePixelRatio || 1)))
                            smooth: true
                        }
                        MouseArea {
                            id: addBtnMouse
                            anchors.fill: parent
                            hoverEnabled: true
                            cursorShape: Qt.PointingHandCursor
                            onClicked: {
                                var t = addField.text.trim()
                                if (t.length > 0) { root.plannerRun("add-task " + root.shellQuote(t)); addField.deselect(); addField.clear() }
                            }
                        }
                    }
                }
            }
            Rectangle {
                anchors.fill: parent
                radius: 20
                color: "transparent"
                border.width: 2
                border.color: root.cBorder
                z: 50
            }
        }
    }
    compactRepresentation: Item {
        implicitWidth: 32
        implicitHeight: 32
        Image {
            anchors.centerIn: parent
            width: 28
            height: 28
            source: Qt.resolvedUrl("../icons/compact.svg")
            sourceSize.width: Math.max(1, Math.round(width * (Screen.devicePixelRatio || 1)))
            sourceSize.height: Math.max(1, Math.round(height * (Screen.devicePixelRatio || 1)))
            smooth: true
        }
    }
}
