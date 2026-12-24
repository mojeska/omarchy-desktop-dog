import QtQuick
import Quickshell.Hyprland
import Quickshell.Io
import Quickshell.Wayland

// Where the pointer is, and whether there is input that isn't the pointer
// moving. Hyprland only answers when asked, so this asks a few times a second,
// but never while nothing is being touched: then it can't have moved.
Item {
  id: root

  property bool active: true
  property int every: 200
  // In the compositor's coordinates, across all screens.
  property var at: null
  property double movedAt: 0
  property double stillSince: 0
  property bool fresh: true
  readonly property bool busy: !quiet.isIdle

  // Longer than it takes to notice that input has stopped, or a pointer that
  // has only just stopped would count as typing.
  function typing(now) { return poll.running && !fresh && now - stillSince > 1400 }
  function moving(now) { return now - movedAt < 1500 }

  function heard(text) {
    var p
    try { p = JSON.parse(text) } catch (e) { return }
    if (!p || typeof p.x !== "number" || typeof p.y !== "number") return
    var now = Date.now(), moved = !at || p.x !== at.x || p.y !== at.y
    // It may have moved long ago, while nobody was asking.
    if (fresh) stillSince = now
    else if (moved) movedAt = stillSince = now
    fresh = false
    if (moved) at = { x: p.x, y: p.y }
  }
  function look() { ask.connected = false; ask.connected = true }

  IdleMonitor { id: quiet; enabled: root.active; timeout: 1; respectInhibitors: false }

  // Hyprland closes the connection after each answer.
  Socket {
    id: ask
    path: Hyprland.requestSocketPath
    parser: SplitParser { splitMarker: ""; onRead: function(data) { root.heard(data) } }
    onConnectedChanged: if (connected) { write("j/cursorpos"); flush() }
  }
  Timer {
    id: poll
    interval: root.every
    repeat: true
    running: root.active && root.busy
    onTriggered: root.look()
    // Once more at the end, for where it came to rest.
    onRunningChanged: { if (running) root.fresh = true; if (root.active) root.look() }
  }
}
