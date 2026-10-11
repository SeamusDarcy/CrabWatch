import QtQuick
import QtQuick.Controls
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

    // Rows are updated in place by key, so delegates (and their Crab animations) survive refreshes.
    ListModel { id: rows }

    function syncRows() {
        const fresh = root.tracker.rows
        for (let i = 0; i < fresh.length; i++) {
            let j = i
            while (j < rows.count && rows.get(j).key !== fresh[i].key)
                j++
            if (j === rows.count) {
                rows.insert(i, fresh[i])
                continue
            }
            if (j !== i)
                rows.move(j, i, 1)
            rows.set(i, fresh[i])
        }
        if (rows.count > fresh.length)
            rows.remove(fresh.length, rows.count - fresh.length)
    }

    Component.onCompleted: syncRows()
    Connections {
        target: root.tracker
        function onRowsChanged() { root.syncRows() }
    }

    Rectangle {
        anchors.fill: parent
        radius: 10
        color: "#d91e1e1e"

        // Left click on a Row acknowledges its Alert and jumps to its Session; right click opens the menu.
        MouseArea {
            anchors.fill: parent
            acceptedButtons: Qt.LeftButton | Qt.RightButton
            onClicked: (mouse) => {
                if (mouse.button === Qt.RightButton) {
                    menu.popup()
                    return
                }
                const i = list.indexAt(mouse.x - list.x, mouse.y - list.y + list.contentY)
                if (i >= 0)
                    root.tracker.jumpTo(rows.get(i).key)
            }
        }

        Menu {
            id: menu
            popupType: Popup.Window  // may reach outside the small Tracker window
            MenuItem {
                text: "Mute"
                checkable: true
                checked: root.tracker.muted
                onToggled: root.tracker.muted = checked
            }
        }

        ListView {
            id: list
            anchors.fill: parent
            anchors.margins: 8
            interactive: false
            model: rows

            delegate: Row {
                id: row
                required property bool subagent
                required property string label
                required property string activity
                required property string status
                required property string accessory
                required property string alert
                required property int alertRepeat
                readonly property bool finished: subagent && status === "Done"
                height: root.rowHeight
                spacing: 6
                leftPadding: subagent ? 16 : 0

                // A finished Subagent fades out; the model drops it after about 5 seconds.
                NumberAnimation on opacity {
                    running: row.finished
                    from: 1; to: 0.2; duration: 4500
                }

                // Changes on entering an alerting Status and on each repeat; the sound plays on the same change.
                readonly property string alertBeat: alert === "inactive" ? "" : status + "/" + alertRepeat
                onAlertBeatChanged: if (alertBeat) crab.bounce()
                Component.onCompleted: if (alertBeat) crab.bounce()

                Crab {
                    id: crab
                    anchors.verticalCenter: parent.verticalCenter
                    pixel: row.subagent ? 1 : 2
                    status: row.status
                    accessory: row.accessory
                    celebrating: row.finished
                }
                Text {
                    width: row.subagent ? 54 : 64
                    visible: text !== ""
                    anchors.verticalCenter: parent.verticalCenter
                    text: row.label
                    textFormat: Text.PlainText
                    color: "white"
                    elide: Text.ElideRight
                }
                Text {
                    width: 86
                    anchors.verticalCenter: parent.verticalCenter
                    text: row.activity
                    textFormat: Text.PlainText
                    color: "#aaaaaa"
                    elide: Text.ElideRight
                }
                Text {
                    anchors.verticalCenter: parent.verticalCenter
                    text: row.status
                    color: row.status === "Working" ? root.accent : "#aaaaaa"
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
