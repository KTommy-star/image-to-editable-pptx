// Detect connected, nearly uniform regions at preview resolution. This keeps the
// analysis linear in image area and excludes tiny glyph fragments and noise.
export const hex = (r, g, b) =>
  '#' + [r, g, b].map((v) => Math.round(v).toString(16).padStart(2, '0')).join('')
const rgb = (color) => [1, 3, 5].map((pos) => parseInt(color.slice(pos, pos + 2), 16))
const distance = (a, r, g, b) => Math.max(Math.abs(a[0] - r), Math.abs(a[1] - g), Math.abs(a[2] - b))

export function dominant(data, w, h, border = true) {
  const counts = new Map()
  let best = 0,
    color = '#ffffff'
  const step = Math.max(1, Math.floor(Math.min(w, h) / 150))
  const test = (i) => {
    if (data[i + 3] < 128) return
    const key = (data[i] >> 3) * 1024 + (data[i + 1] >> 3) * 32 + (data[i + 2] >> 3)
    const count = (counts.get(key) || 0) + 1
    counts.set(key, count)
    if (count > best) {
      color = hex(data[i], data[i + 1], data[i + 2])
      best = count
    }
  }
  if (border) {
    for (let x = 0; x < w; x += step) {
      test(x * 4)
      test(((h - 1) * w + x) * 4)
    }
    for (let y = 0; y < h; y += step) {
      test(4 * y * w)
      test(4 * (y * w + w - 1))
    }
  } else for (let i = 0; i < data.length; i += 4 * step) test(i)
  return color
}

export function shapes({ data, width: w, height: h }, scale) {
  const bg = dominant(data, w, h)
  const back = rgb(bg)
  const n = w * h,
    seen = new Uint8Array(n),
    queue = new Int32Array(n)
  const objects = []
  let r, g, b, tail
  function push(k) {
    if (seen[k]) return
    const p = k * 4
    if (Math.abs(r - data[p]) > 15 || Math.abs(g - data[p + 1]) > 15 || Math.abs(b - data[p + 2]) > 15) return
    queue[tail++] = k
    seen[k] = 1
  }
  for (let seed = 0; seed < n; seed++) {
    if (seen[seed]) continue
    const at = seed * 4
    r = data[at]
    g = data[at + 1]
    b = data[at + 2]
    if (distance(back, r, g, b) < 14) continue
    let x0 = w,
      y0 = h,
      x1 = 0,
      y1 = 0
    tail = 0
    push(seed)
    for (let j = 0; j < tail; j++) {
      const idx = queue[j]
      const x = idx % w,
        y = Math.floor(idx / w)
      x0 = Math.min(x, x0)
      x1 = Math.max(x, x1)
      y0 = Math.min(y, y0)
      y1 = Math.max(y, y1)
      if (x) push(idx - 1)
      if (x < w - 1) push(idx + 1)
      if (y) push(idx - w)
      if (y < h - 1) push(idx + w)
    }
    if (tail < 24) continue
    const bw = x1 - x0 + 1,
      bh = y1 - y0 + 1,
      area = bw * bh,
      ratio = tail / area
    if (area > n * 0.95) continue
    const sample = (fx, fy) => {
      const p = 4 * ((y0 + Math.round(fy * (bh - 1))) * w + x0 + Math.round(fx * (bw - 1)))
      return Math.abs(r - data[p]) < 19 && Math.abs(g - data[p + 1]) < 19 && Math.abs(b - data[p + 2]) < 19
    }
    let type,
      weight = 0,
      transparent = false
    if (
      Math.max(bw, bh) >= Math.min(w, h) * 0.085 &&
      Math.max(bw, bh) / Math.min(bw, bh) > 8 &&
      ratio > 0.95 &&
      Math.min(bw, bh) <= Math.max(4, Math.min(w, h) * 0.02)
    ) {
      type = 'line'
      weight = Math.max(1, Math.round(Math.min(bw, bh) * scale))
    } else {
      if (area < Math.max(180, n * 0.0015) || Math.min(bw, bh) < 10) continue
      const corners = [
        [0.05, 0.05],
        [0.95, 0.05],
        [0.05, 0.95],
        [0.95, 0.95],
      ].filter(([x, y]) => sample(x, y)).length
      const sides = [
        [0.5, 0.02],
        [0.5, 0.98],
        [0.02, 0.5],
        [0.98, 0.5],
      ].filter(([x, y]) => sample(x, y)).length
      if (ratio > 0.78 && corners >= 3 && sides >= 3) type = 'rect'
      else if (ratio > 0.835 && sides === 4) type = 'roundRect'
      else if (
        ratio > 0.58 &&
        ratio < 0.84 &&
        corners === 0 &&
        sides === 4 &&
        sample(0.24, 0.25) &&
        sample(0.77, 0.72)
      )
        type = 'ellipse'
      else if (
        ratio < 0.36 &&
        area > n * 0.003 &&
        sample(0.5, 0) &&
        sample(0.5, 1) &&
        sample(0, 0.5) &&
        sample(1, 0.5) &&
        sample(0.1, 0) &&
        sample(0.9, 1)
      ) {
        type = sample(0, 0) ? 'rect' : 'roundRect'
        transparent = true
        weight = Math.max(1, Math.round((tail * scale) / (bw + bh) / 2))
      } else continue
    }
    const color = hex(r, g, b)
    const obj = {
      type,
      x: Math.round(x0 * scale),
      y: Math.round(y0 * scale),
      w: Math.max(1, Math.round(bw * scale)),
      h: Math.max(1, Math.round(bh * scale)),
      fill: color,
      stroke: color,
      weight,
      transparent,
    }
    if (type === 'line') {
      if (bw > bh) {
        obj.y += Math.floor(obj.h / 2)
        obj.h = 1
      } else {
        obj.x += Math.floor(obj.w / 2)
        obj.w = 1
      }
    }
    objects.push(obj)
  }
  objects.sort((a, b) => b.w * b.h - a.w * a.h)
  return { bg, objects: objects.slice(0, 180) }
}

