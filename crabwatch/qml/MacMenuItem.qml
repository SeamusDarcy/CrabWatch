import QtQuick
import QtQuick.Controls

// In Retro: W95FA, a square steel highlight with white text, and pixel glyphs for the check and the submenu arrow.
MenuItem {
    id: item
    implicitWidth: 190
    implicitHeight: Theme.retro ? 22 : 24
    leftPadding: 22
    rightPadding: 18

    readonly property color textColor: Theme.retro
        ? (!enabled ? Theme.secondaryText : highlighted ? "white" : Theme.text)
        : (!enabled ? Theme.tertiaryLabel : highlighted ? Theme.background : Theme.label)

    indicator: Item {
        x: 7
        anchors.verticalCenter: parent.verticalCenter
        implicitWidth: Theme.retro ? glyph.width : check.implicitWidth
        implicitHeight: Theme.retro ? glyph.height : check.implicitHeight
        visible: item.checked

        Text {
            id: check
            visible: !Theme.retro
            text: "✓"
            color: item.textColor
            font.pixelSize: 12
            font.weight: Font.DemiBold
        }
        PixelGlyph {
            id: glyph
            visible: Theme.retro
            name: "done"
            color: item.textColor
        }
    }

    arrow: Item {
        x: item.width - width - 8
        anchors.verticalCenter: parent.verticalCenter
        implicitWidth: Theme.retro ? 10 : chevron.implicitWidth
        implicitHeight: Theme.retro ? 14 : chevron.implicitHeight
        visible: item.subMenu

        Text {
            id: chevron
            visible: !Theme.retro
            text: "›"
            color: item.textColor
            font.pixelSize: 15
        }
        PixelGlyph {
            visible: Theme.retro
            name: "working"
            color: item.textColor
        }
    }

    contentItem: Text {
        text: item.text
        color: item.textColor
        font.family: Theme.retro ? Theme.fontFamily : Qt.application.font.family
        font.pixelSize: Theme.retro ? Theme.fontSize : 13
        renderType: Theme.retro ? Text.NativeRendering : Text.QtRendering  // with antialiasing off, W95FA draws as hard pixels
        antialiasing: !Theme.retro
        verticalAlignment: Text.AlignVCenter
        elide: Text.ElideRight
    }

    background: Rectangle {
        radius: Theme.retro ? 0 : 4
        color: item.highlighted && item.enabled ? (Theme.retro ? Theme.menuHighlight : Theme.accent) : "transparent"
    }
}
