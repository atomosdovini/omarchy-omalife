.pragma library
// The roaming path: one number, `u`, runs down the left wall, along the bottom
// and up the right wall. W and H are how far the sprite's box can travel
// across and up, so 0..H is the left wall, H..H+W the floor, H+W..2H+W the
// right wall. Pure functions; `rnd` returns 0..1 like Math.random.

function clamp(v, lo, hi) { return Math.max(lo, Math.min(hi, v)) }

function side(u, W, H) { return u < H ? "left" : u > H + W ? "right" : "floor" }

// Top left of the sprite's box, and the angle that puts its feet on the surface.
function place(u, W, H) {
  u = clamp(u, 0, 2 * H + W)
  if (u < H) return { x: 0, y: u, angle: 90 }
  if (u > H + W) return { x: W, y: 2 * H + W - u, angle: -90 }
  return { x: u - H, y: H, angle: 0 }
}

// The closest spot on the path to a dragged box.
function nearest(x, y, W, H) {
  x = clamp(x, 0, W); y = clamp(y, 0, H)
  var floor = H - y
  if (floor <= x && floor <= W - x) return H + x
  return x <= W - x ? y : 2 * H + W - y
}

// Where to go next, and how. Rolling stays on the floor and covers whole turns
// (`lap` px each) so it ends on its feet; walls are always walked.
function next(u, W, H, lap, rnd) {
  var at = side(u, W, H)
  if (at !== "floor") {
    var left = at === "left"
    if (rnd() < 0.35) return { mode: "walk", to: climb(left, W, H, rnd) }
    var inward = W * (0.1 + rnd() * 0.6)
    return { mode: "walk", to: left ? H + inward : H + W - inward }
  }
  if (rnd() < 0.35) return { mode: "walk", to: climb(rnd() < 0.5, W, H, rnd) }
  // off to the farther side, anywhere from its middle to the very edge
  var x = u - H
  var span = 0.5 + rnd() * 0.5
  var to = x > W / 2 ? W / 2 * (1 - span) : W / 2 * (1 + span)
  var laps = Math.floor(Math.abs(to - x) / lap)
  if (laps < 1 || rnd() < 0.5) return { mode: "walk", to: H + to }
  return { mode: "roll", to: u + (to > x ? 1 : -1) * laps * lap }
}
function climb(left, W, H, rnd) {
  var up = H * (0.2 + rnd() * 0.65)
  return left ? H - up : H + W + up
}

// Milliseconds between moves: 2 to 25 seconds, more often short than long.
function rest(rnd) { var r = rnd(); return Math.round(2000 + r * r * 23000) }

// ---- other screens. Screens are { name, x, y, width, height }.

// Which way b lies from a: left, right, up, down, or "" when they overlap.
function direction(a, b) {
  if (b.x >= a.x + a.width) return "right"
  if (b.x + b.width <= a.x) return "left"
  if (b.y >= a.y + a.height) return "down"
  if (b.y + b.height <= a.y) return "up"
  return ""
}
// The closest screen each way, as [{ name, dir }].
function neighbours(from, screens) {
  var best = {}
  for (var i = 0; i < screens.length; i++) {
    var b = screens[i], dir = b.name === from.name ? "" : direction(from, b)
    if (!dir) continue
    var dx = b.x + b.width / 2 - from.x - from.width / 2, dy = b.y + b.height / 2 - from.y - from.height / 2
    var far = dx * dx + dy * dy
    if (!best[dir] || far < best[dir].far) best[dir] = { name: b.name, far: far }
  }
  return Object.keys(best).map(function (d) { return { name: best[d].name, dir: d } })
}
// How to leave: sideways along the floor, up or down along a wall. `edge` is
// where to walk first, (dx, dy) the way out, `foot` how far up a wall its
// bottom end counts from (just enough to still be on the wall).
function leave(dir, u, W, H, foot, rnd) {
  if (dir === "left") return { edge: H, dx: -1, dy: 0, left: true }
  if (dir === "right") return { edge: H + W, dx: 1, dy: 0, left: false }
  var at = side(u, W, H)
  var left = at === "floor" ? rnd() < 0.5 : at === "left"
  return { edge: wallEnd(left, dir === "up", W, H, foot), dx: 0, dy: dir === "up" ? -1 : 1, left: left }
}
// Which way along the path `leave` goes: 1 or -1.
function heading(way) { return way.dx || (way.left ? way.dy : -way.dy) }
// Where it comes in on the other screen, having left by `dir`.
function enter(dir, left, W, H, foot) {
  if (dir === "left") return H + W
  if (dir === "right") return H
  return wallEnd(left, dir === "down", W, H, foot)
}
function wallEnd(left, top, W, H, foot) {
  if (top) return left ? 0 : 2 * H + W
  return left ? H - foot : H + W + foot
}

// ---- carried by hand from screen to screen, in desktop coordinates. Screens
// here also have `inset`, what bars take up: [left, top, right, bottom].

function covers(s, px, py) { return px >= s.x && px < s.x + s.width && py >= s.y && py < s.y + s.height }

// The screen under a point, or the closest one.
function screenAt(px, py, screens) {
  var best = null, least = Infinity
  for (var i = 0; i < screens.length; i++) {
    var s = screens[i]
    if (covers(s, px, py)) return s
    var dx = Math.max(s.x - px, 0, px - s.x - s.width), dy = Math.max(s.y - py, 0, py - s.y - s.height)
    if (dx * dx + dy * dy < least) { least = dx * dx + dy * dy; best = s }
  }
  return best
}

// Where a box held at (x, y) by a pointer at (px, py) ends up: it may hang over
// a side with another screen beyond, and stops at any other.
function carry(x, y, size, px, py, screens) {
  var s = screenAt(px, py, screens)
  if (!s) return { x: x, y: y, name: "" }
  function open(qx, qy) { return screens.some(function (o) { return o !== s && covers(o, qx, qy) }) }
  if (!open(s.x + s.width + 1, py)) x = Math.min(x, s.x + s.width - s.inset[2] - size)
  if (!open(s.x - 1, py)) x = Math.max(x, s.x + s.inset[0])
  if (!open(px, s.y + s.height + 1)) y = Math.min(y, s.y + s.height - s.inset[3] - size)
  if (!open(px, s.y - 1)) y = Math.max(y, s.y + s.inset[1])
  return { x: x, y: y, name: s.name }
}
