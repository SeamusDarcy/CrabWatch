pragma Singleton
import QtQuick

// The Tracker's look: a dark macOS-style panel with Claude orange as the only accent.
QtObject {
    readonly property color accent: "#D97757"
    readonly property color label: "#f2f2f7"
    readonly property color secondaryLabel: "#99ebebf5"  // macOS secondaryLabel on dark
    readonly property color tertiaryLabel: "#4debebf5"
    readonly property color hairline: "#1fffffff"
    readonly property color hover: "#14ffffff"
    readonly property int radius: 12

    function statusColor(status) { return status === "Working" ? accent : secondaryLabel }
}
