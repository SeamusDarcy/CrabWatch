import QtQuick

// The Retro pinned window in the Full view (ADR-0002 "Pinned mode"): a raised window with a steel title bar,
// each Agent in a sunken Row, the Media field, and a status bar. Main.qml owns the Rows and routes every
// click here through list, mediaField and titleButtonAt().
Bevel {
    id: frame
    required property ListModel rows
    required property QtObject tracker
    required property QtObject windowLayout
    required property QtObject media
    required property int sessionCount
    required property bool mediaShown
    required property int maxRows
    property alias list: list
    property alias mediaField: mediaField

    readonly property int rowHeight: 32
    readonly property int rowGap: 3
    readonly property int needsInputCount: tracker.rows.filter(r => r.status === "Needs input").length

    implicitWidth: 380
    implicitHeight: content.y + content.height + 2
    // The tallest the Full view gets: every Row shown and the Media field. Main.qml sizes the window to it.
    readonly property int maxHeight: content.y + maxRows * (rowHeight + rowGap) - rowGap + mediaField.fullHeight
        + 24 + 3 * content.spacing + content.bottomPadding + 2
    radius: 6

    // Title bar: inside the 2px frame, its top corners following the frame's.
    Rectangle {
        id: titleBar
        x: 2
        y: 2
        width: parent.width - 4
        height: 24
        topLeftRadius: 4
        topRightRadius: 4
        gradient: Gradient {
            GradientStop { position: 0; color: Theme.titleTop }
            GradientStop { position: 1; color: Theme.titleBottom }
        }
        Rectangle {
            anchors.bottom: parent.bottom
            width: parent.width
            height: 1
            color: Theme.titleLine
        }

        Crab {
            id: titleCrab
            x: 6
            anchors.verticalCenter: parent.verticalCenter
            pixel: 1
            status: "Done"
            accessory: "headphones"
        }
        RetroText {
            x: titleCrab.x + titleCrab.width + 6
            anchors.verticalCenter: parent.verticalCenter
            text: "Crabwatch"
            color: Theme.titleText
        }

        Row {
            id: titleButtons
            anchors.right: parent.right
            anchors.rightMargin: 4
            anchors.verticalCenter: parent.verticalCenter
            spacing: 6

            Repeater {
                // _ switches to the Compact view; × quits.
                model: [{ action: "compact", glyph: "_" }, { action: "quit", glyph: "×" }]
                Bevel {
                    required property var modelData
                    readonly property string action: modelData.action
                    function press() { action === "compact" ? frame.windowLayout.toggleView() : Qt.quit() }
                    width: 18
                    height: 16
                    radius: 3
                    RetroText {
                        anchors.centerIn: parent
                        text: parent.modelData.glyph
                    }
                }
            }
        }
    }

    Column {
        id: content
        x: 4
        y: titleBar.y + titleBar.height + 4
        width: parent.width - 8
        bottomPadding: 4
        spacing: 4

        ListView {
            id: list
            width: parent.width
            height: Math.min(count, frame.maxRows) * (frame.rowHeight + frame.rowGap) - frame.rowGap
            visible: count > 0
            spacing: frame.rowGap
            interactive: count > frame.maxRows
            clip: true
            model: frame.rows

            delegate: Item {
                id: row
                required property bool subagent
                required property string label
                required property string activity
                required property string status
                required property string accessory
                required property string alert
                required property int alertRepeat
                readonly property bool finished: subagent && status === "Done"
                width: ListView.view.width
                height: frame.rowHeight

                FadeOut on opacity { running: row.finished }

                // Subagent Rows are indented, with a smaller Crab.
                Bevel {
                    x: row.subagent ? 14 : 0
                    width: parent.width - x
                    height: parent.height
                    sunken: true
                    color: hover.hovered ? Theme.faceHighlight : Theme.face
                    HoverHandler { id: hover }

                    Crab {
                        id: crab
                        x: 8
                        anchors.verticalCenter: parent.verticalCenter
                        pixel: row.subagent ? 1 : 2
                        status: row.status
                        accessory: row.accessory
                        alert: row.alert
                        alertRepeat: row.alertRepeat
                        celebrating: row.finished
                    }
                    RetroText {
                        id: name
                        x: crab.x + crab.width + 8
                        width: 84
                        anchors.verticalCenter: parent.verticalCenter
                        text: row.label
                    }
                    RetroText {
                        x: name.x + name.width + 6
                        width: chip.x - x - 8
                        anchors.verticalCenter: parent.verticalCenter
                        text: row.activity.replace(/^running /, "")  // the column is too narrow for the verb
                        color: Theme.secondaryText
                    }
                    StatusChip {
                        id: chip
                        anchors.right: parent.right
                        anchors.rightMargin: 7
                        anchors.verticalCenter: parent.verticalCenter
                        status: row.status
                    }
                }
            }
        }

        RetroMediaField {
            id: mediaField
            width: parent.width
            visible: frame.mediaShown
            media: frame.media
        }

        // Status bar: "N agents", then "N needs input" in the remaining width.
        Row {
            width: parent.width
            spacing: 4

            Bevel {
                width: agents.implicitWidth + 16
                height: 24
                sunken: true
                RetroText {
                    id: agents
                    x: 9
                    anchors.verticalCenter: parent.verticalCenter
                    text: frame.sessionCount + (frame.sessionCount === 1 ? " agent" : " agents")
                }
            }
            Bevel {
                width: parent.width - x
                height: 24
                sunken: true
                Row {
                    x: 9
                    anchors.verticalCenter: parent.verticalCenter
                    spacing: 5
                    PixelGlyph {
                        anchors.verticalCenter: parent.verticalCenter
                        name: "needs-input"
                    }
                    RetroText {
                        anchors.verticalCenter: parent.verticalCenter
                        text: frame.needsInputCount + " needs input"
                    }
                }
            }
        }
    }

    // The title bar button under (x, y), in this window's coordinates, or null.
    function titleButtonAt(x, y) {
        const p = titleButtons.mapFromItem(frame, x, y)
        const button = titleButtons.childAt(p.x, p.y)
        return button && button.action ? button : null
    }
}
