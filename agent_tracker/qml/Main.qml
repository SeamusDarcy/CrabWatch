import QtQuick
import QtQuick.Controls
import QtQuick.Window

Window {
    id: root
    required property QtObject tracker
    required property QtObject pinner

    readonly property color accent: "#D97757"
    readonly property int rowHeight: 28
    readonly property int maxRows: 8
    readonly property bool compact: pinner.compact

    // Compact view: Crabs only, about 36px tall. Full view: 280px wide, scrolls after 8 Rows.
    width: rows.count === 0 ? 48 : compact ? crabs.width + 16 : 280
    height: rows.count === 0 ? 44 : compact ? 36 : Math.min(rows.count, maxRows) * rowHeight + 16
    visible: false  // shown from Python once the KWin rule is written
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

        ListView {
            id: list
            anchors.fill: parent
            anchors.margins: 8
            visible: !root.compact
            interactive: count > root.maxRows
            clip: true
            model: rows

            delegate: Row {
                id: row
                required property bool subagent
                required property string label
                required property string activity
                required property string status
                required property string accessory
                readonly property bool finished: subagent && status === "Done"
                height: root.rowHeight
                spacing: 6
                leftPadding: subagent ? 16 : 0

                // A finished Subagent fades out; the model drops it after about 5 seconds.
                NumberAnimation on opacity {
                    running: row.finished
                    from: 1; to: 0.2; duration: 4500
                }

                Crab {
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

        // Compact view: Subagent Crabs sit smaller right after their Main agent's Crab.
        Row {
            id: crabs
            x: 8
            anchors.verticalCenter: parent.verticalCenter
            visible: root.compact

            Repeater {
                model: rows
                delegate: Item {
                    id: slot
                    required property int index
                    required property bool subagent
                    required property string status
                    required property string accessory
                    readonly property bool finished: subagent && status === "Done"
                    readonly property int gap: index === 0 ? 0 : subagent ? 2 : 8
                    width: gap + crab.width
                    height: 26

                    NumberAnimation on opacity {
                        running: slot.finished
                        from: 1; to: 0.2; duration: 4500
                    }

                    Crab {
                        id: crab
                        x: slot.gap
                        anchors.bottom: parent.bottom
                        pixel: slot.subagent ? 1 : 2
                        status: slot.status
                        accessory: slot.accessory
                        celebrating: slot.finished
                    }
                }
            }
        }

        Crab {
            anchors.centerIn: parent
            visible: rows.count === 0
            status: "Idle"
        }

        TapHandler {
            onTapped: root.pinner.toggleView()
        }
        TapHandler {
            acceptedButtons: Qt.RightButton
            onTapped: menu.popup()
        }
    }

    Menu {
        id: menu
        popupType: Popup.Window  // a separate surface, so it isn't clipped to the small Tracker

        Menu {
            id: pinMenu
            title: "Pin to"
            popupType: Popup.Window

            Instantiator {
                model: root.pinner.screens
                delegate: Menu {
                    id: screenMenu
                    required property var modelData
                    title: modelData.label
                    popupType: Popup.Window

                    Repeater {
                        model: [["top-left", "Top left"], ["top-right", "Top right"],
                                ["bottom-left", "Bottom left"], ["bottom-right", "Bottom right"]]
                        MenuItem {
                            required property var modelData
                            text: modelData[1]
                            checkable: true
                            checked: root.pinner.screen === screenMenu.modelData.name
                                     && root.pinner.corner === modelData[0]
                            onTriggered: root.pinner.moveTo(screenMenu.modelData.name, modelData[0])
                        }
                    }
                }
                onObjectAdded: (index, object) => pinMenu.insertMenu(index, object)
                onObjectRemoved: (index, object) => pinMenu.removeMenu(object)
            }
        }
        MenuItem {
            text: root.compact ? "Full view" : "Compact view"
            onTriggered: root.pinner.toggleView()
        }
    }
}
