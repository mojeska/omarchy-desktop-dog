const test = require("node:test"), assert = require("node:assert"), fs = require("fs"), vm = require("vm")
function load() {
  const c = vm.createContext({ Math })
  vm.runInContext(fs.readFileSync(__dirname + "/../Brain.js", "utf8").replace(".pragma library", ""), c)
  return c
}
const B = load()
function rng(seed) { return () => (seed = (seed * 16807) % 2147483647) / 2147483647 }
const env = (o) => Object.assign({ width: 1280, height: 800, away: false, still: false }, o)
const floor = 800 - B.DH
function run(d, e, secs, r, each) {
  for (let t = 0; t < secs;) { const dt = B.interval(d, e) / 1000; B.step(d, dt, e, r); t += dt; if (each) each(d) }
}

test("an hour alone: stays on the floor, on screen, and does everything", () => {
  const d = B.create(env()), seen = new Set(); let moving = 0, total = 0
  run(d, env(), 3600, rng(7), d => {
    seen.add(d.mode); total++
    assert.ok(d.x >= 0 && d.x <= 1280 - B.DW, "x " + d.x); assert.equal(d.y, floor)
  })
  for (const m of ["stand", "sit", "walk", "wag", "sniff", "scratch", "yawn"]) assert.ok(seen.has(m), m)
  assert.ok(!seen.has("sleep"))
})
test("mostly rests rather than walks", () => {
  const d = B.create(env()); let walk = 0
  for (let t = 0; t < 3600;) { const dt = B.interval(d, env()) / 1000; if (d.mode === "walk") walk += dt; B.step(d, dt, env(), rng(t + 3)); t += dt }
  assert.ok(walk < 3600 * 0.4, "walked " + walk)
})
test("petting: happy, one heart, then calms down", () => {
  const d = B.create(env()); B.pet(d); assert.equal(d.mode, "happy"); assert.equal(d.hearts, 1)
  run(d, env(), 4, rng(1)); assert.notEqual(d.mode, "happy")
})
test("held stays where it is put; released falls to the floor", () => {
  const d = B.create(env()); B.grab(d); B.moveTo(d, 300, 100, env())
  run(d, env(), 5, rng(1)); assert.equal(d.mode, "held"); assert.equal(d.y, 100)
  B.release(d); assert.equal(d.mode, "fall")
  run(d, env(), 3, rng(1)); assert.equal(d.y, floor)
})
test("cannot be dragged off screen", () => {
  const d = B.create(env()); B.grab(d); B.moveTo(d, -500, 5000, env())
  assert.equal(d.x, 0); assert.equal(d.y, floor)
})
for (const x of [0, 600, 1200]) test("fetches a ball thrown from x=" + x, () => {
  const d = B.create(env()); d.x = x; B.throwBall(d, env(), rng(5)); assert.ok(d.ball)
  let carried = false
  run(d, env(), 25, rng(5), d => { if (d.ball) { carried = carried || d.ball.carried; assert.ok(d.ball.x >= 0 && d.ball.x <= 1280) } })
  assert.ok(carried); assert.equal(d.ball, null); assert.equal(d.hearts, 1); assert.ok(d.x < 1280 - B.DW + 1)
})
test("picked up mid-fetch: the ball goes away", () => {
  const d = B.create(env()); B.throwBall(d, env(), rng(5)); run(d, env(), 0.5, rng(5)); B.grab(d)
  assert.equal(d.ball, null); assert.equal(d.mode, "held")
})
test("sleeps when away, stays asleep, perks up on return", () => {
  const d = B.create(env()), a = env({ away: true }); run(d, a, 60, rng(2)); assert.equal(d.mode, "sleep")
  run(d, a, 3600, rng(2)); assert.equal(d.mode, "sleep"); assert.ok(B.interval(d, a) >= 1000)
  B.step(d, 0.1, env(), rng(2)); assert.equal(d.mode, "wag")
})
test("away mid-fetch: finishes the fetch, then sleeps", () => {
  const d = B.create(env()); B.throwBall(d, env(), rng(5)); run(d, env({ away: true }), 60, rng(5))
  assert.equal(d.ball, null); assert.equal(d.mode, "sleep")
})
test("screen shrinks: comes back on screen and to the new floor", () => {
  const d = B.create(env()); d.x = 1200; const s = env({ width: 800, height: 600 })
  run(d, s, 5, rng(3)); assert.ok(d.x <= 800 - B.DW); assert.equal(d.y, 600 - B.DH)
})
test("animations off: never wanders", () => {
  const d = B.create(env()), s = env({ still: true }), x = d.x; run(d, s, 1800, rng(9)); assert.equal(d.x, x)
})
test("ticks are slow at rest, smooth when moving", () => {
  const d = B.create(env()); d.mode = "sit"; assert.ok(B.interval(d, env()) >= 200)
  d.mode = "walk"; assert.ok(B.interval(d, env()) <= 34)
})
test("barks twice at a notification, then settles", () => {
  const d = B.create(env()); assert.equal(B.bark(d, env()), true); assert.equal(d.mode, "bark")
  let open = 0, was = 0
  for (let t = 0; t < 1.2; t += 0.02) { const f = B.pose(d).frame; if (d.mode === "bark" && f && !was) open++; was = f; B.step(d, 0.02, env(), rng(4)) }
  assert.equal(open, 2); run(d, env(), 2, rng(4)); assert.notEqual(d.mode, "bark")
})
test("doesn't bark when asleep, away, held, fetching or already barking", () => {
  for (const m of ["sleep", "held", "fall", "chase", "fetch", "bark"]) { const d = B.create(env()); d.mode = m; assert.equal(B.bark(d, env()), false, m); assert.equal(d.mode, m) }
  assert.equal(B.bark(B.create(env()), env({ away: true })), false)
})
test("newest notification time: tolerates junk", () => {
  assert.equal(B.newest('[{"ts":5},{"ts":9.5},{"ts":7}]'), 9.5)
  for (const t of ["", "[]", "{}", "null", "[null]", '[{"ts":"x"}]', "[{\"ts\":"]) assert.equal(B.newest(t), 0, t)
})
const TRICKS = ["dead", "beg", "spin", "dash", "jump"]
test("does every trick by itself now and then, always on screen", () => {
  const d = B.create(env()), seen = new Set(); let tricks = 0, total = 0
  for (let t = 0; t < 4 * 3600;) {
    const dt = B.interval(d, env()) / 1000; const m = d.mode; seen.add(m); total += dt
    if ([...TRICKS, "roll", "trip"].includes(m)) tricks += dt
    B.step(d, dt, env(), tricks_rng); t += dt
    assert.ok(d.x >= 0 && d.x <= 1280 - B.DW)
  }
  for (const m of [...TRICKS, "trip", "roll"]) assert.ok(seen.has(m), m)
  assert.ok(tricks / total < 0.15, "too showy: " + tricks / total)
})
const tricks_rng = rng(11)
for (const x of [0, 5, 600, 1188]) test("runs, trips, rolls and gets up, from x=" + x, () => {
  const d = B.create(env()); d.x = x; assert.equal(B.trick(d, "dash", env(), rng(3)), true)
  const order = []; let at = {}
  run(d, env(), 7, rng(3), d => { if (order.at(-1) !== d.mode) { order.push(d.mode); at[d.mode] = d.x }; assert.ok(d.x >= 0 && d.x <= 1280 - B.DW) })
  assert.deepEqual(order.slice(0, 4), ["dash", "trip", "roll", "wag"]); assert.ok(Math.abs(at.wag - x) > 150, "went " + (at.wag - x))
})
test("jumping leaves the ground and lands again", () => {
  const d = B.create(env()); B.trick(d, "jump", env(), rng(3)); let top = 0
  run(d, env(), 3, rng(3), d => { const h = B.lift(d); assert.ok(h >= 0); top = Math.max(top, h) })
  assert.ok(top > 30 && top < 90); assert.equal(B.lift(d), 0)
})
test("every trick ends by itself, and petting ends it early", () => {
  for (const m of TRICKS) {
    const d = B.create(env()); B.trick(d, m, env(), rng(3)); run(d, env(), 10, () => 0.99); assert.ok(!TRICKS.includes(d.mode), m)
    const e = B.create(env()); B.trick(e, m, env(), rng(3)); B.pet(e); assert.equal(e.mode, "happy")
  }
})
test("refuses unknown tricks, and tricks while busy, away or with animations off", () => {
  const d = B.create(env()); assert.equal(B.trick(d, "fly", env(), rng(3)), false)
  assert.equal(B.trick(d, "jump", env({ away: true }), rng(3)), false)
  assert.equal(B.trick(d, "jump", env({ still: true }), rng(3)), false)
  B.grab(d); assert.equal(B.trick(d, "jump", env(), rng(3)), false)
})
test("every pose exists in the sprite sheet", () => {
  const c = vm.createContext({}); vm.runInContext(fs.readFileSync(__dirname + "/../Frames.js", "utf8").replace(".pragma library", ""), c)
  assert.equal(c.W * B.SCALE, B.DW); assert.equal(c.H * B.SCALE, B.DH)
  for (const mode of ["held","fall","chase","fetch","walk","wag","sniff","scratch","yawn","sleep","happy","bark","sit","stand","trip","roll",...TRICKS])
    for (let age = 0; age < 12; age += 0.05) { const p = B.pose({ mode, age, left: 12 - age }); assert.ok(c.ANIMS[p.anim] && c.ANIMS[p.anim][p.frame], mode + JSON.stringify(p)) }
})
// The dock: a ledge along the bottom of the screen that comes and goes.
const dock = { x0: 440, x1: 840, y: 746 }, docked = (o) => env(Object.assign({ ledge: dock }, o)), top = dock.y - B.DH
const mid = (d) => d.x + B.DW / 2, overDock = (d) => mid(d) > dock.x0 - 27 && mid(d) < dock.x1 + 27
test("dock appears underneath: hops on top; dock goes: hops down", () => {
  const d = B.create(env()); d.x = 600; d.left = 100; let peak = d.y
  run(d, docked(), 1, rng(2), d => { peak = Math.min(peak, d.y) })
  assert.equal(d.y, top); assert.ok(peak < top - 5, "an arc, not a slide"); assert.equal(d.mode, "sit")
  run(d, env(), 1, rng(2)); assert.equal(d.y, floor)
})
test("dock appears beside it: stays put", () => {
  const d = B.create(env()); d.x = 100; d.left = 100; run(d, docked(), 1, rng(2)); assert.equal(d.y, floor); assert.equal(d.x, 100)
})
test("walks up, over and down the far side", () => {
  for (const [from, to] of [[100, 1100], [1100, 100]]) {
    const d = B.create(env()); d.x = from; d.mode = "walk"; d.target = to; d.dir = to > from ? 1 : -1; let on = 0, infront = 0
    for (let t = 0; t < 40 && d.mode === "walk"; t += 0.033) { B.step(d, 0.033, docked(), rng(2)); if (!d.hop) { if (d.y === top) on++; else if (overDock(d)) infront++ } }
    assert.ok(on > 100); assert.ok(infront <= 2, "in front " + infront); assert.ok(Math.abs(d.x - to) < 2)
  }
})
test("hours with the dock out: never settles in front of it, never stuck hopping", () => {
  const d = B.create(env()), r = rng(21); let hops = 0, was = false
  run(d, docked(), 4 * 3600, r, d => {
    if (d.hop && !was) hops++; was = !!d.hop
    if (!d.hop && ["sit", "stand", "wag", "beg", "dead"].includes(d.mode) && d.age > 0.3) assert.equal(d.y, overDock(d) ? top : floor, d.mode + " " + d.x)
    assert.ok(d.x >= 0 && d.x <= 1280 - B.DW)
  })
  assert.ok(hops > 10 && hops < 2000, "hops " + hops)
})
for (let x = 0; x <= 1188; x += 54) test("fetches with the dock out, from x=" + x, () => {
  for (let s = 1; s < 12; s++) { const d = B.create(env()); d.x = x; run(d, docked(), 1, rng(s)); B.throwBall(d, docked(), rng(s)); assert.ok(d.ball); run(d, docked(), 25, rng(s)); assert.equal(d.ball, null, "seed " + s) }
})
test("dropped above the dock lands on it; dropped in front climbs up", () => {
  for (const y of [100, floor]) { const d = B.create(env()); B.grab(d); B.moveTo(d, 600, y, docked()); B.release(d); run(d, docked(), 2, rng(1)); assert.equal(d.y, top) }
})
test("a dock as wide as the screen, or coming and going, does no harm", () => {
  const wide = env({ ledge: { x0: 5, x1: 1275, y: 746 } }), d = B.create(env()), r = rng(8)
  for (let i = 0; i < 400; i++) { run(d, i % 2 ? wide : env(), 3, r); assert.ok(d.x >= 0 && d.x <= 1280 - B.DW && d.y <= floor) }
})
test("asleep when the dock moves: stays asleep", () => {
  const d = B.create(env()); d.x = 600; run(d, env({ away: true }), 60, rng(2)); run(d, docked({ away: true }), 3, rng(2)); assert.equal(d.mode, "sleep"); assert.equal(d.y, top)
})
test("sits facing either way", () => {
  const d = B.create(env()), n = { "-1": 0, 1: 0 }; let was = ""
  run(d, env(), 4 * 3600, rng(5), d => { if (d.mode === "sit" && was !== "sit") n[d.dir]++; was = d.mode })
  assert.ok(Math.min(n[-1], n[1]) > 0.35 * (n[-1] + n[1]), JSON.stringify(n))
})
