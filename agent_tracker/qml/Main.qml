import QtQuick
import QtQuick.Window

Window {
    id: root
    required property QtObject tracker

    readonly property color accent: "#D97757"
    readonly property int rowHeight: 28

    width: list.count === 0 ? 48 : 280
    height: Math.max(1, list.count) * rowHeight + 16
    visible: true
    color: "transparent"
    flags: Qt.Window | Qt.FramelessWindowHint
    title: "Agent Tracker"

    Rectangle {
        anchors.fill: parent
        radius: 10
        color: "#d91e1e1e"

        ListView {
            id: list
            anchors.fill: parent
            anchors.margins: 8
            interactive: false
            model: root.tracker.rows

            delegate: Row {
                required property var modelData
                height: root.rowHeight
                spacing: 8

                // Placeholder Crab until the pixel-art Crab lands.
                Rectangle {
                    width: 16; height: 12
                    anchors.verticalCenter: parent.verticalCenter
                    color: root.accent
                    opacity: modelData.status === "Working" ? 1 : 0.5
                }
                Text {
                    width: 70
                    anchors.verticalCenter: parent.verticalCenter
                    text: modelData.folder
                    color: "white"
                    elide: Text.ElideRight
                }
                Text {
                    width: 100
                    anchors.verticalCenter: parent.verticalCenter
                    text: modelData.activity
                    color: "#aaaaaa"
                    elide: Text.ElideRight
                }
                Text {
                    anchors.verticalCenter: parent.verticalCenter
                    text: modelData.status
                    color: modelData.status === "Working" ? root.accent : "#aaaaaa"
                }
            }
        }

        // Placeholder sleeping Crab shown when no Sessions are open.
        Item {
            anchors.centerIn: parent
            width: 16; height: 12
            visible: list.count === 0

            Rectangle {
                anchors.fill: parent
                color: root.accent
                opacity: 0.4
            }
            Text {
                x: parent.width; y: -10
                text: "z"
                font.pixelSize: 10
                color: "#aaaaaa"
                SequentialAnimation on opacity {
                    loops: Animation.Infinite
                    NumberAnimation { from: 0.2; to: 1; duration: 1200 }
                    NumberAnimation { from: 1; to: 0.2; duration: 1200 }
                }
            }
        }
    }
}
