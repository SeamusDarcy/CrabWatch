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
                spacing: 6

                Crab {
                    anchors.verticalCenter: parent.verticalCenter
                    status: modelData.status
                    accessory: modelData.accessory
                }
                Text {
                    width: 64
                    anchors.verticalCenter: parent.verticalCenter
                    text: modelData.folder
                    color: "white"
                    elide: Text.ElideRight
                }
                Text {
                    width: 86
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

        Crab {
            anchors.centerIn: parent
            visible: list.count === 0
            status: "Idle"
        }
    }
}
