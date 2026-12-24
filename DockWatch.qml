import QtQuick
import Quickshell
import Quickshell.Hyprland
import Quickshell.Io
import qs.Commons

// Where the Omarchy dock's top edge is while it is out along the bottom of a
// screen, or null. The dock doesn't tell anyone, so this follows the same rules
// from the outside: its settings, the windows on the workspace, and, when it
// hides by itself, whether the pointer has reached for it.
Item {
  id: root

  property var screen: null
  // Off when nobody is looking, so nothing is polled. `enabled` turns it off for good.
  property bool active: true
  // The dog takes the pointer from the dock, which then counts as not reached for.
  property bool pointerTaken: false

  readonly property var monitor: screen ? Hyprland.monitorFor(screen) : null
  readonly property var workspace: monitor ? monitor.activeWorkspace : null

  function parsed(text) {
    try { return JSON.parse(text) || {} } catch (e) { return {} }
  }
  WatchedFile { id: userConfig; path: Quickshell.env("HOME") + "/.config/omarchy/shell.json" }
  WatchedFile { id: defaults; path: Quickshell.env("OMARCHY_PATH") ? Quickshell.env("OMARCHY_PATH") + "/config/omarchy/shell.json" : "" }
  readonly property var config: Object.assign({}, parsed(defaults.text).dock, parsed(userConfig.text).dock)
  readonly property string visibility: ["always", "first-app", "hidden", "off"].indexOf(config.visibility) >= 0
    ? config.visibility : config.autohide === true ? "hidden" : "first-app"
  readonly property bool atBottom: enabled && visibility !== "off" && (config.position || "bottom") === "bottom"

  // One slot for each pinned app, each other app that is open, and the apps button.
  readonly property int slotCount: {
    var known = DesktopEntries.applications.values.length
    var keys = {}
    var pinned = Array.isArray(config.pinned) ? config.pinned : []
    for (var i = 0; i < pinned.length; i++) {
      var id = String(pinned[i]).replace(/\.desktop$/, "")
      if (DesktopEntries.byId(id)) keys[id] = true
    }
    var windows = Hyprland.toplevels.values
    for (var j = 0; j < windows.length; j++) {
      var w = windows[j]
      if (!w.wayland || !w.wayland.appId || w.wayland.parent || !w.workspace || w.workspace.id < 0) continue
      var entry = DesktopEntries.heuristicLookup(w.wayland.appId)
      if (entry && !entry.noDisplay) keys[entry.id] = true
    }
    return Object.keys(keys).length + 1
  }
  readonly property bool occupied: {
    var windows = Hyprland.toplevels.values
    for (var i = 0; i < windows.length; i++)
      if (workspace && windows[i].workspace && windows[i].workspace.id === workspace.id) return true
    return false
  }

  readonly property int gap: Style.spacing.xs
  readonly property int inset: Style.spacing.md
  readonly property int slot: Math.round(36 * Style.fontScale) + inset * 2
  readonly property int margin: Math.round((slot + gap) / 2)
  readonly property real dockWidth: slot * slotCount
  readonly property real dockLeft: screen ? Math.round((screen.width - dockWidth) / 2) : 0

  // A maximized window sends it off as well. Fullscreen hides the dog too.
  readonly property bool hides: visibility === "hidden" || (visibility === "first-app" && occupied)
    || (!!workspace && workspace.hasFullscreen)
  property bool reached: false
  onHidesChanged: reached = false
  readonly property bool out: atBottom && !!screen && !!workspace && (!hides || reached)

  readonly property real x0: dockLeft
  readonly property real x1: dockLeft + dockWidth
  // Its shelf shows once there is a window; without one, stand on the icons.
  readonly property real dockTop: screen ? screen.height - slot - gap + (occupied ? inset - Style.spacing.sm : inset) : 0
  readonly property var ledge: out ? ({ x0: x0, x1: x1, y: dockTop }) : null

  function look(text) {
    var at = parsed(text)
    if (typeof at.x !== "number" || typeof at.y !== "number" || !screen) return
    var x = at.x - screen.x, up = screen.height - (at.y - screen.y)
    var depth = reached ? gap + slot + margin : (gap + Style.spacing.xxs) * 2
    reached = !pointerTaken && up >= 0 && up <= depth && x >= dockLeft - margin && x <= dockLeft + dockWidth + margin
  }

  // Hyprland closes the connection after each answer.
  Socket {
    id: ask
    path: Hyprland.requestSocketPath
    parser: SplitParser { splitMarker: ""; onRead: function(data) { root.look(data) } }
    onConnectedChanged: if (connected) { write("j/cursorpos"); flush() }
  }
  Timer {
    interval: 200
    repeat: true
    running: root.active && root.atBottom && root.hides
    onTriggered: { ask.connected = false; ask.connected = true }
    onRunningChanged: if (!running) root.reached = false
  }
}
