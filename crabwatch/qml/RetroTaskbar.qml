import QtQuick

// Dock mode in the Retro themes (ADR-0002 "Dock mode: the Taskbar"): a raised bar with the Start button,
// one task button per Agent in start order, and the Media bar in a sunken tray at the right.
// Clicks come from Main.qml's MouseArea, which asks for start, buttons and tray.
Bevel {
    id: bar
    required property ListModel rows
    required property QtObject media
    property bool mediaShown: false
    property var style: ({})  // a Dock size style from Main.qml's dockStyles

    readonly property alias start: start
    readonly property alias buttons: buttons
    readonly property alias tray: tray

    readonly property int inset: 6  // the bar's 2px bevel plus 4px padding, as in the mockup
    readonly property int innerHeight: height - 2 * inset
    // Task button widths, wide enough for a typical Activity, narrowed alike when they don't all fit.
    readonly property int mainWidth: style.task
    readonly property int subWidth: style.subTask
    readonly property bool oneLine: style.lines === 1  // Small: crab, name and status glyph only
    readonly property int subs: buttonCount(true)
    readonly property int natural: (rows.count - subs) * mainWidth + subs * subWidth + Math.max(0, rows.count - 1) * buttons.spacing
    readonly property int available: (mediaShown ? tray.x : width - inset) - buttons.x - 6
    readonly property real fit: natural > available ? Math.max(0, available) / natural : 1

    function buttonCount(subagent) {
        let n = 0
        for (let i = 0; i < rows.count; i++)
            if (rows.get(i).subagent === subagent)
                n++
        return n
    }

    Bevel {
        id: start
        x: bar.inset
        y: bar.inset
        width: startContent.width + 24
        height: bar.innerHeight

        Row {
            id: startContent
            x: 12
            anchors.verticalCenter: parent.verticalCenter
            spacing: 8

            Crab {
                anchors.verticalCenter: parent.verticalCenter
                pixel: 2
                status: "Done"
                accessory: "headphones"
            }
            Text {
                anchors.verticalCenter: parent.verticalCenter
                text: "Crabwatch"
                color: Theme.text
                font.family: Theme.fontFamily
                font.pixelSize: Theme.fontSize
                renderType: Text.NativeRendering
                antialiasing: false
            }
        }
    }

    Row {
        id: buttons
        x: start.x + start.width + 6
        y: bar.inset
        height: bar.innerHeight
        spacing: 5

        Repeater {
            model: bar.rows
            delegate: Bevel {
                id: button
                required property string key
                required property bool subagent
                required property string label
                required property string activity
                required property string status
                required property string accessory
                required property string alert
                required property int alertRepeat
                readonly property bool finished: subagent && status === "Done"
                property real hop: 0
                y: hop
                width: Math.floor((subagent ? bar.subWidth : bar.mainWidth) * bar.fit)
                height: parent.height
                // Pressed in and tinted, like the active window's button in Windows 98.
                sunken: status === "Needs input"
                color: sunken ? Theme.alertFace : Theme.face
                clip: true

                FadeOut on opacity { running: button.finished }

                Crab {
                    id: crab
                    x: 10
                    anchors.verticalCenter: parent.verticalCenter
                    pixel: button.subagent ? bar.style.subCrab : bar.style.crab
                    bounceHeight: 0  // the whole button bounces instead
                    status: button.status
                    accessory: button.accessory
                    alert: button.alert
                    alertRepeat: button.alertRepeat
                    celebrating: button.finished
                }
                Column {
                    x: crab.x + crab.width + 9
                    width: (bar.oneLine ? glyph.x - 8 : button.width - 10) - x
                    anchors.verticalCenter: parent.verticalCenter
                    spacing: 3

                    Text {
                        width: parent.width
                        text: button.label
                        textFormat: Text.PlainText
                        color: Theme.text
                        font.family: Theme.fontFamily
                        font.pixelSize: Theme.fontSize
                        renderType: Text.NativeRendering
                        antialiasing: false
                        elide: Text.ElideRight
                    }
                    Row {
                        visible: !bar.oneLine
                        spacing: 6
                        StatusChip { id: chip; status: button.status }
                        Text {
                            width: parent.parent.width - chip.width - parent.spacing
                            visible: !button.subagent && width > 0
                            anchors.verticalCenter: parent.verticalCenter
                            text: button.activity
                            textFormat: Text.PlainText
                            color: Theme.secondaryText
                            font.family: Theme.fontFamily
                            font.pixelSize: Theme.fontSize
                            renderType: Text.NativeRendering
                            antialiasing: false
                            elide: Text.ElideRight
                        }
                    }
                }

                PixelGlyph {
                    id: glyph
                    visible: bar.oneLine
                    x: button.width - width - 10
                    anchors.verticalCenter: parent.verticalCenter
                    name: button.status.toLowerCase().replace(" ", "-")
                    // Needs input has no chip fill here; the pressed-in, tinted button carries it.
                    color: button.status === "Working" ? Theme.workingText
                        : button.status === "Needs input" ? Theme.text : Theme.quietText
                }

                // A bounce up into the headroom on each Alert, timed like the Dark Dock's Cards.
                readonly property string alertBeat: alert === "inactive" ? "" : status + "/" + alertRepeat
                onAlertBeatChanged: if (alertBeat) bounce.restart()
                Component.onCompleted: if (alertBeat) bounce.restart()
                SequentialAnimation {
                    id: bounce
                    NumberAnimation { target: button; property: "hop"; to: -12; duration: 160; easing.type: Easing.OutQuad }
                    NumberAnimation { target: button; property: "hop"; to: 0; duration: 160; easing.type: Easing.InQuad }
                    NumberAnimation { target: button; property: "hop"; to: -6; duration: 110; easing.type: Easing.OutQuad }
                    NumberAnimation { target: button; property: "hop"; to: 0; duration: 110; easing.type: Easing.InQuad }
                }
            }
        }
    }

    RetroMediaTray {
        id: tray
        visible: bar.mediaShown
        x: bar.width - width - bar.inset
        y: bar.inset
        width: bar.style.media
        height: bar.innerHeight
        media: bar.media
        style: bar.style
    }
}
