.pragma library
// The dog's behaviour. No QML in here, so it can be tested with node.
// x, y are the sprite's top left corner in logical pixels.

var SCALE = 2, DW = 92, DH = 84, BALL = 12
var GRAVITY = 1800, WALK = 38, RUN = 210
var ROLL = 1.1, HOP = 0.8
// Getting on or off a ledge: how long it takes, and how far the middle of the
// dog ends up inside or outside the end of it.
var CLIMB = 0.42, INSIDE = 16, OUTSIDE = 30
// How long each trick lasts, in seconds. A dash ends when it trips.
var TRICKS = { dead: 5.5, beg: 3.2, spin: 2.7, dash: 60, jump: HOP * 3 }

// A bone, how long it takes to beam in or out, and how long it is chewed.
var BONEW = 24, BONEH = 12, BEAM = 1.7, CHEW = 16

function floorY(env) { return Math.max(0, env.height - DH) }
function maxX(env) { return Math.max(0, env.width - DW) }

// env.gaze, when there is one, is something to look at: { x, y, typing }.
// How long it looks before it is bored, and how long after there is nothing.
var WATCH_POINTER = 14, WATCH_TYPING = 24, LINGER = 3

function lookAt(d, env) {
  var g = env.gaze, dx = g.x - (d.x + DW / 2), rise = d.y + 34 - g.y
  // Some slack, so something right overhead doesn't have it spinning round.
  if (Math.abs(dx) > 40) d.dir = dx < 0 ? -1 : 1
  if (g.typing) {
    // It can't see the letters; it nods along as if it could.
    d.tilt = [2, 1, 2, 2, 1, 1, 2, 1][Math.floor(d.age / 0.9) % 8]
    return
  }
  var angle = Math.atan2(rise, Math.abs(dx)) * 180 / Math.PI
  d.tilt = angle > 50 ? 2 : angle > 18 ? 1 : angle < -6 ? -1 : 0
}

// True while it is watching something, or has just started to.
function watch(d, dt, env, rand) {
  d.bored = Math.max(0, d.bored - dt)
  var resting = d.mode === "sit" || d.mode === "stand"
  if (d.mode !== "watch") {
    if (!resting || !env.gaze || d.bored > 0 || env.still || env.away) return false
    d.posture = env.gaze.typing ? "sit" : d.mode
    set(d, "watch", LINGER)
  }
  if (env.gaze) {
    d.left = LINGER
    if (env.gaze.typing) d.posture = "sit"
    lookAt(d, env)
  }
  d.watched += dt
  var enough = d.watched > (env.gaze && env.gaze.typing ? WATCH_TYPING : WATCH_POINTER)
  if (enough) { d.watched = 0; d.bored = 40 + rand() * 50 }
  if (enough || d.left <= 0 || env.still) { choose(d, env, rand); return true }
  return true
}

// env.ledge, when there is one, is something to stand on along the bottom of
// the screen: { x0, x1, y }, y being its top.

// The stretch around each end of the ledge where the dog would be half on and
// half off, as [from, to] in x. It passes these in a hop and never stops there.
function ends(env) {
  var l = env.ledge, half = DW / 2
  if (!l || l.x1 - l.x0 < DW) return []
  return [{ lo: l.x0 - OUTSIDE - half, hi: l.x0 + INSIDE - half, inside: 1 },
          { lo: l.x1 - INSIDE - half, hi: l.x1 + OUTSIDE - half, inside: -1 }]
}

function endAt(x, env) {
  var all = ends(env)
  for (var i = 0; i < all.length; i++) if (x > all[i].lo + 0.01 && x < all[i].hi - 0.01) return all[i]
  return null
}

// Which side of an end to come out on: the way asked for, if that is on screen.
function past(end, dir, env) {
  var x = dir > 0 ? end.hi : end.lo
  if (x < 0 || x > maxX(env)) x = end.inside > 0 ? end.hi : end.lo
  return x
}

// Where to stand on the way to x: x itself, unless that is half off the ledge.
function legal(x, env) {
  x = clamp(x, 0, maxX(env))
  var end = endAt(x, env)
  return end ? clamp(past(end, x - end.lo < end.hi - x ? -1 : 1, env), 0, maxX(env)) : x
}

