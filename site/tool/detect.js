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
    if (Math.abs(r - data[p]) > 7 || Math.abs(g - data[p + 1]) > 7 || Math.abs(b - data[p + 2]) > 7) return
    queue[tail++] = k
    seen[k] = 1
  }
  for (let seed = 0; seed < n; seed++) {
    if (seen[seed]) continue
    const at = seed * 4
    r = data[at]
    g = data[at + 1]
    b = data[at + 2]
    if (distance(back, r, g, b) < 9) continue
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
    // A thin dark shaft can share its component with an arrow tip or
    // several branches. Recover its principal runs before classifying boxes.
    if (
      Math.max(r, g, b) < 125 &&
      (ratio < 0.15 || Math.min(bw, bh) < Math.max(bw, bh) * 0.22) &&
      Math.max(bw, bh) >= Math.max(60, Math.min(w, h) * 0.08)
    ) {
      const cols = new Uint32Array(bw),
        rows = new Uint32Array(bh)
      for (let j = 0; j < tail; j++) {
        cols[(queue[j] % w) - x0]++
        rows[Math.floor(queue[j] / w) - y0]++
      }
      const addStroke = (vertical, pos, reverse, arrow, thickness) => {
        objects.push({
          type: arrow ? 'arrow' : 'line',
          fill: hex(r, g, b),
          x: Math.round((x0 + (vertical ? pos : 0)) * scale),
          y: Math.round((y0 + (vertical ? 0 : pos)) * scale),
          w: Math.max(1, Math.round((vertical ? 0 : bw) * scale)),
          h: Math.max(1, Math.round((vertical ? bh : 0) * scale)),
          flipX: reverse,
          flipY: reverse,
          weight: Math.max(1, Math.round(thickness * scale)),
        })
      }
      const runs = (hist, length, vertical) => {
        if (length < Math.max(36, Math.min(w, h) * 0.06)) return false
        let found = false
        for (let i = 0; i < hist.length; i++) {
          if (hist[i] < length * 0.7) continue
          const a = i
          while (hist[i + 1] >= length * 0.7) i++
          const pos = (a + i) / 2
          const cross = vertical ? rows : cols
          const left = Math.max(...cross.subarray(0, 12)),
            right = Math.max(...cross.subarray(length - 12))
          const arrow = Math.max(left, right) > i - a + 4 && Math.min(left, right) <= i - a + 2
          addStroke(vertical, pos, left > right, arrow, Math.max(arrow ? 3 : 2, i - a + 1))
          found = true
        }
        return found
      }
      const horizontal = runs(rows, bw, false)
      const vertical = runs(cols, bh, true)
      if (horizontal || vertical) continue
      // A slanted thin connector has its mass near one diagonal.
      if (bw > 28 && bh > 20 && ratio < 0.18 && tail >= Math.max(bw, bh) * 0.8) {
        let rising = 0,
          falling = 0
        for (let j = 0; j < tail; j++) {
          const x = ((queue[j] % w) - x0) / (bw - 1),
            y = (Math.floor(queue[j] / w) - y0) / (bh - 1)
          if (Math.abs(x + y - 1) < 0.13) rising++
          if (Math.abs(x - y) < 0.13) falling++
        }
        if (Math.max(rising, falling) > tail * 0.72) {
          const l = Math.max(...cols.subarray(0, 12)),
            rCount = Math.max(...cols.subarray(bw - 12))
          objects.push({
            type: Math.abs(l - rCount) >= 4 ? 'arrow' : 'line',
            fill: hex(r, g, b),
            x: Math.round(x0 * scale),
            y: Math.round(y0 * scale),
            w: Math.round(bw * scale),
            h: Math.round(bh * scale),
            flipX: l > rCount,
            flipY: l > rCount !== rising > falling,
            weight: Math.max(2, Math.round(scale * 2)),
          })
          continue
        }
      }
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
      if (ratio > 0.36 && corners >= 3 && sides >= 3) type = 'rect'
      else if (ratio > 0.835 && sides === 4) type = 'roundRect'
      else if (
        ratio > 0.58 &&
        ratio < 0.84 &&
        corners === 0 &&
        sides === 4 &&
        sample(0.5, 0.5) &&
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
      } else if (
        ratio > 0.34 &&
        ratio < 0.9 &&
        area < n * 0.055 &&
        Math.min(bw, bh) >= 20 &&
        Math.max(bw, bh) < 2.2 * Math.min(bw, bh) &&
        Math.max(r, g, b) - Math.min(r, g, b) > 45 &&
        corners < 3
      ) {
        // Retain the interior artwork of a small, irregular coloured badge.
        // It stays a movable picture, never a full-slide background.
        const x = Math.round(Math.max(0, x0 - 2) * scale)
        const y = Math.round(Math.max(0, y0 - 2) * scale)
        const crop = {
          x,
          y,
          w: Math.round(Math.min(w, x1 + 3) * scale) - x,
          h: Math.round(Math.min(h, y1 + 3) * scale) - y,
        }
        objects.push({ type: 'picture', ...crop, crop, trim: false })
        continue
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
  const kept = []
  let pictures = 0
  for (const o of objects) {
    if (kept.length >= 180) break
    if (o.type === 'picture' && pictures >= 32) continue
    if (
      kept.some((a) => {
        if (a.type === 'picture')
          return o.x >= a.x && o.y >= a.y && o.x + o.w <= a.x + a.w && o.y + o.h <= a.y + a.h
        if ((a.type === 'line' || a.type === 'arrow') && o.type === 'line')
          return (
            Math.abs(a.x - o.x) <= scale * 3 &&
            Math.abs(a.y - o.y) <= scale * 3 &&
            Math.abs(a.w - o.w) <= scale * 15 &&
            Math.abs(a.h - o.h) <= scale * 15
          )
        return (
          a.fill === o.fill &&
          !a.transparent &&
          o.x >= a.x &&
          o.y >= a.y &&
          o.x + o.w <= a.x + a.w &&
          o.y + o.h <= a.y + a.h
        )
      })
    )
      continue
    if (o.type === 'picture') pictures++
    kept.push(o)
  }
  const plot = framedPlot(kept, data, w, h, scale)
  if (plot && pictures < 32 && kept.length < 180)
    kept.unshift({ type: 'picture', ...plot, crop: plot, trim: false, source: 'plot' })
  return { bg, objects: kept }
}

// Preserve a dense scatter field as one bounded picture. Require a
// closed native frame, a mostly clear background, many isolated colour
// transitions and no previously recovered objects inside the frame.
function framedPlot(objects, data, w, h, scale) {
  const lines = objects.filter((o) => o.type === 'line')
  const horizontal = lines.filter((o) => o.w > w * scale * 0.3 && o.h === 1)
  const vertical = lines.filter((o) => o.h > h * scale * 0.25 && o.w === 1)
  const near = (a, b) => Math.abs(a - b) < 3 * scale
  for (const top of horizontal)
    for (const bottom of horizontal) {
      const height = bottom.y - top.y
      if (height < h * scale * 0.25 || !near(top.x, bottom.x) || !near(top.w, bottom.w)) continue
      if (
        ![top.x, top.x + top.w].every((x) =>
          vertical.some((v) => near(x, v.x) && near(top.y, v.y) && near(height, v.h)),
        )
      )
        continue
      const area = (height * top.w) / scale ** 2
      if (area > w * h * 0.54 || area < w * h * 0.1) continue
      if (
        objects.some(
          (o) =>
            o.x > top.x + scale * 3 &&
            o.x + o.w < top.x + top.w - scale * 3 &&
            o.y > top.y &&
            o.y + o.h < bottom.y,
        )
      )
        continue
      let colour = 0,
        edges = 0
      for (let y = Math.ceil(top.y / scale) + 2; y < bottom.y / scale - 2; y++) {
        let last = false
        for (let x = Math.ceil(top.x / scale) + 2; x < (top.x + top.w) / scale - 2; x++) {
          const i = (y * w + x) * 4
          const ink =
            Math.max(data[i], data[i + 1], data[i + 2]) - Math.min(data[i], data[i + 1], data[i + 2]) > 24
          if (ink) colour++
          if (ink !== last) edges++
          last = ink
        }
      }
      if (colour > area * 0.015 && colour < area * 0.5 && edges > area * 0.035)
        return { x: top.x + 1, y: top.y + 1, w: top.w - 2, h: height - 2 }
    }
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
  // An icon already carries its own tiny lettering. Do not let OCR
  // duplicate that lettering as unrelated floating text.
  for (const o of objects) {
    if (o.type === 'rect' || o.type === 'roundRect') {
      // Remove the edge left by antialiasing or a thin outline.
      const l = Math.floor(o.x / scale),
        t = Math.floor(o.y / scale)
      const right = Math.ceil((o.x + o.w) / scale),
        bottom = Math.ceil((o.y + o.h) / scale)
      for (let y = Math.max(0, t - 3); y < Math.min(h, bottom + 3); y++) {
        for (const x of [l, right])
          data.fill(255, 4 * (y * w + Math.max(0, x - 3)), 4 * (y * w + Math.min(w, x + 3)))
        if (y < t + 3 || y > bottom - 3) data.fill(255, 4 * (y * w + l), 4 * (y * w + Math.min(w, right)))
      }
      continue
    }
    if (o.type !== 'picture' && o.type !== 'line' && o.type !== 'arrow') continue
    if (o.type !== 'picture' && Math.min(o.w, o.h) > 1) continue
    const pad = o.type === 'picture' ? 1 : Math.max(2, ((o.type === 'arrow' ? 3 : 1) * o.weight) / scale)
    const left = Math.max(0, Math.floor(o.x / scale - pad))
    const right = Math.min(w, Math.ceil((o.x + o.w) / scale + pad))
    const bottom = Math.min(h, Math.ceil((o.y + o.h) / scale + pad))
    for (let y = Math.max(0, Math.floor(o.y / scale - pad)); y < bottom; y++)
      data.fill(255, 4 * (y * w + left), 4 * (y * w + right))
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
