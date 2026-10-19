import QtQuick

// A pixel-art Crab on a 16x13 grid, drawn at a whole-number scale so the pixels stay sharp.
// Rows 0-4 hold hats and marks; the body sits on rows 5-12.
Item {
    id: crab

    property string status: "Done"   // Working, Needs input, Done or Idle; Playing on the Media bar
    property bool celebrating: false  // a finished Subagent's one-off celebration
    property string accessory: ""     // a name from agent_tracker/accessory.py
    property int pixel: 2             // screen pixels per grid pixel

    implicitWidth: 16 * pixel
    implicitHeight: 13 * pixel

    readonly property var colors: ({
        "O": "#D97757", "K": "#1a1a1a", "W": "#f2f2f2", "k": "#111111",
        "R": "#d64545", "Y": "#f2c14e", "B": "#4f7fd9", "G": "#5fae6b",
        "P": "#ee8fb5", "D": "#4a4a4a", "S": "#bfbfbf", "U": "#8e63cf"
    })

    readonly property var body: [
        "..OOOOOOOOOO..",
        "..OOOOOOOOOO..",
        "..OOKOOOOKOO..",
        "OOOOKOOOOKOOOO",
        "OOOOOOOOOOOOOO",
        "..OOOOOOOOOO..",
        "..OOOOOOOOOO.."
    ]
    readonly property var bodyArmsUp: [
        "O.OOOOOOOOOO.O",
        "OOOOOOOOOOOOOO",
        "..OOKOOOOKOO..",
        "..OOKOOOOKOO..",
        "..OOOOOOOOOO..",
        "..OOOOOOOOOO..",
        "..OOOOOOOOOO.."
    ]
    readonly property var legs: ["..O.O....O.O..", "...O.O..O.O..."]

    // Each drawing: the grid row it starts on and 16-wide rows.
    readonly property var accessories: ({
        "top_hat": { top: 0, rows: [
            ".....DDDDDD.....",
            ".....DDDDDD.....",
            ".....DDDDDD.....",
            ".....RRRRRR.....",
            "...DDDDDDDDDD..."] },
        "crown": { top: 2, rows: [
            "....Y..YY..Y....",
            "....YYYYYYYY....",
            "....YYYRRYYY...."] },
        "beanie": { top: 1, rows: [
            ".......WW.......",
            ".....BBBBBB.....",
            "....BBBBBBBB....",
            "...WWWWWWWWWW..."] },
        "cap": { top: 3, rows: [
            ".....RRRRRR.....",
            "....RRRRRRRRRRR."] },
        "party_hat": { top: 0, rows: [
            ".......Y........",
            ".......PP.......",
            "......PYPP......",
            ".....PPPPYP.....",
            "....PYPPPPPP...."] },
        "wizard_hat": { top: 0, rows: [
            "........U.......",
            ".......UU.......",
            "......UYUU......",
            ".....UUUUUU.....",
            "...UUUUUUUUUU..."] },
        "halo": { top: 1, rows: [
            ".....YYYYYY.....",
            "....Y......Y....",
            ".....YYYYYY....."] },
        "bow": { top: 2, rows: [
            "........PP.PP...",
            ".........PPP....",
            "........PP.PP..."] },
        "flower": { top: 2, rows: [
            ".........W......",
            "........WYW.....",
            ".........W......"] },
        "headphones": { top: 3, rows: [
            "....SSSSSSSS....",
            "...S........S...",
            "..DD........DD..",
            "..DD........DD.."] },
        "glasses": { top: 6, rows: [
            "....DDD..DDD....",
            "..DDD.DDDD.DDD..",
            "....D.D..D.D....",
            "....DDD..DDD...."] },
        "sunglasses": { top: 7, rows: [
            "..kkWkkkkWkkkk..",
            "....kkk..kkk...."] },
        "monocle": { top: 6, rows: [
            ".........YYY....",
            ".........Y.Y....",
            ".........Y.Y....",
            ".........YYY....",
            "..........Y....."] },
        "bandana": { top: 5, rows: [
            "...RRWRRRRWRR...",
            "...RRRRRRRRRRRR.",
            ".............RR."] },
        "scarf": { top: 10, rows: [
            "...GGGGGGGGGG...",
            "..........GG....",
            "..........GG...."] },
        "santa_hat": { top: 0, rows: [
            "..........W.....",
            ".......RRRR.....",
            "......RRRRR.....",
            ".....RRRRRR.....",
            "...WWWWWWWWWW..."] }
    })

    readonly property var marks: ({
        "alert": { top: 0, rows: [
            "...............O",
            "...............O",
            "...............O",
            "................",
            "...............O"] },
        "z": { top: 0, rows: [
            "............SSSS",
            "..............S.",
            ".............S..",
            "............SSSS"] },
        "sparkleA": { top: 1, rows: [
            "Y..............Y",
            "................",
            ".Y............Y."] },
        "sparkleB": { top: 0, rows: [
            ".Y............Y.",
            "................",
            "Y..............Y"] }
    })

    property int frame: 0
    Timer {
        interval: 125
        running: true
        repeat: true
        onTriggered: crab.frame++
    }

    // What to draw this frame. dx/dy are in grid pixels.
    readonly property var pose: {
        const f = frame
        if (celebrating) {
            const hop = [0, -1, -2, -3, -2, -1, 0, 0][f % 8]
            return { dx: 0, dy: hop, armsUp: hop < 0, legs: 0, eyesOpen: true,
                     mark: f % 4 < 2 ? "sparkleA" : "sparkleB" }
        }
        switch (status) {
        case "Working":  // scuttle sideways
            return { dx: [0, 1, 0, -1][Math.floor(f / 2) % 4], dy: 0, armsUp: false,
                     legs: Math.floor(f / 2) % 2, eyesOpen: true, mark: "" }
        case "Needs input":  // wave and hop
            return { dx: 0, dy: f % 6 < 3 ? -1 : 0, armsUp: f % 6 < 3, legs: 0, eyesOpen: true,
                     mark: f % 8 < 6 ? "alert" : "" }
        case "Playing":  // the Media bar's Crab bobs to the music
            return { dx: 0, dy: Math.floor(f / 2) % 2 ? -1 : 0, armsUp: false, legs: 0, eyesOpen: true, mark: "" }
        case "Idle":  // asleep
            return { dx: 0, dy: 0, armsUp: false, legs: 0, eyesOpen: false,
                     mark: f % 16 < 8 ? "z" : "" }
        default:  // Done: stand still and blink now and then
            return { dx: 0, dy: 0, armsUp: false, legs: 0, eyesOpen: f % 32 > 1, mark: "" }
        }
    }
    // An Alert: a few quick hops on top of the Status animation. Whole grid pixels keep it sharp.
    property int hop: 0
    property int bounceHeight: 4  // grid pixels; the Dock bounces the whole Card instead
    property string alert: "inactive"  // the Agent's Alert kind: due, silenced or inactive
    property int alertRepeat: 0
    // Changes on entering an alerting Status and on each repeat; the sound plays on the same change.
    readonly property string alertBeat: alert === "inactive" ? "" : status + "/" + alertRepeat
    onAlertBeatChanged: if (alertBeat) bounceAnimation.restart()
    Component.onCompleted: if (alertBeat) bounceAnimation.restart()
    SequentialAnimation {
        id: bounceAnimation
        NumberAnimation { target: crab; property: "hop"; to: -crab.bounceHeight; duration: 120; easing.type: Easing.OutQuad }
        NumberAnimation { target: crab; property: "hop"; to: 0; duration: 120; easing.type: Easing.InQuad }
        NumberAnimation { target: crab; property: "hop"; to: -Math.round(crab.bounceHeight / 2); duration: 90; easing.type: Easing.OutQuad }
        NumberAnimation { target: crab; property: "hop"; to: 0; duration: 90; easing.type: Easing.InQuad }
    }

    onPoseChanged: canvas.requestPaint()
    onAccessoryChanged: canvas.requestPaint()

    Canvas {
        id: canvas
        width: crab.implicitWidth
        height: crab.implicitHeight
        x: crab.pose.dx * crab.pixel
        y: (crab.pose.dy + crab.hop) * crab.pixel
        antialiasing: false

        function draw(ctx, rows, top, left) {
            const p = crab.pixel
            for (let r = 0; r < rows.length; r++) {
                for (let c = 0; c < rows[r].length; c++) {
                    const color = crab.colors[rows[r][c]]
                    if (color) {
                        ctx.fillStyle = color
                        ctx.fillRect((left + c) * p, (top + r) * p, p, p)
                    }
                }
            }
        }

        onPaint: {
            const ctx = getContext("2d")
            ctx.clearRect(0, 0, width, height)
            const pose = crab.pose
            let rows = (pose.armsUp ? crab.bodyArmsUp : crab.body).slice()
            if (!pose.eyesOpen)
                rows[2] = rows[2].replace(/K/g, "O")
            rows.push(crab.legs[pose.legs])
            draw(ctx, rows, 5, 1)
            const extra = crab.accessories[crab.accessory]
            if (extra)
                draw(ctx, extra.rows, extra.top, 0)
            if (pose.mark)
                draw(ctx, crab.marks[pose.mark].rows, crab.marks[pose.mark].top, 0)
        }
    }
}
