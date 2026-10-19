import QtQuick

// The Media bar: the Player now playing, with play/pause and next. The wheel sets the Player's volume.
// Clicks come from Main.qml's MouseArea, which sits above everything and asks buttonAt().
Item {
    id: bar
    required property QtObject media
    property bool docked: false  // at the right end of the Dock: larger, no top line
    readonly property var now: media.now
    readonly property bool hasVolume: now.volume !== undefined && now.volume >= 0
    height: docked ? 56 : 30

    Rectangle {
        visible: !bar.docked
        width: parent.width
        height: 1
        color: Theme.hairline
    }

    WheelHandler {
        enabled: bar.hasVolume
        onWheel: (event) => bar.media.setVolume(bar.now.volume + event.angleDelta.y / 120 * 0.05)
    }

    Row {
        id: content
        x: bar.docked ? 8 : 10
        anchors.verticalCenter: parent.verticalCenter
        spacing: bar.docked ? 12 : 7

        Crab {
            anchors.verticalCenter: parent.verticalCenter
            pixel: bar.docked ? 3 : 2
            status: bar.now.playing ? "Playing" : "Done"
            accessory: "headphones"
        }
        Column {
            anchors.verticalCenter: parent.verticalCenter
            width: bar.width - content.x - buttons.width - (bar.docked ? 6 : 10) - 2 * content.spacing - (bar.docked ? 48 : 32)
            Text {
                width: parent.width
                text: bar.docked || !bar.now.artist ? bar.now.title || "" : bar.now.title + " · " + bar.now.artist
                textFormat: Text.PlainText
                color: Theme.label
                font.pixelSize: bar.docked ? 14 : 12
                font.weight: Font.Medium
                elide: Text.ElideRight
            }
            Text {
                width: parent.width
                visible: bar.docked && text !== ""
                text: bar.now.artist || ""
                textFormat: Text.PlainText
                color: Theme.secondaryLabel
                font.pixelSize: 12
                elide: Text.ElideRight
            }
        }
    }

    Row {
        id: buttons
        anchors.right: parent.right
        anchors.rightMargin: bar.docked ? 6 : 4
        anchors.verticalCenter: parent.verticalCenter

        Repeater {
            model: [
                { action: "playPause", glyph: bar.now.playing ? "" : "", shown: true },
                { action: "next", glyph: "", shown: !!bar.now.canNext }
            ]
            Rectangle {
                required property var modelData
                readonly property string action: modelData.action
                function press() { action === "playPause" ? bar.media.playPause() : bar.media.next() }
                visible: modelData.shown
                width: bar.docked ? 30 : 26
                height: width
                color: buttonHover.hovered ? Theme.hover : "transparent"
                HoverHandler { id: buttonHover }
                Text {
                    anchors.centerIn: parent
                    text: parent.modelData.glyph
                    color: Theme.label
                    font.pixelSize: bar.docked ? 16 : 12
                }
            }
        }
    }

    // The Player's volume as a thin line along the bottom edge.
    Rectangle {
        anchors.bottom: parent.bottom
        x: Theme.radius  // clear of the panel's rounded corners
        visible: bar.hasVolume
        width: (parent.width - 2 * Theme.radius) * (bar.hasVolume ? bar.now.volume : 0)
        height: 2
        color: Theme.accent
        opacity: 0.6
    }

    // The button under (x, y), in this bar's coordinates, or null.
    function buttonAt(x, y) {
        const p = buttons.mapFromItem(bar, x, y)
        const button = buttons.childAt(p.x, p.y)
        return button && button.visible && button.action ? button : null
    }
}
