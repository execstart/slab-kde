import QtQuick

Rectangle {
    id: root
    color: "#181715"

    property int stage: 0

    readonly property string uiFont: "Plus Jakarta Sans"
    readonly property string monoFont: "JetBrains Mono"
    readonly property string inkColor: "#F4EFE6"
    readonly property string mutedColor: "#B3AA9C"
    readonly property string surfaceColor: "#24221F"
    readonly property string marigoldColor: "#FF7B6B"
    readonly property string coralColor: "#FF9E8A"
    readonly property string skyColor: "#8E9AFF"
    readonly property string mintColor: "#2EC4B6"
    readonly property string trackColor: "#141311"
    readonly property string shadowColor: "#090908"

    Image {
        anchors.horizontalCenter: parent.horizontalCenter
        anchors.verticalCenter: parent.verticalCenter
        anchors.verticalCenterOffset: -28
        width: 64
        height: 64
        source: Qt.resolvedUrl("../images/slab-logo-emblem.svg")
        fillMode: Image.PreserveAspectFit
        smooth: true
    }

    Rectangle {
        anchors.horizontalCenter: parent.horizontalCenter
        anchors.verticalCenter: parent.verticalCenter
        anchors.verticalCenterOffset: 34
        width: 220
        height: 10
        radius: 5
        color: root.surfaceColor
        border.width: 2
        border.color: root.inkColor
        clip: true

        Rectangle {
            x: 2
            y: 2
            height: 6
            radius: 3
            width: Math.max(8, Math.round(216 * Math.min(1, Math.max(0.04, root.stage / 6))))
            color: root.marigoldColor
            Behavior on width {
                NumberAnimation {
                    duration: 130
                    easing.type: Easing.OutCubic
                }
            }
        }
    }
}
