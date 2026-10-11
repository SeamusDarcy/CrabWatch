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
    readonly property bool windowMode: pinner.windowMode
    readonly property bool fullScreen: visibility === Window.FullScreen

    // Compact view: Crabs only, about 36px tall. Full view: 280px wide, scrolls after 8 Rows.
    readonly property int pinnedWidth: rows.count === 0 ? 48 : compact ? crabs.width + 16 : 280
    readonly property int pinnedHeight: rows.count === 0 ? 44 : compact ? 36 : Math.min(rows.count, maxRows) * rowHeight + 16
    // Window mode: the user sizes the window, starting from the size it was last left at.
    // Minimum sizes are set here, not bound, so they change before the size does.
    function applyMode() {
        if (windowMode) {
            minimumWidth = 340
            minimumHeight = 240
            width = pinner.windowWidth
            height = pinner.windowHeight
        } else {
            if (fullScreen)
                showNormal()
            minimumWidth = 0
            minimumHeight = 0
            width = Qt.binding(() => pinnedWidth)
            height = Qt.binding(() => pinnedHeight)
        }
    }
    onWindowModeChanged: applyMode()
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

    Component.onCompleted: {
        applyMode()
        syncRows()
    }
    Connections {
        target: root.tracker
        function onRowsChanged() { root.syncRows() }
    }

    Rectangle {
        anchors.fill: parent
        radius: root.fullScreen ? 0 : 10
        color: "#d91e1e1e"

        // Right click opens the menu. Pinned mode: left click on a Row in the Full view acknowledges its
        // Alert and jumps to its Session; anywhere else it switches between the Compact view and the Full view.
        // Window mode: click a Card to jump, drag to move the window, double-click the background for full screen.
        // Above the views (z) so a scrolling view can't swallow clicks; wheel events still pass through.
        MouseArea {
            anchors.fill: parent
            z: 1
            acceptedButtons: Qt.LeftButton | Qt.RightButton
            onClicked: (mouse) => {
                if (mouse.button === Qt.RightButton) {
                    menu.popup()
                } else if (root.windowMode) {
                    const card = root.cardAt(mouse)
                    if (card)
                        root.tracker.jumpTo(card.key)
                } else {
                    const i = root.compact ? -1 : list.indexAt(mouse.x - list.x, mouse.y - list.y + list.contentY)
                    if (i >= 0)
                        root.tracker.jumpTo(rows.get(i).key)
                    else
                        root.pinner.toggleView()
                }
            }
            onDoubleClicked: (mouse) => {
                if (root.windowMode && mouse.button === Qt.LeftButton && !root.cardAt(mouse))
                    root.fullScreen ? root.showNormal() : root.showFullScreen()
            }
            // Takes over from the MouseArea once the pointer passes the drag threshold, so a drag is no click.
            DragHandler {
                target: null
                enabled: root.windowMode
                onActiveChanged: if (active) root.startSystemMove()
            }
        }

        // Window mode: resize by the edges and corners. Corners come last so they sit on top.
        Item {
            anchors.fill: parent
            z: 2
            visible: root.windowMode && !root.fullScreen
            Repeater {
                model: [Qt.LeftEdge, Qt.RightEdge, Qt.TopEdge, Qt.BottomEdge,
                        Qt.TopEdge | Qt.LeftEdge, Qt.TopEdge | Qt.RightEdge,
                        Qt.BottomEdge | Qt.LeftEdge, Qt.BottomEdge | Qt.RightEdge]
                Item {
                    id: grip
                    required property int modelData
                    readonly property bool atLeft: modelData & Qt.LeftEdge
                    readonly property bool atRight: modelData & Qt.RightEdge
                    readonly property bool atTop: modelData & Qt.TopEdge
                    readonly property bool atBottom: modelData & Qt.BottomEdge
                    x: atRight ? parent.width - 6 : 0
                    y: atBottom ? parent.height - 6 : 0
                    width: atLeft || atRight ? 6 : parent.width
                    height: atTop || atBottom ? 6 : parent.height
                    HoverHandler {
                        cursorShape: !(grip.atTop || grip.atBottom) ? Qt.SizeHorCursor
                                   : !(grip.atLeft || grip.atRight) ? Qt.SizeVerCursor
                                   : grip.atTop === grip.atLeft ? Qt.SizeFDiagCursor : Qt.SizeBDiagCursor
                    }
                    DragHandler {
                        target: null
                        onActiveChanged: if (active) root.startSystemResize(grip.modelData)
                    }
                }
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
            MenuItem {
                text: root.windowMode ? "Pinned mode" : "Window mode"
                onTriggered: root.pinner.toggleMode()
            }
            MenuItem {
                text: root.compact ? "Full view" : "Compact view"
                enabled: !root.windowMode
                onTriggered: root.pinner.toggleView()
            }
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
        }

        ListView {
            id: list
            anchors.fill: parent
            anchors.margins: 8
            visible: !root.windowMode && !root.compact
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

        // Compact view: Subagent Crabs sit smaller right after their Main agent's Crab.
        Row {
            id: crabs
            x: 8
            anchors.verticalCenter: parent.verticalCenter
            visible: !root.windowMode && root.compact

            Repeater {
                model: rows
                delegate: Item {
                    id: slot
                    required property int index
                    required property bool subagent
                    required property string status
                    required property string accessory
                    required property string alert
                    required property int alertRepeat
                    readonly property bool finished: subagent && status === "Done"
                    readonly property int gap: index === 0 ? 0 : subagent ? 2 : 8
                    width: gap + crab.width
                    height: 26

                    NumberAnimation on opacity {
                        running: slot.finished
                        from: 1; to: 0.2; duration: 4500
                    }

                    // Same Alert beat as the Full view's Rows.
                    readonly property string alertBeat: alert === "inactive" ? "" : status + "/" + alertRepeat
                    onAlertBeatChanged: if (alertBeat) crab.bounce()
                    Component.onCompleted: if (alertBeat) crab.bounce()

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

        // Window mode: one Card per Session. A Card is its Main agent's Row; it lists its own Subagent Rows.
        Flickable {
            id: cards
            anchors.fill: parent
            anchors.margins: 16
            visible: root.windowMode
            contentHeight: flow.height
            clip: true

            Flow {
                id: flow
                width: cards.width
                spacing: 12

                Repeater {
                    model: rows
                    delegate: Rectangle {
                        id: card
                        required property string key
                        required property string session
                        required property bool subagent
                        required property string label
                        required property string activity
                        required property string status
                        required property string accessory
                        required property string alert
                        required property int alertRepeat
                        required property string since
                        required property string recent
                        visible: !subagent
                        width: 320
                        height: body.height + 24
                        radius: 8
                        color: "#14ffffff"
                        border.color: alert === "inactive" ? "transparent" : root.accent
                        border.width: 2

                        readonly property string alertBeat: alert === "inactive" ? "" : status + "/" + alertRepeat
                        onAlertBeatChanged: if (alertBeat) crab.bounce()
                        Component.onCompleted: if (alertBeat) crab.bounce()

                        Column {
                            id: body
                            x: 12; y: 12
                            width: parent.width - 24
                            spacing: 8

                            Row {
                                spacing: 12
                                Crab {
                                    id: crab
                                    pixel: 5
                                    bounceHeight: 6
                                    status: card.status
                                    accessory: card.accessory
                                }
                                Column {
                                    anchors.verticalCenter: parent.verticalCenter
                                    width: body.width - crab.width - 12
                                    spacing: 2
                                    Text {
                                        width: parent.width
                                        text: card.label
                                        textFormat: Text.PlainText
                                        color: "white"
                                        font.pixelSize: 17
                                        font.bold: true
                                        elide: Text.ElideRight
                                    }
                                    Text {
                                        width: parent.width
                                        visible: text !== ""
                                        text: card.activity
                                        textFormat: Text.PlainText
                                        color: "#cccccc"
                                        elide: Text.ElideRight
                                    }
                                    Text {
                                        text: card.status + " · " + card.since
                                        color: card.status === "Working" ? root.accent : "#aaaaaa"
                                    }
                                }
                            }

                            // This Session's Subagents: every Row is here, only the matching ones show.
                            Repeater {
                                model: rows
                                delegate: Row {
                                    id: sub
                                    required property string session
                                    required property bool subagent
                                    required property string label
                                    required property string activity
                                    required property string status
                                    required property string accessory
                                    required property string alert
                                    required property int alertRepeat
                                    required property string since
                                    readonly property bool finished: status === "Done"
                                    visible: subagent && session === card.session
                                    leftPadding: 16
                                    spacing: 8

                                    NumberAnimation on opacity {
                                        running: sub.visible && sub.finished
                                        from: 1; to: 0.2; duration: 4500
                                    }

                                    readonly property string alertBeat: alert === "inactive" ? "" : status + "/" + alertRepeat
                                    onAlertBeatChanged: if (alertBeat) subCrab.bounce()

                                    Crab {
                                        id: subCrab
                                        anchors.verticalCenter: parent.verticalCenter
                                        pixel: 3
                                        bounceHeight: 6
                                        status: sub.status
                                        accessory: sub.accessory
                                        celebrating: sub.finished
                                    }
                                    Column {
                                        anchors.verticalCenter: parent.verticalCenter
                                        width: body.width - 16 - subCrab.width - 8
                                        Text {
                                            width: parent.width
                                            text: [sub.label, sub.activity].filter(t => t !== "").join(" · ")
                                            textFormat: Text.PlainText
                                            color: "white"
                                            elide: Text.ElideRight
                                        }
                                        Text {
                                            text: sub.status + " · " + sub.since
                                            color: sub.status === "Working" ? root.accent : "#aaaaaa"
                                            font.pixelSize: 11
                                        }
                                    }
                                }
                            }

                            Text {
                                width: parent.width
                                visible: text !== ""
                                text: card.recent
                                textFormat: Text.PlainText
                                color: "#888888"
                                font.pixelSize: 11
                                elide: Text.ElideRight
                            }
                        }
                    }
                }
            }
        }

        Crab {
            anchors.centerIn: parent
            visible: rows.count === 0
            pixel: root.windowMode ? 5 : 2
            status: "Idle"
        }
    }

    // The Card under the pointer in Window mode, or null on the background.
    function cardAt(mouse) {
        const p = flow.mapFromItem(null, mouse.x, mouse.y)
        const card = flow.childAt(p.x, p.y)
        return card && card.visible ? card : null
    }
}
