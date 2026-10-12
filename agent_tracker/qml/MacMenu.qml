import QtQuick
import QtQuick.Controls

// A macOS-style context menu: rounded translucent panel, checkmarks on the left, accent highlight.
Menu {
    id: menu
    popupType: Popup.Window  // may reach outside the small Tracker window
    padding: 5
    implicitWidth: 200

    delegate: MacMenuItem {}

    background: Rectangle {
        radius: 8
        color: "#f22a2a2c"
        border.color: "#26ffffff"
        border.width: 1
    }
}
