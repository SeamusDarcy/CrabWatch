import QtQuick

// A finished Subagent fades out; the model drops it after about 5 seconds. Use as `FadeOut on opacity`.
NumberAnimation {
    from: 1
    to: 0.2
    duration: 4500
}
