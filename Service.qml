pragma ComponentBehavior: Bound

import QtQuick
import Quickshell
import Quickshell.Hyprland
import Quickshell.Io
import Quickshell.Wayland
import qs.Commons
import qs.Commons as Commons
import "Brain.js" as Brain
import "Frames.js" as Frames

Item {
  id: root

  // Whether it was sent away or called. Kept across restarts.
  property bool here: true
  // It also leaves while Do Not Disturb is on, unless called back meanwhile.
  property bool minding: true
  property bool overruled: false
  readonly property bool disturbing: {
    try { return JSON.parse(quietFile.text).dnd === true } catch (e) { return false }
  }
  onDisturbingChanged: overruled = false
  readonly property bool out: here && !(minding && disturbing && !overruled)
  // How much of it is here, while it beams in or out. It holds still meanwhile.
  property real beam: out ? 1 : 0
  Behavior on beam { NumberAnimation { duration: Style.duration(1700) } }
  readonly property bool beaming: beam > 0 && beam < 1
  property string screenName: ""
  readonly property var homeScreen: {
    var all = Quickshell.screens
    for (var i = 0; i < all.length; i++) if (all[i].name === screenName) return all[i]
    return all.length > 0 ? all[0] : null
  }

  // A maximized window also sets hasFullscreen, so ask the windows themselves.
  readonly property bool covered: {
    var monitor = homeScreen ? Hyprland.monitorFor(homeScreen) : null
    var workspace = monitor ? monitor.activeWorkspace : null
    if (!workspace || !workspace.hasFullscreen) return false
    var windows = Hyprland.toplevels.values
    for (var i = 0; i < windows.length; i++) {
      var w = windows[i]
      if (w.workspace && w.workspace.id === workspace.id && w.wayland && w.wayland.fullscreen) return true
    }
    return false
  }

  // The dog itself is a plain object that Brain.js changes; show() copies what
  // is drawn into these, so nothing repaints unless something really changed.
  property var dog: null
  property real dogX: 0
  property real dogY: 0
  property bool faceLeft: false
  property bool tall: false
  property var frame: Frames.ANIMS.sit[0]
  property bool ballOut: false
  property real ballX: 0
  property real ballY: 0
  property bool boneOut: false
  property real boneX: 0
  property real boneY: 0
  property real boneBeam: 0
  property int hearts: 0
  property double last: 0
  property bool woofing: false

  // "on", "silent" (barks without sound) or "off". Kept across restarts.
  property string barking: "on"
  property double heard: Date.now() / 1000
  readonly property string omarchyState: (Quickshell.env("XDG_STATE_HOME") || Quickshell.env("HOME") + "/.local/state") + "/omarchy"

  function setBarking(value) {
    if (["on", "silent", "off"].indexOf(value) < 0) return "Use on, silent or off"
    barking = value
    saved.setText(value + "\n")
    return value
  }

  function bark() {
    if (barking === "off" || !clock.running || !dog || hand.pressed) return false
    var did = false
    act(function(d) { did = Brain.bark(d, env()) })
    if (did && barking === "on")
      Quickshell.execDetached(["pw-play", "--volume", "0.6", Qt.resolvedUrl("assets/bark.wav").toString().replace("file://", "")])
    return did
  }

  FileView {
    id: saved
    path: root.omarchyState + "/settings/desktop-dog-barking"
    blockLoading: true
    printErrors: false
    onLoaded: {
      var value = text().trim()
      if (["on", "silent", "off"].indexOf(value) >= 0) root.barking = value
    }
  }

  // The shell's list of notifications on screen. Ones held back by Do Not
  // Disturb or fullscreen never get here. Only their times are used.
  WatchedFile {
    path: root.omarchyState + "/notifications/live.json"
    onTextChanged: {
      var latest = Brain.newest(text)
      if (latest <= root.heard) return
      root.heard = latest
      // A burst gets one answer.
      if (!quiet.running && root.bark()) quiet.start()
    }
  }
  Timer { id: quiet; interval: 8000 }

  function env() {
    return { width: win.width, height: win.height, away: idle.isIdle, still: Style.reduceMotion, ledge: dock.ledge, gaze: gaze() }
  }

  // What there is to look at: the pointer while it moves nearby, or the window
  // being typed in. Which keys are pressed, or where in the window, is unknown.
  function gaze() {
    if (!watching || !dog || !homeScreen) return null
    var now = Date.now()
    if (pointer.at && pointer.moving(now)) {
      var x = pointer.at.x - homeScreen.x, y = pointer.at.y - homeScreen.y
      if (x < 0 || y < 0 || x > win.width || y > win.height) return null
      return Math.hypot(x - dog.x - Brain.DW / 2, y - dog.y) < 700 ? { x: x, y: y, typing: false } : null
    }
    var w = Hyprland.activeToplevel
    if (!pointer.typing(now) || !w || w.monitor !== Hyprland.monitorFor(homeScreen)) return null
    var box = w.lastIpcObject || {}
    var middle = box.at && box.size ? box.at[0] + box.size[0] / 2 - homeScreen.x : win.width / 2
    return { x: middle, y: win.height / 2, typing: true }
  }

  function show() {
    if (!dog) return
    var pose = Brain.pose(dog)
    frame = Frames.ANIMS[pose.anim][pose.frame]
    woofing = pose.anim === "bark" && pose.frame === 1
    dogX = Math.round(dog.x)
    dogY = Math.round(dog.y - Brain.lift(dog))
    tall = pose.anim === "beg"
    faceLeft = dog.dir < 0
    var b = dog.ball
    if (b) {
      var mouth = frame.mouth[0] * Brain.SCALE
      ballX = Math.round(b.carried ? dogX + (faceLeft ? Brain.DW - mouth : mouth) - Brain.BALL / 2 : b.x)
      ballY = Math.round(b.carried ? dogY + frame.mouth[1] * Brain.SCALE - Brain.BALL / 2 : b.y)
    }
    ballOut = !!b
    var bone = dog.bone
    if (bone) {
      // In its mouth on the way back, on the ground otherwise.
      var carried = dog.mode === "carry"
      var jaw = frame.mouth[0] * Brain.SCALE
      boneX = Math.round(carried ? dogX + (faceLeft ? Brain.DW - jaw : jaw) - Brain.BONEW / 2 : bone.x)
      boneY = Math.round(carried ? dogY + frame.mouth[1] * Brain.SCALE - Brain.BONEH / 2 : bone.y)
      boneBeam = Brain.boneBeam(dog)
    }
    boneOut = !!bone
    hearts = dog.hearts
    curious = dog.mode === "watch" || (dog.bored <= 0 && (dog.mode === "sit" || dog.mode === "stand"))
    clock.interval = Brain.interval(dog, env())
    following = dog.mode === "watch" && clock.interval === 100
  }

  function tick() {
    if (win.width < Brain.DW || win.height < Brain.DH) return
    // The window starts out small; wait for its real size to place the dog.
    if (!dog && (!homeScreen || win.width !== homeScreen.width)) return
    if (!dog) {
      dog = Brain.create(env())
      dog.dir = Math.random() < 0.5 ? -1 : 1
    }
    var now = Date.now()
    // Capped, so a suspended laptop doesn't come back to one enormous step.
    var dt = Math.min(Math.max(0, now - last) / 1000, clock.interval * 2 / 1000)
    last = now
    Brain.step(dog, dt, env(), Math.random)
    show()
  }

  // Do something to the dog and show it at once.
  function act(change) {
    if (!dog) return
    change(dog)
    last = Date.now()
    show()
    if (clock.running) clock.restart()
  }

  function call() {
    var focused = Hyprland.focusedMonitor
    if (focused) screenName = focused.name
    overruled = true
    setHere(true)
  }

  function setHere(value) {
    here = value
    savedHere.setText((value ? "on" : "off") + "\n")
  }

  function setMinding(value) {
    if (value !== "on" && value !== "off") return "Use on or off"
    minding = value === "on"
    savedMinding.setText(value + "\n")
    return value
  }

  FileView {
    id: savedHere
    path: root.omarchyState + "/settings/desktop-dog-here"
    blockLoading: true
    printErrors: false
    onLoaded: root.here = text().trim() !== "off"
  }
  FileView {
    id: savedMinding
    path: root.omarchyState + "/settings/desktop-dog-dnd"
    blockLoading: true
    printErrors: false
    onLoaded: root.minding = text().trim() !== "off"
  }
  // Whether Do Not Disturb is on, as the shell saves it.
  WatchedFile { id: quietFile; path: root.omarchyState + "/notifications/quiet.json" }

  // The transporter's sound. Silent in Do Not Disturb, and when nothing is seen.
  property bool humming: true
  function setHumming(value) {
    if (value !== "on" && value !== "off") return "Use on or off"
    humming = value === "on"
    savedHumming.setText(value + "\n")
    if (!humming) { beamOut.running = false; beamIn.running = false }
    return value
  }
  FileView {
    id: savedHumming
    path: root.omarchyState + "/settings/desktop-dog-beam-sound"
    blockLoading: true
    printErrors: false
    onLoaded: root.humming = text().trim() !== "off"
  }
  component BeamSound: Process {
    required property string file
    command: ["pw-play", "--volume", "0.4", Qt.resolvedUrl(file).toString().replace("file://", "")]
  }
  BeamSound { id: beamOut; file: "assets/beam-out.wav" }
  BeamSound { id: beamIn; file: "assets/beam-in.wav" }
  function hum() {
    beamOut.running = false
    beamIn.running = false
    if (!humming || disturbing || covered || !dog || Style.duration(1000) <= 0) return
    if (out) beamIn.running = true
    else beamOut.running = true
  }
  Connections { target: root; function onOutChanged() { root.hum() } }

  onOutChanged: if (!out && dog) act(function(d) { Brain.release(d) })

  Timer {
    id: clock
    interval: 100
    repeat: true
    running: root.out && !root.covered && win.width >= Brain.DW && (!root.beaming || !root.dog)
    onTriggered: root.tick()
  }

  // A bone beams in about once an hour that the dog is around. If it is busy
  // at the time, the next minute will do. Silent, as nobody asked for it.
  property bool bones: true
  property real waited: 0
  property real due: 45 + Math.random() * 30

  function sendBone() {
    var did = false
    if (clock.running && !hand.pressed) act(function(d) { did = Brain.sendBone(d, env(), Math.random) })
    if (did) { waited = 0; due = 45 + Math.random() * 30 }
    return did
  }
  Timer {
    interval: 60000
    repeat: true
    running: root.bones && clock.running && !idle.isIdle
    onTriggered: if (++root.waited >= root.due) root.sendBone()
  }

  function setBones(value) {
    if (value !== "on" && value !== "off") return "Use on or off"
    bones = value === "on"
    savedBones.setText(value + "\n")
    return value
  }
  FileView {
    id: savedBones
    path: root.omarchyState + "/settings/desktop-dog-bones"
    blockLoading: true
    printErrors: false
    onLoaded: root.bones = text().trim() !== "off"
  }

  // Whether it hops on the dock.
  property bool docking: true

  function setDocking(value) {
    if (value !== "on" && value !== "off") return "Use on or off"
    docking = value === "on"
    savedDocking.setText(value + "\n")
    return value
  }

  FileView {
    id: savedDocking
    path: root.omarchyState + "/settings/desktop-dog-docking"
    blockLoading: true
    printErrors: false
    onLoaded: root.docking = text().trim() !== "off"
  }

  // Whether it looks at the pointer and at typing.
  property bool watching: true
  // In the mood to, so there is a point in asking where the pointer is.
  property bool curious: false
  // Watching the pointer move, which needs quicker looks than typing does.
  property bool following: false

  function setWatching(value) {
    if (value !== "on" && value !== "off") return "Use on or off"
    watching = value === "on"
    // Switched on, it is interested right away.
    if (dog) { dog.bored = 0; dog.watched = 0 }
    show()
    savedWatching.setText(value + "\n")
    return value
  }

  FileView {
    id: savedWatching
    path: root.omarchyState + "/settings/desktop-dog-watching"
    blockLoading: true
    printErrors: false
    onLoaded: root.watching = text().trim() !== "off"
  }

  Pointer {
    id: pointer
    active: clock.running && !idle.isIdle && (dock.wantsPointer || (root.watching && root.curious))
    every: root.following ? 100 : 200
  }
  Connections {
    target: Hyprland
    function onActiveToplevelChanged() { if (root.watching) Hyprland.refreshToplevels() }
  }

  DockWatch {
    id: dock
    enabled: root.docking
    screen: root.homeScreen
    active: clock.running && !idle.isIdle
    pointerTaken: hand.containsMouse
    pointerAt: pointer.at
    onLedgeChanged: if (clock.running) Qt.callLater(root.tick)
  }

  // Before the screensaver's 150s, so the dog is seen dozing off.
  IdleMonitor {
    id: idle
    enabled: root.out
    timeout: 120
    respectInhibitors: false
    onIsIdleChanged: if (!isIdle && clock.running) root.tick()
  }

  IpcHandler {
    target: "desktop-dog"
    function toggle(): void { if (root.out) root.setHere(false); else root.call() }
    function call(): void { root.call() }
    function away(): void { root.setHere(false) }
    function isHere(): string { return root.out ? "on" : "off" }
    function dnd(value: string): string { return root.setMinding(value) }
    function isDnd(): string { return root.minding ? "on" : "off" }
    function pet(): void { root.act(function(d) { Brain.pet(d) }) }
    function fetch(): void { root.act(function(d) { Brain.throwBall(d, root.env(), Math.random) }) }
    function bark(): void { root.bark() }
    function trick(name: string): string {
      var did = false
      root.act(function(d) { did = Brain.trick(d, name, root.env(), Math.random) })
      return did ? name : "Not now. Tricks: " + Object.keys(Brain.TRICKS).join(", ")
    }
    function barking(value: string): string { return root.setBarking(value) }
    function isBarking(): string { return root.barking }
    function beamSound(value: string): string { return root.setHumming(value) }
    function isBeamSound(): string { return root.humming ? "on" : "off" }
    function bone(): string { return root.sendBone() ? "sent" : "Not now" }
    function bones(value: string): string { return root.setBones(value) }
    function isBones(): string { return root.bones ? "on" : "off" }
    function docking(value: string): string { return root.setDocking(value) }
    function isDocking(): string { return root.docking ? "on" : "off" }
    function watching(value: string): string { return root.setWatching(value) }
    function isWatching(): string { return root.watching ? "on" : "off" }
    function status(): string {
      return JSON.stringify({ here: root.out, sentAway: !root.here, dnd: root.disturbing, covered: root.covered, mode: root.dog ? root.dog.mode : null,
        x: root.dogX, y: root.dogY, ball: root.ballOut, barking: root.barking, tick: clock.interval, idle: idle.isIdle, pointer: hand.containsMouse, docking: root.docking, dock: dock.ledge,
        watching: root.watching, gaze: root.gaze(), bones: root.bones, bone: root.dog && root.dog.bone ? root.dog.bone.state : null, nextBone: Math.max(0, Math.round(root.due - root.waited)),
        beamSound: root.humming, humming: beamOut.running || beamIn.running, polling: pointer.active && pointer.busy, facing: root.faceLeft ? "left" : "right", tilt: root.dog ? root.dog.tilt : 0 })
    }
  }

  PanelWindow {
    id: win
    screen: root.homeScreen
    visible: (root.out || root.beam > 0) && !root.covered && root.homeScreen !== null
    anchors { top: true; bottom: true; left: true; right: true }
    color: "transparent"
    surfaceFormat.opaque: false
    exclusionMode: ExclusionMode.Ignore
    WlrLayershell.namespace: "desktop-dog"
    WlrLayershell.layer: WlrLayer.Overlay
    WlrLayershell.keyboardFocus: WlrKeyboardFocus.None
    // Only the dog takes clicks; everything else goes to what is underneath.
    // Spelled out, because Region's item doesn't follow when only its parent moves.
    mask: Region {
      x: root.dogX
      y: root.dogY + (root.tall ? 0 : hand.headroom)
      width: root.out ? Brain.DW : 0
      height: Brain.DH - (root.tall ? 0 : hand.headroom)
    }

    Item {
      id: body
      visible: root.dog !== null
      x: root.dogX
      y: root.dogY
      width: Brain.DW
      height: Brain.DH

      Item {
        anchors.fill: parent
        clip: true
        transform: Scale { origin.x: Brain.DW / 2; xScale: root.faceLeft ? -1 : 1 }

        Image {
          id: sheet
          // Solid once there is enough glitter to hide the change.
          opacity: Math.max(0, Math.min(1, (root.beam - 0.4) / 0.4))
          source: Qt.resolvedUrl("assets/dog.png")
          x: -root.frame.i * Brain.DW
          width: Frames.COUNT * Brain.DW
          height: Brain.DH
          smooth: false
        }
        Rectangle {
          visible: !!root.frame.tag
          opacity: sheet.opacity
          x: root.frame.tag ? root.frame.tag[0] * Brain.SCALE : 0
          y: root.frame.tag ? root.frame.tag[1] * Brain.SCALE : 0
          width: 2 * Brain.SCALE
          height: 2 * Brain.SCALE
          color: Commons.Color.accent
        }
      }

      Transporter {
        anchors.fill: parent
        beam: root.beam
        sheet: sheet
        from: root.frame.i * Frames.W
        transform: Scale { origin.x: Brain.DW / 2; xScale: root.faceLeft ? -1 : 1 }
      }

      MouseArea {
        id: hand
        hoverEnabled: true
        // The top of the frame is empty except when it stands on its hind legs.
        anchors { fill: parent; topMargin: root.tall ? 0 : headroom }
        readonly property int headroom: 16
        cursorShape: dragging ? Qt.ClosedHandCursor : Qt.PointingHandCursor
        property bool dragging: false
        property bool moved: false
        property point start
        property point grip

        onPressed: function(mouse) {
          grip = mapToItem(body, mouse.x, mouse.y)
          start = mapToItem(win.contentItem, mouse.x, mouse.y)
          moved = false
        }
        onPositionChanged: function(mouse) {
          if (!pressed) return
          var p = mapToItem(win.contentItem, mouse.x, mouse.y)
          if (!dragging && Math.abs(p.x - start.x) + Math.abs(p.y - start.y) < 8) return
          if (!dragging) { dragging = true; moved = true; root.act(function(d) { Brain.grab(d) }) }
          var grip = hand.grip
          root.dog && Brain.moveTo(root.dog, p.x - grip.x, p.y - grip.y, root.env())
          root.show()
        }
        function drop() {
          if (!dragging) return
          dragging = false
          root.act(function(d) { Brain.release(d) })
        }
        onReleased: drop()
        onCanceled: drop()
        onClicked: if (!moved) root.act(function(d) { Brain.pet(d) })
        onDoubleClicked: root.act(function(d) { Brain.throwBall(d, root.env(), Math.random) })
      }
    }

    Image {
      visible: root.woofing
      source: Qt.resolvedUrl("assets/woof.png")
      mirror: root.faceLeft
      x: root.dogX + (root.faceLeft ? -8 : Brain.DW + 2)
      y: root.dogY + 28
      width: 6
      height: 18
      smooth: false
    }

    Image {
      visible: root.ballOut
      opacity: root.beam
      source: Qt.resolvedUrl("assets/ball.png")
      x: root.ballX
      y: root.ballY
      width: Brain.BALL
      height: Brain.BALL
      smooth: false
    }

    Image {
      id: bonePicture
      visible: root.boneOut
      opacity: Math.max(0, Math.min(1, (root.boneBeam - 0.4) / 0.4)) * root.beam
      source: Qt.resolvedUrl("assets/bone.png")
      x: root.boneX
      y: root.boneY
      width: Brain.BONEW
      height: Brain.BONEH
      smooth: false
    }
    Transporter {
      x: root.boneX
      y: root.boneY
      width: Brain.BONEW
      height: Brain.BONEH
      visible: busy && root.boneOut && root.out
      beam: root.boneBeam
      sheet: bonePicture
    }

    Image {
      id: heart
      property real rise: 0
      source: Qt.resolvedUrl("assets/heart.png")
      x: root.dogX + (root.faceLeft ? 8 : Brain.DW - 8 - width)
      y: root.dogY + (root.tall ? -8 : 8) - rise
      width: 14
      height: 14
      smooth: false
      opacity: 0

      Connections {
        target: root
        function onHeartsChanged() { if (root.hearts > 0) floating.restart() }
      }
      SequentialAnimation {
        id: floating
        PropertyAction { target: heart; property: "rise"; value: 0 }
        PropertyAction { target: heart; property: "opacity"; value: 1 }
        NumberAnimation { target: heart; property: "rise"; to: 22; duration: Style.duration(700); easing.type: Easing.OutCubic }
        PauseAnimation { duration: 300 }
        NumberAnimation { target: heart; property: "opacity"; to: 0; duration: Style.duration(250) }
      }
    }
  }
}
