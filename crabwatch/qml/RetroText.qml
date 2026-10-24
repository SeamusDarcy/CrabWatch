import QtQuick

// Retro text: W95FA at its pixel size, drawn without antialiasing so the pixels stay sharp.
Text {
    color: Theme.text
    textFormat: Text.PlainText
    elide: Text.ElideRight
    font.family: Theme.fontFamily
    font.pixelSize: 16
    renderType: Text.NativeRendering
    antialiasing: false
}
