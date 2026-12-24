import QtQuick
import "Brain.js" as Brain

// The shimmer around the dog, or its bone, as it beams away or in. `beam` is how
// much of it is here, from 0 to 1; its own picture fades separately.
Item {
  id: root

  property real beam: 1
  // The picture whose shape it takes, and where in it, in the picture's own pixels.
  property Image sheet
  property int from: 0
  readonly property int columns: Math.round(width / Brain.SCALE)
  readonly property int rows: Math.round(height / Brain.SCALE)
  readonly property bool busy: beam > 0 && beam < 1
  readonly property real glow: busy ? Math.min(1, beam / 0.25, (1 - beam) / 0.2) : 0

  visible: busy

  // A column of light, narrower than the dog and soft at the sides.
  Rectangle {
    anchors { horizontalCenter: parent.horizontalCenter; bottom: parent.bottom }
    width: root.width * 0.8
    height: parent.height + 24
    opacity: root.glow * 0.35
    gradient: Gradient {
      orientation: Gradient.Horizontal
      GradientStop { position: 0; color: "#0080c8ff" }
      GradientStop { position: 0.5; color: "#c0c8ecff" }
      GradientStop { position: 1; color: "#0080c8ff" }
    }
  }

  // Glitter in the shape of the picture: sparkles everywhere, then cut out by it.
  Canvas {
    id: shape
    anchors.fill: parent
    opacity: root.glow
    onPaint: {
      var c = getContext("2d"), s = Brain.SCALE
      c.reset()
      for (var y = 0; y < root.rows; y++)
        for (var x = 0; x < root.columns; x++) {
          var r = Math.random()
          if (r > 0.72) continue
          c.fillStyle = r < 0.2 ? "#ffffff" : r < 0.42 ? "#ffe9a0" : r < 0.6 ? "#bfe6ff" : "#7cc4ff"
          c.fillRect(x * s, y * s, s, s)
        }
      if (!root.sheet) return
      c.globalCompositeOperation = "destination-in"
      c.imageSmoothingEnabled = false
      c.drawImage(root.sheet, root.from, 0, root.columns, root.rows, 0, 0, width, height)
    }
  }

  // Loose sparkles drifting up the column.
  Canvas {
    id: loose
    anchors { fill: parent; topMargin: -24 }
    opacity: root.glow
    onPaint: {
      var c = getContext("2d"), s = Brain.SCALE
      c.reset()
      for (var i = 0; i < Math.min(26, root.width / 2); i++) {
        var off = (Math.random() + Math.random() - 1) * root.width * 0.37
        c.fillStyle = i % 3 ? "#ffffff" : "#ffe08a"
        c.globalAlpha = 0.3 + Math.random() * 0.7
        c.fillRect(Math.round((width / 2 + off) / s) * s, Math.round(Math.random() * height / s) * s, s, i % 4 ? s : s * 3)
      }
    }
  }

  Timer {
    interval: 60
    repeat: true
    triggeredOnStart: true
    running: root.busy
    onTriggered: { shape.requestPaint(); loose.requestPaint() }
  }
}
