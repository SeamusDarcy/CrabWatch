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
                id: row
                required property var modelData
                readonly property bool finished: modelData.subagent && modelData.status === "Done"
                height: root.rowHeight
                spacing: 8
                leftPadding: modelData.subagent ? 16 : 0

                // A finished Subagent fades out; the model drops it after about 5 seconds.
                NumberAnimation on opacity {
                    running: row.finished
                    from: 1; to: 0.2; duration: 4500
                }

                // Placeholder Crab until the pixel-art Crab lands; smaller for Subagents.
                Rectangle {
                    id: crab
                    width: row.modelData.subagent ? 10 : 16
                    height: row.modelData.subagent ? 8 : 12
                    anchors.verticalCenter: parent.verticalCenter
                    color: root.accent
                    opacity: modelData.status === "Working" || row.finished ? 1 : 0.5

                    // One-off celebration hop when a Subagent finishes.
                    SequentialAnimation on anchors.verticalCenterOffset {
                        running: row.finished
                        loops: 3
                        NumberAnimation { to: -5; duration: 150; easing.type: Easing.OutQuad }
                        NumberAnimation { to: 0; duration: 150; easing.type: Easing.InQuad }
                    }
                }
                Text {
                    width: row.modelData.subagent ? 54 : 70
                    visible: text !== ""
                    anchors.verticalCenter: parent.verticalCenter
                    text: modelData.label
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