// The top of whatever is under the dog at x.
function groundY(x, env) {
  var all = ends(env)
  return all.length && x >= all[0].hi - 0.02 && x <= all[1].lo + 0.02 ? env.ledge.y - DH : floorY(env)
}

function startHop(d, x, env) {
  d.hop = { age: 0, x0: d.x, y0: d.y, x1: x, y1: groundY(x, env) }
}

function stepHop(d, dt, env) {
  var h = d.hop
  h.age += dt
  var t = Math.min(1, h.age / CLIMB)
  // The dock may have gone, or the screen changed, since it took off.
  h.x1 = clamp(h.x1, 0, maxX(env))
  h.y1 = groundY(h.x1, env)
  d.x = h.x0 + (h.x1 - h.x0) * t
  d.y = h.y0 + (h.y1 - h.y0) * t - 4 * t * (1 - t) * (h.y1 < h.y0 ? 34 : 14)
  if (t >= 1) { d.x = h.x1; d.y = h.y1; d.hop = null }
}

function clamp(v, lo, hi) { return Math.max(lo, Math.min(hi, v)) }

function create(env) {
  return { x: maxX(env) * 0.7, y: floorY(env), vy: 0, dir: -1, mode: "sit", left: 5,
           age: 0, target: 0, home: 0, ball: null, hearts: 0, hop: null, bone: null,
           posture: "sit", tilt: 0, watched: 0, bored: 0,
           width: env.width, height: env.height }
}

function set(d, mode, secs) { d.mode = mode; d.left = secs; d.age = 0 }

function busy(d) {
  return d.mode === "held" || d.mode === "fall" || d.mode === "chase" || d.mode === "fetch"
    || d.mode === "hunt" || d.mode === "carry"
}

// How long the view may wait before the next step, in ms.
function interval(d, env) {
  if (d.ball || d.hop || (d.bone && (d.bone.state === "in" || d.bone.state === "out")) || d.mode === "walk" || d.mode === "dash" || d.mode === "roll" || d.mode === "jump" || busy(d)) return 33
  if (d.mode === "happy" || d.mode === "scratch") return 130
  if (d.mode === "chew") return 150
  if (d.mode === "bark") return 60
  if (d.mode === "watch") return env.gaze && !env.gaze.typing ? 100 : 250
  if (d.mode === "spin" || d.mode === "trip") return 100
  if (d.mode === "beg" || d.mode === "dead") return 150
  if (d.mode === "sleep") return 1200
  return 250
}

function choose(d, env, rand) {
  var rest = d.mode === "sit" || d.mode === "stand"
  var r = rand()
  // Something small, then a long rest, so it never fidgets for long.
  if (!rest) {
    // Either way round, whichever way it was going.
    d.dir = rand() < 0.5 ? -1 : 1
    return set(d, r < 0.65 ? "sit" : "stand", 8 + rand() * 25)
  }
  if (r < 0.36 && !env.still) {
    var reach = (rand() - 0.5) * 900
    d.target = legal(d.x + reach, env)
    d.dir = d.target < d.x ? -1 : 1
    return set(d, "walk", 60)
  }
  if (r < 0.52) return set(d, "wag", 2 + rand() * 2)
  if (r < 0.65) return set(d, "sniff", 2 + rand() * 3)
  if (r < 0.76) return set(d, "scratch", 1.5 + rand() * 1.5)
  if (r > 0.86) {
    var names = Object.keys(TRICKS)
    if (trick(d, names[Math.floor(rand() * names.length) % names.length], env, rand)) return
  }
  set(d, "yawn", 1.6)
}

function trick(d, name, env, rand) {
  if (!TRICKS.hasOwnProperty(name) || env.still || env.away || busy(d) || d.ball || d.bone) return false
  if (name === "dash") {
    // Off towards the roomier side, leaving space to roll.
    d.dir = d.x < maxX(env) / 2 ? 1 : -1
    d.target = legal(d.x + d.dir * (220 + rand() * 200), env)
  }
  set(d, name, TRICKS[name])
  return true
}