// Level the background without modifying the original. Keep dark text inside
// light boxes and invert light text on dark fields for the OCR engine.
export function prepare({ data, width: w, height: h }, scale, objects, bg) {
  const bases = new Uint8ClampedArray(w * h * 4)
  const [r, g, b] = rgb(bg)
  for (let i = 0; i < bases.length; i += 4) {
    bases[i] = r
    bases[i + 1] = g
    bases[i + 2] = b
  }
  for (const obj of objects) {
    if (obj.transparent || !['rect', 'ellipse', 'roundRect'].includes(obj.type)) continue
    const [cr, cg, cb] = rgb(obj.fill)
    const x0 = Math.max(0, Math.floor(obj.x / scale)),
      y0 = Math.max(0, Math.floor(obj.y / scale))
    const bw = obj.w / scale,
      bh = obj.h / scale
    for (let y = y0; y < Math.min(h, y0 + bh); y++)
      for (let x = x0; x < Math.min(w, x0 + bw); x++) {
        if (obj.type === 'ellipse' && ((x - x0) / bw - 0.5) ** 2 + ((y - y0) / bh - 0.5) ** 2 > 0.251)
          continue
        const p = (y * w + x) * 4
        bases[p] = cr
        bases[p + 1] = cg
        bases[p + 2] = cb
      }
  }
  for (let i = 0; i < data.length; i += 4) {
    const diff = Math.max(
      Math.abs(data[i] - bases[i]),
      Math.abs(data[i + 1] - bases[i + 1]),
      Math.abs(data[i + 2] - bases[i + 2]),
    )
    data[i] = data[i + 1] = data[i + 2] = 255 - (diff - 28) * 2.8
  }
  return data
}

// Remove only the border-connected component in a user-selected crop.
export function cutout(image) {
  const { data, width: w, height: h } = image
  const bg = rgb(dominant(data, w, h))
  const queue = new Int32Array(w * h)
  let length = 0
  function check(k) {
    const p = k * 4
    if (!data[p + 3] || distance(bg, data[p], data[p + 1], data[p + 2]) > 34) return
    data[p + 3] = 0
    queue[length++] = k
  }
  for (let y = 0; y < h; y++) {
    check(y * w)
    check((y + 1) * w - 1)
  }
  for (let x = 0; x < w; x++) {
    check(x)
    check(w * (h - 1) + x)
  }
  for (let j = 0; j < length; j++) {
    const i = queue[j]
    if (i % w) check(i - 1)
    if (i % w !== w - 1) check(i + 1)
    if (i >= w) check(i - w)
    if (i < w * h - w) check(i + w)
  }
  return image
}
