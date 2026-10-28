pragma Singleton
import QtQuick

// The Tracker's look. Dark is matched to the terminal: Konsole's "Sweet" scheme with Claude Code's lavender accent.
// Retro and Retro Dark (ADR-0002) share the roles below the Dark ones; only their values differ.
QtObject {
    property string name: "dark"  // "dark", "retro" or "retro-dark"; Main.qml keeps it in step with the setting
    readonly property bool retro: name !== "dark"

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

    readonly property color face: pick("#d4d4d0", "#1d1f24")  // window, Rows, buttons
    readonly property color faceHighlight: pick("#e6e6e2", "#25282e")  // inner bevel line
    readonly property color bevelLight: pick("#f7f7f4", "#3b3f47")
    readonly property color bevelMid: pick("#a5a5a0", "#131418")
    readonly property color bevelDark: pick("#6e6e6a", "#050506")
    readonly property color text: pick("#1b1b1b", "#d6d7d9")
    readonly property color secondaryText: pick("#5d5d58", "#8d9098")  // Activity
    readonly property color titleTop: pick("#4d6a91", "#424968")  // title bar gradient
    readonly property color titleBottom: pick("#344b6b", "#2d3147")
    readonly property color titleLine: pick("#22334a", "#1a1e2d")
    readonly property color titleText: pick("#eef3fa", "#e3e6f5")
    readonly property color workingText: pick("#344b6b", "#9ca3cb")
    readonly property color workingBorder: pick("#7d93b2", "#52587c")
    readonly property color needsInputFill: pick("#41597d", "#454d6d")
    readonly property color needsInputText: pick("#eef3fa", "#ffffff")
    readonly property color needsInputBorder: pick("#22334a", "#22273a")
    readonly property color quietText: pick("#5d5d58", "#8d9098")  // Done and Idle chips
    readonly property color quietBorder: pick("#a5a5a0", "#3e4149")
    readonly property color alertFace: pick("#c9cfd8", "#2b2f3e")  // a Taskbar button that needs input
    readonly property color progressSegment: pick("#41597d", "#747dad")  // the Media bar's volume
    readonly property color menuHighlight: pick("#41597d", "#454d6d")
    // W95FA, or a font file of the user's own from the settings (Main.qml sets fontSource and fontSize).
    property string fontSource: ""
    property int fontSize: 16
    readonly property string fontFamily: retroFont.name
    readonly property FontLoader retroFont: FontLoader { source: fontSource || "../fonts/W95F.otf" }

    function pick(retroValue, retroDarkValue) {
        return name === "retro-dark" ? retroDarkValue : retroValue
    }

    function statusColor(status) {
        return status === "Working" ? accent : status === "Needs input" ? attention : secondaryLabel
    }
}
