import QtQuick

// The Retro Media bar (ADR-0002): a sunken tray with the Player's crab, title and artist, the volume as
// steel segments, and raised play/pause and next buttons. The wheel sets the Player's volume.
// Clicks come from Main.qml's MouseArea, which sits above everything and asks buttonAt().
Bevel {
    id: tray
    required property QtObject media
    property var style: ({ mediaCrab: 4, lines: 2 })  // a Dock size style from Main.qml's dockStyles
    readonly property bool oneLine: style.lines === 1  // Small: the title only, no artist or volume
    readonly property var now: media.now
    readonly property bool hasVolume: now.volume !== undefined && now.volume >= 0
    sunken: true

    WheelHandler {
        enabled: tray.hasVolume
        onWheel: (event) => tray.media.setVolume(tray.now.volume + event.angleDelta.y / 120 * 0.05)
    }

    Crab {
        id: crab
        x: 11
        anchors.verticalCenter: parent.verticalCenter
        pixel: tray.style.mediaCrab
        status: tray.now.playing ? "Playing" : "Done"
        accessory: "headphones"
    }

    Column {
        x: crab.x + crab.width + 10
        width: buttons.x - x - 10
        anchors.verticalCenter: parent.verticalCenter
        spacing: 1

        Repeater {
            model: [{ text: tray.now.title || "", color: Theme.text }, { text: tray.oneLine ? "" : tray.now.artist || "", color: Theme.secondaryText }]
            Text {
                required property var modelData
                width: parent.width
                visible: text !== ""
                text: modelData.text
                textFormat: Text.PlainText
                color: modelData.color
                font.family: Theme.fontFamily
                font.pixelSize: Theme.fontSize
                renderType: Text.NativeRendering
                antialiasing: false
                elide: Text.ElideRight
            }
        }

        // The volume: 5px steel segments 2px apart, inside a sunken bar.
        Item { width: 1; height: 1; visible: volume.visible }
        Bevel {
            id: volume
            visible: tray.hasVolume && !tray.oneLine
            width: parent.width
            height: 9
            sunken: true

            Row {
                x: 3
                y: 3
                spacing: 2
                Repeater {
                    model: tray.hasVolume ? Math.max(0, Math.floor(((volume.width - 6) * tray.now.volume + 2) / 7)) : 0
                    Rectangle { width: 5; height: 3; color: Theme.progressSegment }
                }
            }
        }
    }

    Row {
        id: buttons
        x: parent.width - width - 10
        anchors.verticalCenter: parent.verticalCenter
        spacing: 3

        Repeater {
            model: [
                { action: "playPause", glyph: tray.now.playing ? "pause" : "play", shown: true },
                { action: "next", glyph: "next", shown: !!tray.now.canNext }
            ]
            Bevel {
                required property var modelData
                readonly property string action: modelData.action
                function press() { action === "playPause" ? tray.media.playPause() : tray.media.next() }
                visible: modelData.shown
                width: 26
                height: 22

                PixelGlyph {
                    anchors.centerIn: parent
                    name: parent.modelData.glyph
                    color: Theme.text
                }
            }
        }
    }

    // The button under (x, y), in this tray's coordinates, or null.
    function buttonAt(x, y) {
        const p = buttons.mapFromItem(tray, x, y)
        const button = buttons.childAt(p.x, p.y)
        return button && button.visible && button.action ? button : null
    }
}
