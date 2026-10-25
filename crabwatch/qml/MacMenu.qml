import QtQuick
import QtQuick.Controls

// The context menu: a rounded translucent panel, checkmarks on the left, accent highlight.
// In Retro: a raised box with square corners (ADR-0002 "Theme switch").
Menu {
    id: menu
    popupType: Popup.Window  // may reach outside the small Tracker window
    padding: Theme.retro ? 3 : 5  // Retro: just inside the bevel
    implicitWidth: 200

    delegate: MacMenuItem {}

    background: Item {
        Rectangle {
            anchors.fill: parent
            visible: !Theme.retro
            radius: 8
            color: Theme.menuBackground
            border.color: Theme.hairline
            border.width: 1
        }
        Bevel {
            anchors.fill: parent
            visible: Theme.retro
        }
    }
}
