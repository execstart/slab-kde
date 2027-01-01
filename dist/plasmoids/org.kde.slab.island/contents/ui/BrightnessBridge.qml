import QtQuick
import QtQml.Models
import org.kde.plasma.private.brightnesscontrolplugin

// Reports screen brightness changes to the island.
Item {
    id: bridge
    visible: false
    property int percent: 0
    property bool initialized: false
    signal hudPulse()

    ScreenBrightnessControl { id: control }

    Instantiator {
        model: control.displays
        delegate: QtObject {
            required property int brightness
            required property int maxBrightness
            readonly property int pct: maxBrightness > 0 ? Math.round(brightness * 100 / maxBrightness) : 0
            onPctChanged: {
                bridge.percent = pct
                if (bridge.initialized) bridge.hudPulse()
            }
            Component.onCompleted: bridge.percent = pct
        }
    }

    Timer {
        interval: 1500
        running: true
        onTriggered: bridge.initialized = true
    }
}