// How far off the ground a jump has it, in pixels: a crouch, a leap, a landing.
function lift(d) {
  if (d.mode !== "jump") return 0
  var t = (d.age % HOP - 0.2) / 0.45
  return t > 0 && t < 1 ? 4 * t * (1 - t) * 52 : 0
}

function runTo(d, tx, speed, dt) {
  var gap = tx - d.x
  if (Math.abs(gap) > 1) d.dir = gap < 0 ? -1 : 1
  if (Math.abs(gap) <= speed * dt) { d.x = tx; return true }
  d.x += d.dir * speed * dt
  return false
}

// The top of whatever is under a small thing whose middle is at x.
function under(x, env) {
  var l = env.ledge
  return l && x > l.x0 && x < l.x1 ? l.y : env.height
}

// Beams a bone in a little way off. False if the dog has something else on.
function sendBone(d, env, rand) {
  if (env.still || env.away || busy(d) || d.ball || d.bone || d.hop || d.mode === "sleep" || d.mode === "bark"
      || TRICKS.hasOwnProperty(d.mode) || d.mode === "trip" || d.mode === "roll") return false
  var middle = d.x + DW / 2, far = 160 + rand() * 260, way = rand() < 0.5 ? -1 : 1
  function room(way) { return way < 0 ? middle - BONEW : env.width - BONEW - middle }
  if (room(way) < far) way = -way
  if (room(way) < 160) return false
  var x = middle + way * Math.min(far, room(way)) - BONEW / 2
  d.bone = { x: clamp(x, 0, env.width - BONEW), y: 0, state: "in", age: 0 }
  d.bone.y = under(d.bone.x + BONEW / 2, env) - BONEH
  d.dir = way
  d.home = d.x
  set(d, "notice", BEAM)
  return true
}

// How much of the bone is here.
function boneBeam(d) {
  var b = d.bone
  return !b ? 0 : b.state === "in" ? clamp(b.age / BEAM, 0, 1) : b.state === "out" ? clamp(1 - b.age / BEAM, 0, 1) : 1
}

function stepBone(d, dt, env) {
  var b = d.bone
  if (!b) return
  b.age += dt
  // Between its paws, where it is chewed and where it is left.
  if (b.state === "held") b.x = clamp(d.x + DW / 2 + d.dir * 30 - BONEW / 2, 0, Math.max(0, env.width - BONEW))
  // The dog was picked up, or thought of something else.
  if ((b.state === "here" || b.state === "held") && d.mode !== "hunt" && d.mode !== "carry" && d.mode !== "chew") {
    b.state = "out"
    b.age = 0
  }
  b.x = clamp(b.x, 0, Math.max(0, env.width - BONEW))
  b.y = b.state === "held" ? d.y + DH - BONEH : under(b.x + BONEW / 2, env) - BONEH
  if (b.state === "in" && b.age >= BEAM) b.state = "here"
  if (b.state === "out" && b.age >= BEAM) d.bone = null
}

function stepBall(d, dt, env) {
  var b = d.ball
  if (!b || b.carried) return
  var ground = under(b.x + BALL / 2, env) - BALL
  b.vy += GRAVITY * dt
  b.x += b.vx * dt
  b.y += b.vy * dt
  if (b.x < 0 || b.x > env.width - BALL) { b.vx = -b.vx * 0.6; b.x = clamp(b.x, 0, Math.max(0, env.width - BALL)) }
  if (b.y >= ground) {
    b.y = ground
    b.vy = b.vy > 120 ? -b.vy * 0.55 : 0
    b.vx *= b.vy === 0 ? Math.max(0, 1 - 4 * dt) : 0.75
    if (Math.abs(b.vx) < 6) b.vx = 0
  }
}

