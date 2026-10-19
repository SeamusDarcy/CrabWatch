import QtQuick
import QtQuick.Controls
import QtQuick.Window

Window {
    id: root
    required property QtObject tracker
    required property QtObject windowLayout
    required property QtObject media

    readonly property int rowHeight: 30
    readonly property int maxRows: 8
    readonly property bool compact: windowLayout.compact
    readonly property bool windowMode: windowLayout.windowMode
    readonly property bool fullScreen: visibility === Window.FullScreen

    // The Media bar shows in the Full view and Window mode while a Player qualifies.
    readonly property bool mediaShown: !!media.now.player && (windowMode || !compact)
    readonly property bool empty: rows.count === 0 && !mediaShown

    // Compact view: Crabs only, about 36px tall. Full view: 280px wide, scrolls after 8 Rows.
    readonly property int pinnedWidth: empty ? 48 : compact ? crabs.width + 24 : 280
    readonly property int pinnedHeight: empty ? 44 : compact ? 36
        : Math.min(rows.count, maxRows) * rowHeight + (mediaShown ? mediaBar.height + 1 : Theme.radius / 2) + Theme.radius / 2
    // Window mode: the user sizes the window, starting from the size it was last left at.
    // Minimum sizes are set here, not bound, so they change before the size does.
    function applyMode() {
        if (windowMode) {
            minimumWidth = 340
            minimumHeight = 240
            width = windowLayout.windowWidth
            height = windowLayout.windowHeight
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
    property int sessionCount: 0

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
        sessionCount = fresh.filter(r => !r.subagent).length
    }

    Component.onCompleted: {
        applyMode()
        syncRows()
    }
    Connections {
        target: root.tracker
        function onRowsChanged() { root.syncRows() }
    }

    // A dark translucent panel with a hairline edge and rounded corners. The Compact view is a pill.
    Rectangle {
        anchors.fill: parent
        radius: root.fullScreen ? 0 : !root.windowMode && root.compact ? height / 2 : Theme.radius
        border.color: Theme.hairline
        border.width: 1
        color: Theme.background

        // Right click opens the menu. A left click on a Media bar button runs it, in either mode.
        // Pinned mode: left click on a Row in the Full view acknowledges its Alert and jumps to its Session;
        // anywhere else it switches between the Compact view and the Full view.
        // Window mode: click a Card to jump, drag to move the window, double-click the background for full screen.
        // Above the views (z) so a scrolling view can't swallow clicks; wheel events still pass through.
        MouseArea {
            anchors.fill: parent
            z: 1
            acceptedButtons: Qt.LeftButton | Qt.RightButton
            onClicked: (mouse) => {
                if (mouse.button === Qt.RightButton) {
                    menu.popup()
                } else if (root.mediaButtonAt(mouse)) {
                    root.mediaButtonAt(mouse).press()
                } else if (root.windowMode) {
                    const card = root.cardAt(mouse)
                    if (card)
                        root.tracker.jumpTo(card.key)
                } else {
                    const i = root.compact ? -1 : list.indexAt(mouse.x - list.x, mouse.y - list.y + list.contentY)
                    if (i >= 0)
                        root.tracker.jumpTo(rows.get(i).key)
                    else
                        root.windowLayout.toggleView()
                }
            }
            onDoubleClicked: (mouse) => {
                if (root.windowMode && mouse.button === Qt.LeftButton && !root.cardAt(mouse) && !root.mediaButtonAt(mouse))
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

        MacMenu {
            id: menu
            MacMenuItem {
                text: "Mute"
                checkable: true
                checked: root.tracker.muted
                onToggled: root.tracker.muted = checked
            }
            MacMenuItem {
                text: "Media bar"
                checkable: true
                checked: root.media.enabled
                onToggled: root.media.enabled = checked
            }
            MenuSeparator {
                contentItem: Rectangle { implicitHeight: 1; color: Theme.hairline }
                topPadding: 4; bottomPadding: 4; leftPadding: 8; rightPadding: 8
            }
            MacMenuItem {
                text: root.windowMode ? "Pinned mode" : "Window mode"
                onTriggered: root.windowLayout.toggleMode()
            }
            MacMenuItem {
                text: root.compact ? "Full view" : "Compact view"
                enabled: !root.windowMode
                onTriggered: root.windowLayout.toggleView()
            }
            MacMenu {
                id: pinMenu
                title: "Pin to"

                Instantiator {
                    model: root.windowLayout.screens
                    delegate: MacMenu {
                        id: screenMenu
                        required property var modelData
                        title: modelData.label

                        Repeater {
                            model: root.windowLayout.corners
                            MacMenuItem {
                                required property var modelData
                                text: modelData.label
                                checkable: true
                                checked: root.windowLayout.screen === screenMenu.modelData.name
                                         && root.windowLayout.corner === modelData.name
                                onTriggered: root.windowLayout.moveTo(screenMenu.modelData.name, modelData.name)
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
            anchors.margins: 1  // inside the panel's border
            // Clear of the rounded corners, so the Row highlight stays inside them.
            anchors.topMargin: Theme.radius / 2
            anchors.bottomMargin: root.mediaShown ? mediaBar.height + 1 : Theme.radius / 2
            visible: !root.windowMode && !root.compact
            interactive: count > root.maxRows
            clip: true
            model: rows

            delegate: Item {
                id: row
                required property int index
                required property bool subagent
                required property string label
                required property string activity
                required property string status
                required property string accessory
                required property string alert
                required property int alertRepeat
                readonly property bool finished: subagent && status === "Done"
                width: ListView.view.width
                height: root.rowHeight

                FadeOut on opacity { running: row.finished }

                Rectangle {
                    anchors.fill: parent
                    color: hover.hovered ? Theme.hover : "transparent"
                    HoverHandler { id: hover }
                }
                Rectangle {
                    anchors.bottom: parent.bottom
                    width: parent.width
                    height: 1
                    visible: row.index < row.ListView.view.count - 1
                    color: Theme.hairline
                }

                Row {
                    anchors.verticalCenter: parent.verticalCenter
                    leftPadding: row.subagent ? 26 : 10
                    spacing: 7

                Crab {
                    anchors.verticalCenter: parent.verticalCenter
                    pixel: row.subagent ? 1 : 2
                    status: row.status
                    accessory: row.accessory
                    alert: row.alert
                    alertRepeat: row.alertRepeat
                    celebrating: row.finished
                }
                Text {
                    width: row.subagent ? 56 : 64
                    visible: text !== ""
                    anchors.verticalCenter: parent.verticalCenter
                    text: row.label
                    textFormat: Text.PlainText
                    color: Theme.label
                    font.pixelSize: 13
                    font.weight: Font.Medium
                    elide: Text.ElideRight
                }
                Text {
                    width: 76
                    anchors.verticalCenter: parent.verticalCenter
                    text: row.activity.replace(/^running /, "")  // the column is too narrow for the verb
                    textFormat: Text.PlainText
                    color: Theme.secondaryLabel
                    font.pixelSize: 12
                    elide: Text.ElideRight
                }
                Text {
                    anchors.verticalCenter: parent.verticalCenter
                    text: row.status
                    color: Theme.statusColor(row.status)
                    font.pixelSize: 11
                    font.weight: Font.Medium
                }
                }
            }
        }

        // Compact view: Subagent Crabs sit smaller right after their Main agent's Crab.
        Row {
            id: crabs
            x: 12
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

                    FadeOut on opacity { running: slot.finished }

                    Crab {
                        id: crab
                        x: slot.gap
                        anchors.bottom: parent.bottom
                        pixel: slot.subagent ? 1 : 2
                        status: slot.status
                        accessory: slot.accessory
                        alert: slot.alert
                        alertRepeat: slot.alertRepeat
                        celebrating: slot.finished
                    }
                }
            }
        }

        // Window mode: one Card per Session. A Card is its Main agent's Row; it lists its own Subagent Rows.
        // Cards stretch to fill the width, up to maxCardWidth, and the grid sits centred in the window.
        Flickable {
            id: cards
            readonly property int minCardWidth: 320
            readonly property int maxCardWidth: 560
            readonly property int columns: Math.max(1, Math.min(root.sessionCount,
                Math.floor((width + flow.spacing) / (minCardWidth + flow.spacing))))
            readonly property int cardWidth: Math.min(maxCardWidth,
                Math.floor((width - (columns - 1) * flow.spacing) / columns))
            anchors.fill: parent
            anchors.margins: 20
            anchors.bottomMargin: 20 + (root.mediaShown ? mediaBar.height : 0)
            visible: root.windowMode
            contentHeight: flow.height
            clip: true

            Flow {
                id: flow
                width: cards.columns * cards.cardWidth + (cards.columns - 1) * spacing
                x: (cards.width - width) / 2
                y: Math.max(0, (cards.height - height) / 2)
                spacing: 20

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
                        required property string recentText
                        visible: !subagent
                        width: cards.cardWidth
                        height: body.height + 32
                        radius: 10
                        color: cardHover.hovered ? "#17ffffff" : "#0dffffff"
                        border.color: alert === "inactive" ? Theme.hairline : Theme.accent
                        border.width: alert === "inactive" ? 1 : 1.5

                        HoverHandler { id: cardHover }

                        Column {
                            id: body
                            x: 16; y: 16
                            width: parent.width - 32
                            spacing: 10

                            Row {
                                spacing: 12
                                Crab {
                                    id: crab
                                    pixel: 5
                                    bounceHeight: 6
                                    status: card.status
                                    accessory: card.accessory
                                    alert: card.alert
                                    alertRepeat: card.alertRepeat
                                }
                                Column {
                                    anchors.verticalCenter: parent.verticalCenter
                                    width: body.width - crab.width - 12
                                    spacing: 2
                                    Text {
                                        width: parent.width
                                        text: card.label
                                        textFormat: Text.PlainText
                                        color: Theme.label
                                        font.pixelSize: 15
                                        font.weight: Font.DemiBold
                                        elide: Text.ElideRight
                                    }
                                    Text {
                                        width: parent.width
                                        visible: text !== ""
                                        text: card.activity
                                        textFormat: Text.PlainText
                                        color: Theme.secondaryLabel
                                        font.pixelSize: 13
                                        elide: Text.ElideRight
                                    }
                                    Text {
                                        text: card.status + " · " + card.since
                                        color: Theme.statusColor(card.status)
                                        font.pixelSize: 12
                                        font.weight: Font.Medium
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

                                    FadeOut on opacity { running: sub.visible && sub.finished }

                                    Crab {
                                        id: subCrab
                                        anchors.verticalCenter: parent.verticalCenter
                                        pixel: 3
                                        bounceHeight: 6
                                        status: sub.status
                                        accessory: sub.accessory
                                        alert: sub.alert
                                        alertRepeat: sub.alertRepeat
                                        celebrating: sub.finished
                                    }
                                    Column {
                                        anchors.verticalCenter: parent.verticalCenter
                                        width: body.width - 16 - subCrab.width - 8
                                        Text {
                                            width: parent.width
                                            text: [sub.label, sub.activity].filter(t => t !== "").join(" · ")
                                            textFormat: Text.PlainText
                                            color: Theme.label
                                            font.pixelSize: 13
                                            elide: Text.ElideRight
                                        }
                                        Text {
                                            text: sub.status + " · " + sub.since
                                            color: Theme.statusColor(sub.status)
                                            font.pixelSize: 11
                                        }
                                    }
                                }
                            }

                            Text {
                                width: parent.width
                                visible: text !== ""
                                text: card.recentText
                                textFormat: Text.PlainText
                                color: Theme.tertiaryLabel
                                font.pixelSize: 11
                                elide: Text.ElideRight
                            }
                        }
                    }
                }
            }
        }

        MediaBar {
            id: mediaBar
            anchors.bottom: parent.bottom
            anchors.bottomMargin: 1  // inside the panel's border
            x: 1
            width: parent.width - 2
            visible: root.mediaShown
            media: root.media
            large: root.windowMode
        }

        Crab {
            anchors.centerIn: parent
            visible: rows.count === 0 && (root.windowMode || !root.mediaShown)
            pixel: root.windowMode ? 5 : 2
            status: "Idle"
        }
    }

    // The Media bar button under the pointer, or null.
    function mediaButtonAt(mouse) {
        if (!mediaShown)
            return null
        const p = mediaBar.mapFromItem(null, mouse.x, mouse.y)
        return mediaBar.buttonAt(p.x, p.y)
    }

    // The Card under the pointer in Window mode, or null on the background.
    function cardAt(mouse) {
        const p = flow.mapFromItem(null, mouse.x, mouse.y)
        const card = flow.childAt(p.x, p.y)
        return card && card.visible ? card : null
    }
}
