import QtQuick

// A Retro status chip (ADR-0002 "Status chips and glyphs"): the Status's glyph and word in a 1px outlined box.
Rectangle {
    id: chip
    property string status  // "Working", "Needs input", "Done" or "Idle"

    readonly property color textColor: status === "Working" ? Theme.workingText
        : status === "Needs input" ? Theme.needsInputText : Theme.quietText

    implicitWidth: content.width + 12
    implicitHeight: 18
    radius: 3
    color: status === "Needs input" ? Theme.needsInputFill : "transparent"
    border.color: status === "Working" ? Theme.workingBorder
        : status === "Needs input" ? Theme.needsInputBorder : Theme.quietBorder

    Row {
        id: content
        x: 6
        anchors.verticalCenter: parent.verticalCenter
        spacing: 4

        PixelGlyph {
            anchors.verticalCenter: parent.verticalCenter
            name: chip.status.toLowerCase().replace(" ", "-")
            color: chip.textColor
        }
        Text {
            anchors.verticalCenter: parent.verticalCenter
            text: chip.status
            color: chip.textColor
            font.family: Theme.fontFamily
            font.pixelSize: Theme.fontSize
            renderType: Text.NativeRendering  // with antialiasing off, W95FA draws as hard pixels
            antialiasing: false
        }
    }
}