function step(d, dt, env, rand) {
  stepBall(d, dt, env)
  stepBone(d, dt, env)
  // Whatever it was doing waits while it hops.
  if (d.hop) return stepHop(d, dt, env)
  d.age += dt
  d.left -= dt
  d.x = clamp(d.x, 0, maxX(env))
  if (d.mode !== "held" && d.mode !== "fall") {
    var end = endAt(d.x, env), ground = groundY(d.x, env)
    if (end) {
      var moving = d.mode === "walk" || d.mode === "dash" || d.mode === "chase" || d.mode === "fetch"
        || d.mode === "hunt" || d.mode === "carry"
      return startHop(d, past(end, moving ? d.dir : end.inside, env), env)
    }
    // A step this small is the screen changing size, not something to climb.
    if (Math.abs(d.y - ground) > 8 && env.width === d.width && env.height === d.height) return startHop(d, d.x, env)
    d.y = ground
  }
  d.width = env.width
  d.height = env.height

  if (d.mode === "held") return
  if (d.mode === "fall") {
    d.vy += GRAVITY * dt
    d.y += d.vy * dt
    var top = groundY(d.x, env)
    // Let go in front of the ledge, it is left low and climbs up.
    if (d.y >= top) { if (d.y - top < 40) d.y = top; d.vy = 0; set(d, "wag", 1.5) }
    return
  }
  if (d.mode === "chase") {
    if (!d.ball) return set(d, "stand", 3)
    var b = d.ball
    // Stand so the mouth, not the middle, meets the ball.
    var side = b.x + BALL / 2 < d.x + DW / 2 ? -1 : 1
    var want = legal(b.x + BALL / 2 - DW / 2 - side * 36, env)
    var there = runTo(d, want, RUN, dt)
    if (there && b.vy === 0 && Math.abs(b.vx) < 60) { b.carried = true; set(d, "fetch", 60) }
    return
  }
  if (d.mode === "fetch") {
    if (runTo(d, legal(d.home, env), RUN * 0.8, dt)) { d.ball = null; pet(d) }
    return
  }

  if (d.mode === "notice") {
    // Wagging at it as it comes, and again as it goes.
    if (d.bone && d.bone.state === "here") return set(d, "hunt", 60)
    if (!d.bone) choose(d, env, rand)
    return
  }
  if (d.mode === "hunt") {
    if (!d.bone) return set(d, "stand", 3)
    var at = d.bone.x + BONEW / 2, from = at < d.x + DW / 2 ? -1 : 1
    if (runTo(d, legal(at - DW / 2 - from * 36, env), RUN * 0.8, dt)) { d.bone.state = "held"; set(d, "carry", 60) }
    return
  }
  if (d.mode === "carry") {
    if (runTo(d, legal(d.home, env), RUN * 0.45, dt)) set(d, "chew", CHEW)
    return
  }
  if (d.mode === "chew") {
    if (d.left <= 0) { if (d.bone) { d.bone.state = "out"; d.bone.age = 0 } set(d, "notice", BEAM) }
    return
  }

  if (env.away) {
    if (d.mode !== "sleep" && (d.mode !== "yawn" || d.left <= 0)) {
      if (d.mode === "yawn") set(d, "sleep", 0)
      else set(d, "yawn", 1.6)
    }
    return
  }
  if (d.mode === "sleep") return set(d, "wag", 3)
  if (watch(d, dt, env, rand)) return
  if (d.mode === "dash") {
    if (runTo(d, legal(d.target, env), RUN, dt)) set(d, "trip", 0.3)
    return
  }
  if (d.mode === "trip") {
    d.x = clamp(d.x + d.dir * 90 * dt, 0, maxX(env))
    if (d.left <= 0) set(d, "roll", ROLL)
    return
  }
  if (d.mode === "roll") {
    d.x = clamp(d.x + d.dir * 170 * Math.max(0, d.left / ROLL) * dt, 0, maxX(env))
    if (d.left <= 0) set(d, "wag", 2)
    return
  }
  if (d.mode === "walk") {
    if (env.still || runTo(d, legal(d.target, env), WALK, dt)) choose(d, env, rand)
    return
  }
  if (d.left <= 0) choose(d, env, rand)
}

function pet(d) {
  if (d.mode === "chew") { d.hearts++; return }
  if (busy(d) && d.mode !== "fetch") return
  d.hearts++
  set(d, "happy", 2)
}

