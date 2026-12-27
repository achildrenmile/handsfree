// The small display of handsfree at the top right: a wave while somebody speaks, then what became of the sentence.
// Started by handsfree, which writes one JSON line for each change into the socket HANDSFREE_SOCKET:
//   {"level": 0..1}   or   {"state": "listen" | "think" | "more" | "sent" | "note" | "mute" | "hide", "text": "..."}
import QtQuick
import Quickshell
import Quickshell.Io
import Quickshell.Wayland

ShellRoot {
  id: root
  property string mode: "hide"
  property string text: ""
  property var levels: Array(28).fill(0)
  readonly property bool waving: mode === "listen" || mode === "more"
  readonly property color tone: mode === "sent" ? "#7fd88f" : mode === "note" || mode === "mute" ? "#f0a35e" : mode === "more" ? "#7cc4ff" : "#e8e8ee"

  function take(line) {
    let m; try { m = JSON.parse(line) } catch (e) { return }
    if (m.level !== undefined) { levels = levels.slice(1).concat([Math.max(0, Math.min(1, m.level))]); return }
    if (m.state === "listen" && !waving) levels = Array(28).fill(0)
    mode = m.state; text = m.text || ""
    away.stop()
    if (mode === "sent" || mode === "note") { away.interval = 2600; away.start() }
    if (mode === "more") { away.interval = 10000; away.start() }
  }

  Timer { id: away; onTriggered: root.mode = "hide" }
  SocketServer {
    active: true; path: Quickshell.env("HANDSFREE_SOCKET")
    handler: Socket { parser: SplitParser { onRead: line => root.take(line) } onConnectedChanged: if (!connected) Qt.quit() }
  }

  PanelWindow {
    anchors { top: true; right: true }
    margins { top: 10; right: 12 }
    implicitWidth: 340; implicitHeight: 84
    color: "transparent"
    exclusiveZone: 0
    visible: root.mode !== "hide" || card.opacity > 0
    WlrLayershell.layer: WlrLayer.Overlay
    WlrLayershell.namespace: "handsfree"
    WlrLayershell.keyboardFocus: WlrKeyboardFocus.None
    mask: root.mode === "mute" ? button : nothing      // clicks go through to what is below, except on the mute sign
    Region { id: nothing }
    Region { id: button; item: card }

    Rectangle {
      id: card
      anchors { right: parent.right; top: parent.top }
      width: root.mode === "mute" ? sign.implicitWidth + 44 : parent.width; height: root.mode === "mute" ? 32 : root.text ? 84 : 56; radius: 14
      color: "#e6181a20"; border { width: 1; color: Qt.alpha(root.tone, 0.45) }
      opacity: root.mode === "hide" ? 0 : 1
      Behavior on opacity { NumberAnimation { duration: root.mode === "hide" ? 120 : 160; easing.type: Easing.OutCubic } }
      Behavior on height { NumberAnimation { duration: 140; easing.type: Easing.OutCubic } }

      Row {
        id: bars; visible: root.mode !== "mute"
        anchors { horizontalCenter: parent.horizontalCenter; top: parent.top; topMargin: 10 }
        height: 36; spacing: 5
        Repeater {
          model: 28
          Rectangle {
            required property int index
            anchors.verticalCenter: parent.verticalCenter
            width: 5; radius: 2.5; color: root.tone; opacity: root.waving ? 0.95 : 0.5
            height: root.waving ? 5 + 31 * root.levels[index] : 5
            Behavior on height { NumberAnimation { duration: 70 } }
          }
        }
      }
      Text {
        anchors { left: parent.left; right: parent.right; bottom: parent.bottom; margins: 12 }
        visible: root.text !== "" && root.mode !== "mute"; text: root.text; textFormat: Text.PlainText
        color: root.tone; font.pixelSize: 14; elide: Text.ElideRight; horizontalAlignment: Text.AlignHCenter
      }
      Rectangle { visible: root.mode === "mute"; x: 14; anchors.verticalCenter: parent.verticalCenter; width: 10; height: 10; radius: 5; color: root.tone }
      Text { id: sign; visible: root.mode === "mute"; x: 32; anchors.verticalCenter: parent.verticalCenter; text: root.text; textFormat: Text.PlainText; color: root.tone; font.pixelSize: 14 }
      MouseArea { anchors.fill: parent; enabled: root.mode === "mute"; cursorShape: Qt.PointingHandCursor; onClicked: Quickshell.execDetached(["kill", "-USR1", Quickshell.env("HANDSFREE_PID")]) }
    }
  }
}
