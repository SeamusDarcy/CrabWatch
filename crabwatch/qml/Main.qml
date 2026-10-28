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
    readonly property bool dockMode: windowLayout.dockMode
    readonly property bool taskbar: Theme.retro && dockMode  // Retro draws the Dock as a Taskbar

    // The Media bar shows in the Full view and Dock mode while a Player qualifies.
    readonly property bool mediaShown: !!media.now.player && (dockMode || !compact)
    readonly property bool empty: rows.count === 0 && !mediaShown
    // Retro's Full view is its own window, RetroWindow.qml.
    readonly property bool retroFull: Theme.retro && !dockMode && !compact && !empty

    Binding { target: Theme; property: "name"; value: root.windowLayout.theme }
    Binding { target: Theme; property: "fontSource"; value: root.windowLayout.retroFont }
    Binding { target: Theme; property: "fontSize"; value: root.windowLayout.retroFontSize }

    // Compact view: Crabs only, about 36px tall. Full view: 336px wide, scrolls after 8 Rows.
    readonly property int pinnedWidth: empty ? 48 : compact ? crabs.width + 24 : retroFull ? retroWindow.implicitWidth : 336
    readonly property int pinnedHeight: empty ? 44 : compact ? (Theme.retro ? 42 : 36) : retroFull ? retroWindow.implicitHeight
        : Math.min(rows.count, maxRows) * rowHeight + (mediaShown ? mediaBar.height + 1 : Theme.radius / 2) + Theme.radius / 2
    // Pinned mode keeps one window size, enough for the Full view at its tallest, and draws the panel in the
    // Pin's corner of it. Switching views or Agents coming and going then never resizes the window, which KWin
    // would place a moment later and so make the panel jump. Clicks outside the panel pass through (the mask).
    readonly property int pinnedBoxWidth: Math.max(Theme.retro ? retroWindow.implicitWidth : 336, pinnedWidth)
    readonly property int pinnedBoxHeight: Math.max(Theme.retro ? retroWindow.maxHeight
        : maxRows * rowHeight + 31 + Theme.radius / 2, pinnedHeight)
    onPinnedWidthChanged: windowLayout.setPinnedSize(pinnedWidth, pinnedHeight)
    onPinnedHeightChanged: windowLayout.setPinnedSize(pinnedWidth, pinnedHeight)

    // Dock mode: Card, Crab, text and Media bar sizes for each Dock size, and the Taskbar's task button widths and lines.
    readonly property var dockStyles: ({
        small:  { card: 40, subCard: 30, crab: 2, subCrab: 1, title: 12, text: 11, radius: 10,
                  minWidth: 120, maxWidth: 280, media: 220, mediaHeight: 46, mediaCrab: 2, mediaTitle: 13, mediaGlyph: 14,
                  task: 170, subTask: 120, lines: 1 },
        medium: { card: 50, subCard: 40, crab: 3, subCrab: 2, title: 14, text: 12, radius: 12,
                  minWidth: 140, maxWidth: 320, media: 240, mediaHeight: 60, mediaCrab: 3, mediaTitle: 14, mediaGlyph: 16,
                  task: 270, subTask: 160, lines: 2 },
        large:  { card: 64, subCard: 50, crab: 4, subCrab: 3, title: 16, text: 14, radius: 14,
                  minWidth: 170, maxWidth: 380, media: 280, mediaHeight: 74, mediaCrab: 4, mediaTitle: 16, mediaGlyph: 18,
                  task: 290, subTask: 180, lines: 2 }
    })
    readonly property var dockStyle: dockStyles[windowLayout.dockSize] || dockStyles.medium

    // Dock mode: the Dock's width is set by its screen; the window adds headroom for a Card to bounce into.
    width: dockMode ? windowLayout.dockWidth : pinnedBoxWidth
    height: dockMode ? windowLayout.dockWindowHeight : pinnedBoxHeight
    visible: false  // shown from Python once the KWin rule is written
    color: "transparent"
    flags: Qt.Window | Qt.FramelessWindowHint
    title: "Crabwatch"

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
        syncRows()
        windowLayout.setPinnedSize(pinnedWidth, pinnedHeight)
    }
    Connections {
        target: root.tracker
        function onRowsChanged() { root.syncRows() }
    }

    // A dark translucent panel with a hairline edge and rounded corners. The Compact view is a pill.
    // The Dock sits at the bottom of its window, below the headroom.
    Rectangle {
        x: !root.dockMode && root.windowLayout.corner.endsWith("right") ? parent.width - width : 0
        y: root.dockMode || root.windowLayout.corner.startsWith("bottom") ? parent.height - height : 0
        width: root.dockMode ? parent.width : root.pinnedWidth
        height: root.dockMode ? root.windowLayout.dockHeight : root.pinnedHeight
        radius: root.dockMode ? 20 : root.compact ? height / 2 : Theme.radius
        border.color: Theme.hairline
        border.width: 1
        color: root.dockMode ? Theme.dockBackground : Theme.background

        // Right click opens the menu. A left click on a Media bar button runs it, in either mode.
        // Pinned mode: left click on a Row in the Full view acknowledges its Alert and jumps to its Session;
        // anywhere else it switches between the Compact view and the Full view.
        // Dock mode: left click on a Card or task button acknowledges its Alert and jumps to its Session;
        // on the Taskbar's Start button it opens the menu.
        // Above the views (z) so a scrolling view can't swallow clicks; wheel events still pass through.
        MouseArea {
            id: clickArea
            anchors.fill: parent
            z: 1
            acceptedButtons: Qt.LeftButton | Qt.RightButton
            onClicked: (mouse) => {
                if (mouse.button === Qt.RightButton) {
                    menu.popup()
                } else if (root.mediaButtonAt(mouse)) {
                    root.mediaButtonAt(mouse).press()
                } else if (root.titleButtonAt(mouse)) {
                    root.titleButtonAt(mouse).press()
                } else if (root.startButtonAt(mouse)) {
                    const p = retroTaskbar.start.mapToItem(menu.parent, 0, 0)
                    menu.popup(p.x, p.y - menu.implicitHeight)  // upward, like the Start menu
                } else if (root.dockMode) {
                    const card = root.cardAt(mouse)
                    if (card)
                        root.tracker.jumpTo(card.key)
                } else {
                    const view = root.retroFull ? retroWindow.list : list
                    const p = view.mapFromItem(clickArea, mouse.x, mouse.y)
                    const i = root.compact ? -1 : view.indexAt(p.x, p.y + view.contentY)
                    if (i >= 0)
                        root.tracker.jumpTo(rows.get(i).key)
                    else
                        root.windowLayout.toggleView()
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
            MacMenu {
                title: "Theme"

                Repeater {
                    model: [{ name: "dark", label: "Dark" }, { name: "retro", label: "Retro" }, { name: "retro-dark", label: "Retro Dark" }]
                    MacMenuItem {
                        required property var modelData
                        text: modelData.label
                        checkable: true
                        checked: root.windowLayout.theme === modelData.name
                        onTriggered: root.windowLayout.setTheme(modelData.name)
                    }
                }
            }
            MenuSeparator {
                // Retro: a sunken 2px line, mid over light.
                contentItem: Rectangle {
                    implicitHeight: Theme.retro ? 2 : 1
                    color: Theme.retro ? Theme.bevelLight : Theme.hairline
                    Rectangle { visible: Theme.retro; width: parent.width; height: 1; color: Theme.bevelMid }
                }
                topPadding: 4; bottomPadding: 4; leftPadding: 8; rightPadding: 8
            }
            MacMenuItem {
                text: "Dock mode"
                checkable: true
                checked: root.windowLayout.dockChosen
                onTriggered: root.windowLayout.toggleMode()
            }
            MacMenuItem {
                text: root.compact ? "Full view" : "Compact view"
                enabled: !root.dockMode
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
            MacMenu {
                title: "Dock size"
                enabled: root.dockMode

                Repeater {
                    model: [{ name: "small", label: "Small" }, { name: "medium", label: "Medium" }, { name: "large", label: "Large" }]
                    MacMenuItem {
                        required property var modelData
                        text: modelData.label
                        checkable: true
                        checked: root.windowLayout.dockSize === modelData.name
                        onTriggered: root.windowLayout.setDockSize(modelData.name)
                    }
                }
            }
            MacMenu {
                id: dockMenu
                title: "Dock on screen"
                enabled: root.windowLayout.dockScreens.length > 0

                Instantiator {
                    model: root.windowLayout.dockScreens
                    delegate: MacMenuItem {
                        required property var modelData
                        text: modelData.label
                        checkable: true
                        checked: root.windowLayout.dockChosen && root.windowLayout.dockScreen === modelData.name
                        onTriggered: root.windowLayout.dockTo(modelData.name)
                    }
                    onObjectAdded: (index, object) => dockMenu.insertItem(index, object)
                    onObjectRemoved: (index, object) => dockMenu.removeItem(object)
                }
            }
            MenuSeparator {
                // Retro: a sunken 2px line, mid over light.
                contentItem: Rectangle {
                    implicitHeight: Theme.retro ? 2 : 1
                    color: Theme.retro ? Theme.bevelLight : Theme.hairline
                    Rectangle { visible: Theme.retro; width: parent.width; height: 1; color: Theme.bevelMid }
                }
                topPadding: 4; bottomPadding: 4; leftPadding: 8; rightPadding: 8
            }
            MacMenuItem {
                text: "Quit"
                onTriggered: Qt.quit()
            }
        }

        ListView {
            id: list
            anchors.fill: parent
            anchors.margins: 1  // inside the panel's border
            // Clear of the rounded corners, so the Row highlight stays inside them.
            anchors.topMargin: Theme.radius / 2
            anchors.bottomMargin: root.mediaShown ? mediaBar.height + 1 : Theme.radius / 2
            visible: !root.dockMode && !root.compact && !root.retroFull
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
                    width: row.subagent ? 64 : 72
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
                    width: 118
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

        // Retro: the Compact view and the empty window are one raised box behind the Crabs.
        Bevel {
            anchors.fill: parent
            visible: Theme.retro && !root.dockMode && (root.compact || root.empty)
            radius: 6
        }

        // Compact view: Subagent Crabs sit smaller right after their Main agent's Crab.
        Row {
            id: crabs
            x: 12
            anchors.verticalCenter: parent.verticalCenter
            visible: !root.dockMode && root.compact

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

        // Dock mode: one Card per Agent, centred on the Dock. Subagent Cards sit smaller right after their Main agent's.
        // Cards share the space between the Media bar's area and its mirror on the left, so the centre never moves.
        Item {
            id: dock
            anchors.fill: parent
            visible: root.dockMode && !root.taskbar

            readonly property var style: root.dockStyle
            readonly property int mediaWidth: style.media
            readonly property int available: width - 2 * (mediaWidth + 16)
            readonly property int mains: root.sessionCount
            readonly property int subs: rows.count - mains
            readonly property int gaps: Math.max(0, mains - 1) * 16 + subs * 4
            readonly property real subShare: 0.75  // a Subagent Card's width against its Main agent's
            readonly property int minWidth: style.minWidth
            readonly property int maxWidth: style.maxWidth
            readonly property int mainCrabOnlyWidth: 16 * style.crab + 12
            readonly property int subCrabOnlyWidth: 16 * style.subCrab + 8
            // Cards with text while they fit at minWidth; past that Subagents go Crab-only first, then Main agents.
            readonly property real withText: (available - gaps) / (mains + subShare * subs)
            readonly property real subsCrabOnly: (available - gaps - subs * subCrabOnlyWidth) / Math.max(1, mains)
            readonly property bool subCrabOnly: withText < minWidth
            readonly property bool mainCrabOnly: subCrabOnly && subsCrabOnly < minWidth
            readonly property int mainWidth: mainCrabOnly ? mainCrabOnlyWidth
                : Math.min(maxWidth, Math.floor(subCrabOnly ? subsCrabOnly : withText))
            readonly property int subWidth: subCrabOnly ? subCrabOnlyWidth : Math.floor(mainWidth * subShare)

            // Clips Cards that still don't fit when all are Crab-only; reaches up into the headroom for the bounce.
            Item {
                readonly property int headroom: root.windowLayout.dockWindowHeight - root.windowLayout.dockHeight
                x: dock.mediaWidth + 16
                y: -headroom
                width: dock.available
                height: dock.height + headroom
                clip: true

            Row {
                id: dockCards
                x: Math.max(0, (parent.width - width) / 2)
                y: parent.headroom + (dock.height - height - 8) / 2  // the Status dots go in the 8px below
                height: dock.style.card

                Repeater {
                    model: rows
                    delegate: Item {
                        id: card
                        required property int index
                        required property string key
                        required property bool subagent
                        required property string label
                        required property string activity
                        required property string status
                        required property string accessory
                        required property string alert
                        required property int alertRepeat
                        readonly property bool finished: subagent && status === "Done"
                        readonly property bool crabOnly: subagent ? dock.subCrabOnly : dock.mainCrabOnly
                        readonly property int gap: index === 0 ? 0 : subagent ? 4 : 16
                        width: gap + tile.width
                        height: parent.height

                        FadeOut on opacity { running: card.finished }

                        Rectangle {
                            id: tile
                            property real hop: 0
                            x: card.gap
                            y: card.height - height + hop
                            width: card.subagent ? dock.subWidth : dock.mainWidth
                            height: card.subagent ? dock.style.subCard : dock.style.card
                            radius: dock.style.radius
                            color: tileHover.hovered ? "#17ffffff" : "#0dffffff"
                            border.color: card.alert === "inactive" ? Theme.hairline : Theme.accent
                            border.width: card.alert === "inactive" ? 1 : 1.5

                            HoverHandler { id: tileHover }

                            Crab {
                                id: dockCrab
                                x: card.crabOnly ? (tile.width - width) / 2 : 8
                                anchors.verticalCenter: parent.verticalCenter
                                pixel: card.subagent ? dock.style.subCrab : dock.style.crab
                                bounceHeight: 0  // the whole Card bounces instead
                                status: card.status
                                accessory: card.accessory
                                alert: card.alert
                                alertRepeat: card.alertRepeat
                                celebrating: card.finished
                            }
                            Column {
                                visible: !card.crabOnly
                                x: dockCrab.x + dockCrab.width + 8
                                width: tile.width - x - 10
                                anchors.verticalCenter: parent.verticalCenter
                                Text {
                                    width: parent.width
                                    visible: !card.subagent
                                    text: card.label
                                    textFormat: Text.PlainText
                                    color: Theme.label
                                    font.pixelSize: dock.style.title
                                    font.weight: Font.DemiBold
                                    elide: Text.ElideRight
                                }
                                Text {
                                    width: parent.width
                                    text: card.activity || (card.subagent ? card.label : card.status)
                                    textFormat: Text.PlainText
                                    color: card.subagent ? Theme.label : Theme.secondaryLabel
                                    font.pixelSize: dock.style.text
                                    elide: Text.ElideRight
                                }
                            }
                        }

                        // The Card's Status, as a dot beneath it.
                        Rectangle {
                            x: tile.x + (tile.width - width) / 2
                            y: card.height + 4
                            width: 4
                            height: 4
                            radius: 2
                            color: Theme.statusColor(card.status)
                        }

                        // A Mac-style bounce on each Alert, timed with the sound.
                        readonly property string alertBeat: alert === "inactive" ? "" : status + "/" + alertRepeat
                        onAlertBeatChanged: if (alertBeat) bounce.restart()
                        Component.onCompleted: if (alertBeat) bounce.restart()
                        SequentialAnimation {
                            id: bounce
                            NumberAnimation { target: tile; property: "hop"; to: -12; duration: 160; easing.type: Easing.OutQuad }
                            NumberAnimation { target: tile; property: "hop"; to: 0; duration: 160; easing.type: Easing.InQuad }
                            NumberAnimation { target: tile; property: "hop"; to: -6; duration: 110; easing.type: Easing.OutQuad }
                            NumberAnimation { target: tile; property: "hop"; to: 0; duration: 110; easing.type: Easing.InQuad }
                        }
                    }
                }
            }
            }

            Text {
                anchors.centerIn: parent
                visible: rows.count === 0
                text: "No agents"
                color: Theme.tertiaryLabel
                font.pixelSize: 13
            }

            // Sets the Media bar apart from the Cards, like the line before the Trash.
            Rectangle {
                visible: root.mediaShown
                x: dock.width - dock.mediaWidth - 8
                anchors.verticalCenter: parent.verticalCenter
                width: 1
                height: dock.style.card - 10
                color: Theme.hairline
            }
        }

        // Along the bottom in the Full view; at the right end of the Dock.
        MediaBar {
            id: mediaBar
            y: root.dockMode ? (parent.height - height) / 2 : parent.height - height - 1  // inside the panel's border
            x: root.dockMode ? parent.width - width - 4 : 1
            width: root.dockMode ? dock.mediaWidth : parent.width - 2
            visible: root.mediaShown && !root.retroFull && !root.taskbar
            media: root.media
            docked: root.dockMode
            dockStyle: root.dockStyle
        }

        RetroWindow {
            id: retroWindow
            anchors.fill: parent
            visible: root.retroFull
            rows: rows
            tracker: root.tracker
            windowLayout: root.windowLayout
            media: root.media
            sessionCount: root.sessionCount
            mediaShown: root.mediaShown
            maxRows: root.maxRows
        }

        RetroTaskbar {
            id: retroTaskbar
            anchors.fill: parent
            visible: root.taskbar
            rows: rows
            media: root.media
            mediaShown: root.mediaShown
            style: root.dockStyle
        }

        Crab {
            anchors.centerIn: parent
            visible: rows.count === 0 && !root.dockMode && !root.mediaShown
            pixel: 2
            status: "Idle"
        }
    }

    // The Media bar button under the pointer, or null.
    function mediaButtonAt(mouse) {
        if (!mediaShown)
            return null
        const bar = taskbar ? retroTaskbar.tray : retroFull ? retroWindow.mediaField : mediaBar
        const p = bar.mapFromItem(clickArea, mouse.x, mouse.y)
        return bar.buttonAt(p.x, p.y)
    }

    // Retro's title bar button under the pointer, or null.
    function titleButtonAt(mouse) {
        if (!retroFull)
            return null
        const p = retroWindow.mapFromItem(clickArea, mouse.x, mouse.y)
        return retroWindow.titleButtonAt(p.x, p.y)
    }

    // Whether the pointer is on the Taskbar's Start button.
    function startButtonAt(mouse) {
        const p = retroTaskbar.start.mapFromItem(clickArea, mouse.x, mouse.y)
        return taskbar && retroTaskbar.start.contains(p)
    }

    // The Card (or Taskbar task button) under the pointer in Dock mode, or null on the background.
    function cardAt(mouse) {
        const cards = taskbar ? retroTaskbar.buttons : dockCards
        const p = cards.mapFromItem(clickArea, mouse.x, mouse.y)
        return cards.childAt(p.x, p.y)
    }
}
