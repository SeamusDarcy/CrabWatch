import QtQuick

// A 5x7 Retro glyph (ADR-0002 "Status chips and glyphs") at 2 screen pixels per grid pixel: 10x14.
Grid {
    id: glyph
    property string name  // working, needs-input, done, idle, play, pause, next
    property color color: Theme.text

    readonly property var grids: ({
        "working": ["X....", "XX...", "XXX..", "XXXX.", "XXX..", "XX...", "X...."],
        "needs-input": [".XX..", ".XX..", ".XX..", ".XX..", ".....", ".XX..", ".XX.."],
        "done": [".....", "....X", "...XX", "X.XX.", "XXX..", ".X...", "....."],
        "idle": [".....", ".....", "XXXXX", "...X.", "..X..", ".X...", "XXXXX"],
        "play": ["X....", "XX...", "XXX..", "XXXX.", "XXX..", "XX...", "X...."],
        "pause": ["XX.XX", "XX.XX", "XX.XX", "XX.XX", "XX.XX", "XX.XX", "XX.XX"],
        "next": ["X..X.", "XX.X.", "XXXX.", "XXXXX", "XXXX.", "XX.X.", "X..X."],
    })
    readonly property string pixels: (grids[name] || []).join("")

    columns: 5
    Repeater {
        model: 35
        Rectangle {
            width: 2
            height: 2
            color: glyph.pixels[index] === "X" ? glyph.color : "transparent"
        }
    }
}