// Two barks. False if it is asleep or has its paws full.
function bark(d, env) {
  if (env.away || busy(d) || d.ball || d.bone || d.mode === "sleep" || d.mode === "bark") return false
  set(d, "bark", 1.2)
  return true
}

// When the latest notification in the shell's list arrived, in seconds; 0 if none.
function newest(text) {
  var rows
  try { rows = JSON.parse(text) } catch (e) { return 0 }
  if (!Array.isArray(rows)) return 0
  return rows.reduce(function(max, row) {
    var ts = row ? Number(row.ts) : 0
    return isFinite(ts) ? Math.max(max, ts) : max
  }, 0)
}

function grab(d) { d.ball = null; d.hop = null; d.vy = 0; set(d, "held", 0) }
function moveTo(d, x, y, env) { d.x = clamp(x, 0, maxX(env)); d.y = clamp(y, 0, floorY(env)) }
function release(d) { if (d.mode === "held") { d.vy = 0; set(d, "fall", 0) } }

function throwBall(d, env, rand) {
  if (busy(d) || d.ball || d.bone) return
  // Towards whichever side has more room.
  var way = d.x + DW / 2 < env.width / 2 ? 1 : -1
  d.dir = way
  d.home = d.x
  d.ball = { x: clamp(d.x + DW / 2 + way * 20, 0, Math.max(0, env.width - BALL)), y: d.y,
             vx: way * (380 + rand() * 260), vy: -620, carried: false }
  set(d, "chase", 60)
}

// Which animation, and which of its frames, to show.
function pose(d) {
  function f(anim, fps, n) { return { anim: anim, frame: Math.floor(d.age * fps) % n } }
  if (d.hop && d.mode !== "sleep") return { anim: "jump", frame: 1 }
  switch (d.mode) {
  case "walk": return f("walk", 7, 4)
  case "chase": case "fetch": case "hunt": return f("run", 8, 2)
  case "carry": return f("walk", 11, 4)
  case "notice": return f("wag", 6, 4)
  // Gnaws for a bit, then stops to look at it.
  case "chew": return { anim: "chew", frame: d.age % 4 > 3.2 ? 0 : Math.floor(d.age * 5) % 2 }
  case "wag": return f("wag", 4, 4)
  case "sniff": return f("sniff", 2, 2)
  case "scratch": return f("scratch", 7.5, 2)
  case "yawn": return f("yawn", 1.5, 2)
  case "sleep": return f("sleep", 0.8, 2)
  case "happy": return f("happy", 7.5, 2)
  case "watch":
    return { anim: d.posture === "stand" ? "watchstand" : "watchsit", frame: d.tilt + 1 + (d.age % 5 > 4.8 ? 4 : 0) }
  case "beg": return f("beg", 4, 2)
  case "spin": return f("spin", 9, 4)
  case "dash": return f("run", 8, 2)
  case "trip": return { anim: "trip", frame: 0 }
  // Fast at first, then slowing to a stop the right way up.
  case "roll": return { anim: "roll", frame: Math.floor(8 * (1 - Math.pow(clamp(d.left / ROLL, 0, 1), 2))) % 4 }
  case "jump": return { anim: "jump", frame: lift(d) > 0 ? 1 : 0 }
  // Rolls over, lies there with the odd twitch, rolls back.
  case "dead":
    if (d.age < 0.3) return { anim: "roll", frame: 1 }
    if (d.left < 0.3) return { anim: "roll", frame: 3 }
    return { anim: "dead", frame: d.age % 1.9 > 1.6 ? 1 : 0 }
  case "bark": return { anim: "bark", frame: d.age < 1 && d.age % 0.5 < 0.25 ? 1 : 0 }
  case "held": return f("held", 4, 2)
  case "fall": return { anim: "held", frame: 0 }
  // A short blink every few seconds.
  case "sit": return { anim: "sit", frame: d.age % 5 > 4.7 ? 1 : 0 }
  default: return { anim: "stand", frame: d.age % 5 > 4.7 ? 1 : 0 }
  }
}
