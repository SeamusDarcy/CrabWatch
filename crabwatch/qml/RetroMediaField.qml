import QtQuick

// The Retro Media bar (ADR-0002 "Pinned mode"): a sunken field like the Taskbar's tray, with the Player's
// title and artist, its volume as a segmented bar, and raised play/pause and next buttons.
// Clicks come from Main.qml's MouseArea, which asks buttonAt(); the wheel sets the volume.
Bevel {
    id: field
    required property QtObject media
    readonly property var now: media.now
    readonly property bool hasVolume: now.volume !== undefined && now.volume >= 0
    sunken: true
    height: info.height + 14
    // The height with a title, an artist and the volume bar, whatever the Player gives now.
    readonly property int fullHeight: 2 * title.height + volumeBar.height + 2 * info.spacing + 14

    WheelHandler {
        enabled: field.hasVolume
        onWheel: (event) => field.media.setVolume(field.now.volume + event.angleDelta.y / 120 * 0.05)
    }

    Crab {
        id: crab
        x: 9
        anchors.verticalCenter: parent.verticalCenter
        pixel: 2
        status: field.now.playing ? "Playing" : "Done"
        accessory: "headphones"
    }

    Column {
        id: info
        x: crab.x + crab.width + 10
        width: buttons.x - x - 10
        anchors.verticalCenter: parent.verticalCenter
        spacing: 1

        RetroText {
            id: title
            width: parent.width
            text: field.now.title || ""
        }
        RetroText {
            width: parent.width
            visible: text !== ""
            text: field.now.artist || ""
            color: Theme.secondaryText
        }
        // The volume: steel segments, 5px on and 2px off, in a sunken bar.
        Bevel {
            id: volumeBar
            visible: field.hasVolume
            width: Math.min(parent.width, 150)
            height: 9
            sunken: true

            Item {
                x: 3
                y: 3
                width: Math.floor((parent.width - 6) * (field.hasVolume ? field.now.volume : 0))
                height: 3
                clip: true

                Row {
                    spacing: 2
                    Repeater {
                        model: Math.max(0, Math.ceil(volumeBar.width / 7))
                        Rectangle { width: 5; height: 3; color: Theme.progressSegment }
                    }
                }
            }
        }
    }

    Row {
        id: buttons
        anchors.right: parent.right
        anchors.rightMargin: 9
        anchors.verticalCenter: parent.verticalCenter
        spacing: 3

        Repeater {
            model: [
                { action: "playPause", glyph: field.now.playing ? "pause" : "play", shown: true },
                { action: "next", glyph: "next", shown: !!field.now.canNext }
            ]
            Bevel {
                required property var modelData
                readonly property string action: modelData.action
                function press() { action === "playPause" ? field.media.playPause() : field.media.next() }
                visible: modelData.shown
                width: 26
                height: 22
                PixelGlyph {
                    anchors.centerIn: parent
                    name: parent.modelData.glyph
                }
            }
        }
    }

    // The button under (x, y), in this field's coordinates, or null.
    function buttonAt(x, y) {
        const p = buttons.mapFromItem(field, x, y)
        const button = buttons.childAt(p.x, p.y)
        return button && button.visible && button.action ? button : null
    }
}
