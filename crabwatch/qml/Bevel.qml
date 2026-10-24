import QtQuick

// A Retro bevel (ADR-0002 "Bevels"): a 2px outer edge and a 1px inner line, raised or sunken.
// Children sit on top; the face inside the bevel starts 3px in from each edge.
Item {
    property bool sunken: false
    property color color: Theme.face
    property real radius: 0

    // Stacked rectangles, each [inset top-left, inset bottom-right, colour]; later ones paint over earlier ones.
    // Insetting one side more than the other leaves a 1px line on that side, which draws the edges pixel-exact.
    readonly property var layers: sunken
        ? [[0, 0, Theme.bevelLight], [0, 1, Theme.bevelMid], [1, 1, Theme.bevelLight], [1, 2, Theme.bevelMid],
           [2, 2, Theme.bevelDark], [3, 2, color]]
        : [[0, 0, Theme.bevelDark], [0, 1, Theme.bevelLight], [1, 1, Theme.bevelDark], [1, 2, Theme.bevelLight],
           [2, 2, Theme.bevelMid], [2, 3, Theme.faceHighlight], [3, 3, color]]

    Repeater {
        model: parent.layers
        Rectangle {
            x: modelData[0]
            y: modelData[0]
            width: parent.width - modelData[0] - modelData[1]
            height: parent.height - modelData[0] - modelData[1]
            radius: Math.max(0, parent.radius - modelData[0])
            color: modelData[2]
        }
    }
}
