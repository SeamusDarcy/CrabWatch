pragma Singleton
import QtQuick

// The Tracker's look, matched to the terminal: Konsole's "Sweet" scheme with Claude Code's lavender accent.
QtObject {
    readonly property color accent: "#b1b9f9"
    readonly property color attention: "#f9dc5c"  // Sweet yellow
    readonly property color label: "#c3c7d1"  // Sweet foreground
    readonly property color secondaryLabel: "#828997"
    readonly property color tertiaryLabel: "#5c6370"
    readonly property color background: "#fa161925"  // Sweet background, nearly opaque
    readonly property color dockBackground: "#cc1a1e21"  // the Plasma panel's colour, Sweet-mars #1a1e21, at 80%
    readonly property color menuBackground: "#f5282c34"
    readonly property color hairline: "#26c3c7d1"
    readonly property color hover: "#14c3c7d1"
    readonly property int radius: 8

    function statusColor(status) {
        return status === "Working" ? accent : status === "Needs input" ? attention : secondaryLabel
    }
}
