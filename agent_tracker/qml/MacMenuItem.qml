import QtQuick
import QtQuick.Controls

MenuItem {
    id: item
    implicitWidth: 190
    implicitHeight: 24
    leftPadding: 22
    rightPadding: 18

    readonly property color textColor: !enabled ? Theme.tertiaryLabel : highlighted ? Theme.background : Theme.label

    indicator: Text {
        x: 7
        anchors.verticalCenter: parent.verticalCenter
        visible: item.checked
        text: "✓"
        color: item.textColor
        font.pixelSize: 12
        font.weight: Font.DemiBold
    }

    arrow: Text {
        x: item.width - width - 8
        anchors.verticalCenter: parent.verticalCenter
        visible: item.subMenu
        text: "›"
        color: item.textColor
        font.pixelSize: 15
    }

    contentItem: Text {
        text: item.text
        color: item.textColor
        font.pixelSize: 13
        verticalAlignment: Text.AlignVCenter
        elide: Text.ElideRight
    }

    background: Rectangle {
        radius: 4
        color: item.highlighted && item.enabled ? Theme.accent : "transparent"
    }
}
