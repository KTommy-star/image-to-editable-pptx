// Clip each oriented contour to a half-plane. The clipped portions
// retain their winding so that letters with holes remain hollow.
function clip(path, axis, limit, sign) {
  const out = []
  let x = path.at(-2),
    y = path.at(-1)
  let d = sign * ((axis ? y : x) - limit)
  for (let i = 0; i < path.length; i += 2) {
    const nx = path[i],
      ny = path[i + 1],
      next = sign * ((axis ? ny : nx) - limit)
    if (next * d < 0) {
      const t = d / (d - next)
      out.push(x + (nx - x) * t, y + (ny - y) * t)
    }
    if (next >= 0) out.push(nx, ny)
    d = next
    x = nx
    y = ny
  }
  return out
}

function piece(o, paths) {
  let left = 1,
    right = 0,
    top = 1,
    bottom = 0,
    area = 0
  for (const path of paths) {
    for (let i = 0; i < path.length; i += 2) {
      const x = path[i],
        y = path[i + 1],
        j = (i + 2) % path.length
      left = Math.min(left, x)
      top = Math.min(top, y)
      right = Math.max(right, x)
      bottom = Math.max(bottom, y)
      area += x * path[j + 1] - y * path[j]
    }
  }
  const w = (right - left) * o.w,
    h = (bottom - top) * o.h
  if (w < 1 || h < 1 || Math.abs(area) * o.w * o.h < 1) return null
  return {
    type: 'vector',
    x: o.x + left * o.w,
    y: o.y + top * o.h,
    w,
    h,
    fill: o.fill,
    stroke: o.stroke,
    weight: o.weight,
    transparent: o.transparent,
    paths: paths.map((path) =>
      path.map((v, i) => (i % 2 ? (v - top) / (bottom - top) : (v - left) / (right - left))),
    ),
  }
}

export function separate(o, box) {
  if (o?.type !== 'vector') return null
  let inside = o.paths
  const outside = []
  for (const [axis, limit, sign] of [
    [0, (box.x - o.x) / o.w, 1],
    [0, (box.x + box.w - o.x) / o.w, -1],
    [1, (box.y - o.y) / o.h, 1],
    [1, (box.y + box.h - o.y) / o.h, -1],
  ]) {
    const keep = []
    for (const path of inside) {
      const a = clip(path, axis, limit, sign),
        b = clip(path, axis, limit, -sign)
      if (a.length >= 6) keep.push(a)
      if (b.length >= 6) outside.push(b)
    }
    inside = keep
  }
  const a = piece(o, outside),
    b = piece(o, inside)
  return a && b ? [a, b] : null
}
