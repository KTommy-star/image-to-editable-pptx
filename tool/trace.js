import { dominant, hex } from './detect.js'

// Flood components in a binary plane. Reuse one queue for the full page.
function regions(mask, w, h, value, queue, visit, diagonal = false) {
  const seen = new Uint8Array(mask.length)
  let count
  function push(i) {
    if (!seen[i] && mask[i] === value) {
      seen[i] = 1
      queue[count++] = i
    }
  }
  for (let i = 0; i < mask.length; i++) {
    if (seen[i] || mask[i] !== value) continue
    count = 0
    push(i)
    let l = w,
      r = 0,
      t = h,
      b = 0
    for (let j = 0; j < count; j++) {
      const k = queue[j],
        x = k % w,
        y = (k - x) / w
      l = Math.min(l, x)
      t = Math.min(t, y)
      r = Math.max(r, x)
      b = Math.max(b, y)
      if (x) push(k - 1)
      if (x < w - 1) push(k + 1)
      if (y) push(k - w)
      if (y < h - 1) push(k + w)
      if (diagonal) {
        if (x && y) push(k - w - 1)
        if (x < w - 1 && y) push(k - w + 1)
        if (x && y < h - 1) push(k + w - 1)
        if (x < w - 1 && y < h - 1) push(k + w + 1)
      }
    }
    if (count >= 3) visit({ x: l, y: t, w: r - l + 1, h: b - t + 1 }, count)
  }
}

function colour(data, queue, n) {
  const bins = new Map()
  let peak = 0,
    at = 0
  for (let j = 0; j < n; j += Math.max(1, n >> 10)) {
    const i = queue[j] * 4
    const key = (data[i] >> 4) * 256 + (data[i + 1] >> 4) * 16 + (data[i + 2] >> 4)
    const v = (bins.get(key) || 0) + 1
    bins.set(key, v)
    if (v > peak) {
      peak = v
      at = i
    }
  }
  return hex(data[at], data[at + 1], data[at + 2])
}

function scaled(box, scale) {
  return Object.fromEntries(['x', 'y', 'w', 'h'].map((k) => [k, Math.round(box[k] * scale)]))
}

// Photos have many locally distinct colours. Recover separated patches
// without cutting the entire diagram into tiles.
function patches(data, w, h, queue, ink, scale) {
  const edge = 8,
    cols = Math.floor(w / edge),
    rows = Math.floor(h / edge)
  const mask = new Uint8Array(cols * rows)
  for (let y = 0; y < rows; y++)
    for (let x = 0; x < cols; x++) {
      let texture = 0
      for (let j = 0; j < edge - 1; j++)
        for (let k = 0; k < edge - 1; k++) {
          const p = ((y * edge + j) * w + x * edge + k) * 4
          const variation = (i) =>
            Math.max(
              Math.abs(data[p] - data[i]),
              Math.abs(data[p + 1] - data[i + 1]),
              Math.abs(data[p + 2] - data[i + 2]),
            )
          const a = variation(p + 4),
            b = variation(p + w * 4)
          if (a > 0 && a < 100 && b > 0 && b < 100 && data[p] > 12 && data[p] < 241) texture++
        }
      if (texture >= 17) mask[y * cols + x] = 1
    }
  const photos = []
  regions(mask, cols, rows, 1, queue, (box, n) => {
    if (
      n < 7 ||
      n < box.w * box.h * 0.33 ||
      Math.min(box.w, box.h) < 4 ||
      box.w * box.h > cols * rows * 0.1 ||
      photos.length >= 48
    )
      return
    const x = Math.max(0, box.x * edge - 3),
      y = Math.max(0, box.y * edge - 3)
    const right = Math.min(w, (box.x + box.w) * edge + 3),
      bottom = Math.min(h, (box.y + box.h) * edge + 3)
    // JPEG ringing and resampled glyphs can look textured. A dark stroke on
    // a mostly light background is more useful as editable ink.
    let dark = 0,
      light = 0
    const area = (bottom - y) * (right - x)
    for (let j = y; j < bottom; j++)
      for (let i = x; i < right; i++) {
        const p = (j * w + i) * 4
        const lum = (data[p] + 2 * data[p + 1] + data[p + 2]) / 4
        if (lum < 24) dark++
        if (lum >= 192) light++
      }
    if (dark > area * 0.06 && light > area * 0.48) return
    for (let j = y; j < bottom; j++) ink.fill(0, j * w + x, j * w + right)
    const crop = scaled({ x, y, w: right - x, h: bottom - y }, scale)
    photos.push({ type: 'picture', ...crop, crop, trim: false })
  })
  return photos
}

// Use the inside of a closed frame, even when its outside is connected
// to arrows. Estimate the border with a median across all four sides.
function panels(data, w, h, queue, ink, scale) {
  const boxes = []
  const lines = ink.slice()
  regions(lines, w, h, 0, queue, (b, n) => {
    const { x, y, w: bw, h: bh } = b
    if (
      !x ||
      !y ||
      x + bw === w ||
      y + bh === h ||
      bw < 20 ||
      bh < 14 ||
      n < 420 ||
      n < bw * bh * 0.48 ||
      boxes.length >= 160
    )
      return
    const samples = []
    const sample = (i, step) => {
      let width = 0
      while (width < 18 && lines[i + step * width] === 1) width++
      if (width > 0 && width < 18) samples.push(width)
    }
    for (let k = 1; k <= 9; k++) {
      const a = x + Math.floor((bw * k) / 10),
        c = (y + Math.floor((bh * k) / 10)) * w
      sample((y - 1) * w + a, -w)
      sample((y + bh) * w + a, w)
      sample(c + x - 1, -1)
      sample(c + x + bw, 1)
    }
    if (samples.length < 32 || (bw * bh < 1500 && bw / bh > 0.69 && bw / bh < 1.5 && samples.length < 36))
      return
    const line = samples.sort((a, b) => a - b)[samples.length >> 1]
    if (line > Math.min(bw, bh) * 0.28) return
    const fill = colour(data, queue, n)
    const mid = 4 * ((y - Math.ceil(line / 2)) * w + x + (bw >> 1))
    const stroke = hex(data[mid], data[mid + 1], data[mid + 2])
    // Do not mistake an area between two parallel wires for a frame.
    const corners = [
      [x, y],
      [x + bw - 1, y],
      [x, y + bh - 1],
      [x + bw - 1, y + bh - 1],
    ]
    // The counters of large letters can be the size of small boxes.
    // Their rounded inner corners rarely touch the bounding rectangle.
    const squareCorners = corners.filter(([a, b]) => !lines[a + b * w]).length
    if (Math.max(bw, bh) < Math.max(w, h) * 0.035 && (squareCorners < 4 || n < bw * bh * 0.95)) return
    if (squareCorners < 2 && bw * bh > 9000 && n < bw * bh * 0.72) return
    const pad = line / 2
    boxes.push({
      type: 'rect',
      ...scaled({ x: x - pad, y: y - pad, w: bw + line, h: bh + line }, scale),
      weight: line * scale,
      fill,
      stroke,
      transparent: false,
    })
  })
  // Two outlines meeting on a junction can enclose part of a wire.
  // Prefer the actual coloured module when a smaller neutral enclosure
  // intersects one of its edges.
  const neutral = (fill) => Math.abs(parseInt(fill.slice(1, 3), 16) - parseInt(fill.slice(5), 16)) < 6
  const kept = boxes.filter(
    (a) =>
      !boxes.some(
        (b) =>
          a !== b &&
          neutral(a.fill) &&
          b.fill !== a.fill &&
          a.x <= b.x + b.w + scale &&
          a.x + a.w >= b.x - scale &&
          a.y <= b.y + b.h + scale &&
          a.y + a.h >= b.y - scale &&
          (a.w < b.w * 0.9 || a.h < b.h * 0.9),
      ),
  )
  for (const box of kept) {
    const line = Math.round(box.weight / scale)
    const x = Math.round(box.x / scale + line / 2),
      y = Math.round(box.y / scale + line / 2)
    const bw = Math.round(box.w / scale - line),
      bh = Math.round(box.h / scale - line)
    // Exclude the frame from the OCR image. Keep labels inside the box.
    const p = line + 1
    for (let j = Math.max(0, y - p); j < Math.min(h, y + bh + p); j++) {
      const left = j * w + Math.max(0, x - p),
        right = j * w + Math.min(w, x + bw + p)
      if (j <= y || j >= y + bh - 1) ink.fill(0, left, right)
      else {
        const corner = Math.min(line * 2, Math.max(1, 2 * line - Math.min(j - y, y + bh - 1 - j)))
        ink.fill(0, left, j * w + x + corner)
        ink.fill(0, j * w + x + bw - corner, right)
      }
    }
  }
  return kept.sort((a, b) => b.w * b.h - a.w * a.h)
}

// Trace oriented pixel edges, preserving the opposite winding of holes.
// Iterative Douglas-Peucker reduction keeps PPT freeforms small.
function simplify(points) {
  const last = points.length - 1
  const keep = new Uint8Array(points.length)
  keep[0] = keep[last] = 1
  const stack = [0, last]
  while (stack.length) {
    const end = stack.pop(),
      start = stack.pop()
    const [x, y] = points[start],
      dx = points[end][0] - x,
      dy = points[end][1] - y
    const d = dx * dx + dy * dy || 1
    let best = (points.length > 240 ? 1.12 : 0.72) ** 2,
      at
    for (let i = start + 1; i < end; i++) {
      const a = points[i][0] - x,
        b = points[i][1] - y
      const t = Math.max(0, Math.min(1, (a * dx + b * dy) / d))
      const error = (a - t * dx) ** 2 + (b - t * dy) ** 2
      if (error > best) {
        best = error
        at = i
      }
    }
    if (at) {
      keep[at] = 1
      stack.push(start, at, at, end)
    }
  }
  return points.filter((_, i) => keep[i] && i !== last)
}

function outline(queue, n, w, ink, id, optional = false) {
  const edges = new Map(),
    stride = w + 1
  function edge(a, b) {
    if (!edges.has(a)) edges.set(a, [b])
    else edges.get(a).push(b)
  }
  for (let j = 0; j < n; j++) {
    const k = queue[j],
      x = k % w,
      p = k + (k - x) / w
    if (ink[k - w] !== id) edge(p, p + 1)
    if (x === w - 1 || ink[k + 1] !== id) edge(p + 1, p + 1 + stride)
    if (ink[k + w] !== id) edge(p + 1 + stride, p + stride)
    if (!x || ink[k - 1] !== id) edge(p + stride, p)
    if (edges.size > 18000 && optional) return []
    if (edges.size > 30000) throw Error('图像纹理过密，请裁出单个方法模块后重试。')
  }
  const paths = []
  for (const start of edges.keys()) {
    let pos = start
    const points = []
    do {
      points.push([pos % stride, Math.floor(pos / stride)])
      const targets = edges.get(pos)
      pos = targets.pop()
      if (!targets.length) edges.delete(points.at(-1)[1] * stride + points.at(-1)[0])
    } while (pos !== start)
    points.push(points[0])
    const result = simplify(points)
    if (result.length >= 3) paths.push(result)
  }
  return paths
}

function vector(b, paths, fill, scale) {
  return {
    type: 'vector',
    ...scaled(b, scale),
    fill,
    weight: 0,
    stroke: fill,
    transparent: false,
    paths: paths.map((path) => path.flatMap(([x, y]) => [(x - b.x) / b.w, (y - b.y) / b.h])),
  }
}

// Light coloured regions behind text or crossing connectors can have
// several holes. Preserve their outer silhouette below the ink layer.
function underlays(data, w, h, queue, scale, boxes) {
  const mask = new Uint8Array(w * h),
    out = []
  for (let k = 0; k < mask.length; k++) {
    const i = k * 4,
      r = data[i],
      g = data[i + 1],
      b = data[i + 2]
    if (Math.min(r, g, b) >= 150 && Math.max(r, g, b) >= 185 && Math.min(r, g, b) < 247) mask[k] = 1
  }
  regions(mask, w, h, 1, queue, (b, n) => {
    if (n < 450 || n < b.w * b.h * 0.12 || b.w < 16 || b.h < 15 || out.length >= 120) return
    const fill = colour(data, queue, n)
    if (
      boxes.some(
        (o) =>
          o.fill === fill &&
          o.x / scale <= b.x + 3 &&
          o.y / scale <= b.y + 3 &&
          (o.x + o.w) / scale >= b.x + b.w - 3 &&
          (o.y + o.h) / scale >= b.y + b.h - 3,
      )
    )
      return
    const paths = outline(queue, n, w, mask, 1, true)
    if (!paths.length || paths[0].length > 700) return
    out.push(vector(b, [paths[0]], fill, scale))
  })
  return out.sort((a, b) => b.w * b.h - a.w * a.h)
}

export function trace({ data, width: w, height: h }, scale = 1) {
  const bg = dominant(data, w, h)
  const ink = new Uint8Array(w * h),
    queue = new Int32Array(w * h)
  for (let j = 0; j < ink.length; j++) {
    const i = j * 4,
      r = data[i],
      g = data[i + 1],
      b = data[i + 2]
    const high = Math.max(r, g, b),
      low = Math.min(r, g, b)
    ink[j] = high < 175 && high - low < 65 ? 1 : 0
  }
  const photos = patches(data, w, h, queue, ink, scale)
  const boxes = panels(data, w, h, queue, ink, scale)
  const fills = underlays(data, w, h, queue, scale, boxes)
  for (let j = 0; j < ink.length; j++) {
    const i = j * 4
    const lo = Math.min(data[i], data[i + 1], data[i + 2]),
      hi = Math.max(data[i], data[i + 1], data[i + 2])
    if (lo < 150 && hi - lo >= 65) ink[j] = hi > 177 && lo > 65 ? 2 : 3
    else if (hi >= 175 && hi <= 183 && hi - lo < 10) ink[j] = 4
  }
  for (const p of photos) {
    for (let y = Math.round(p.y / scale); y < Math.round((p.y + p.h) / scale); y++)
      ink.fill(0, y * w + Math.round(p.x / scale), y * w + Math.round((p.x + p.w) / scale))
  }
  const parts = []
  let vertices = 0
  const clean = new Uint8ClampedArray(data.length).fill(255)
  for (const id of [1, 2, 3, 4])
    regions(
      ink,
      w,
      h,
      id,
      queue,
      (b, n) => {
        if (n < 5 || (id === 4 && n < 80)) return
        if (parts.length >= 3200 || vertices > 35000)
          throw Error('细节超过本机精拆上限，请裁出单个子图后再试。')
        const paths = outline(queue, n, w, ink, id)
        if (!paths.length) return
        vertices += paths.reduce((sum, p) => sum + p.length, 0)
        const fill = colour(data, queue, n)
        const arrow = straightArrow(b, queue, n, w, scale, fill)
        // A wire crossing a dashed frame may have extra spurs and fail the
        // native-arrow fit. Keep that wire separate from neighbouring text.
        const wire = b.w > b.h * 1.35 && b.w >= 26 && n < b.w * b.h * 0.44 && hasShaft(queue, n, w, b)
        const letter =
          !wire &&
          !arrow &&
          id !== 2 &&
          b.w < Math.max(w, h) * 0.047 &&
          b.h < Math.max(w, h) * 0.047 &&
          b.w <= b.h * 4 &&
          b.h <= b.w * 18
        if (letter)
          for (let j = 0; j < n; j++) {
            const p = queue[j] * 4
            clean[p] =
              clean[p + 1] =
              clean[p + 2] =
                Math.max(0, Math.min(data[p], data[p + 1], data[p + 2]) - 65)
          }
        parts.push({ ...b, n, paths, fill, letter, arrow, tone: id })
      },
      true,
    )
  return { bg, boxes: [...fills, ...boxes], photos, parts, clean }
}

function hasShaft(q, n, stride, b) {
  const middle = b.y + (b.h - 1) / 2
  const band = new Uint8Array(b.w)
  for (let i = 0; i < n; i++) {
    const x = q[i] % stride
    if (Math.abs((q[i] - x) / stride - middle) < b.h * 0.14) band[x - b.x] = 1
  }
  return band.reduce((a, b) => a + b, 0) > b.w * 0.95
}

function straightArrow(b, q, n, stride, scale, fill) {
  const horiz = b.w > b.h,
    length = horiz ? b.w : b.h,
    span = horiz ? b.h : b.w
  if (length < 20 || span < 6 || span > length * 0.72 || n / (length * span) > 0.76) return null
  const bins = new Uint16Array(length)
  for (let i = 0; i < n; i++) {
    const x = q[i] % stride,
      y = (q[i] - x) / stride
    bins[horiz ? x - b.x : y - b.y]++
  }
  let peak = 0
  for (let i = 1; i < length; i++) if (bins[i] > bins[peak]) peak = i
  if (bins[peak] < span * 0.85) return null
  const reverse = bins[0] < bins[length - 1]
  if (reverse) bins.reverse()
  const shaft = Math.round(length * 0.3)
  const width = bins[shaft >> 1]
  if (width < span * 0.13 || width > span * 0.64 || bins[length - 1] > span * 0.55) return null
  for (let j = 1; j < shaft; j++) if (Math.abs(bins[j] - width) > 1) return null
  const head = reverse ? length - 1 - peak : peak
  if (head < shaft || head > length - 4) return null
  for (let j = head + 1; j < length; j++) if (bins[j] > bins[j - 1] + 1) return null
  let offset = 0,
    hits = 0
  for (let j = 0; j < n; j++) {
    const dx = (q[j] % stride) - b.x,
      dy = Math.floor(q[j] / stride) - b.y
    const axis = horiz ? dx : dy
    if ((reverse ? length - 1 - axis : axis) < shaft) {
      offset += horiz ? dy : dx
      hits++
    }
  }
  if (!hits || Math.abs(offset / hits - (span - 1) / 2) > Math.max(1, span * 0.1)) return null
  const box = scaled(b, scale)
  if (horiz) {
    box.y += Math.floor(box.h / 2)
    box.h = 1
  } else {
    box.x += Math.floor(box.w / 2)
    box.w = 1
  }
  return {
    type: 'arrow',
    ...box,
    fill,
    flipX: horiz && reverse,
    flipY: !horiz && reverse,
    weight: width * scale,
  }
}

// Merge adjacent glyphs along a baseline, retaining the original contours.
function groupParts(parts, scale) {
  const objects = [],
    labels = []
  // Join regularly spaced dashes into a single movable side of a frame.
  const dashes = parts.filter(
    (p) => p.n >= 8 && Math.max(p.w, p.h) > Math.min(p.w, p.h) * 1.65 && Math.max(p.w, p.h) < 45,
  )
  for (const a of dashes) {
    if (a.skip) continue
    const vertical = a.h > a.w
    const axis = vertical ? 'y' : 'x',
      cross = vertical ? 'x' : 'y',
      len = vertical ? 'h' : 'w'
    const chain = [a]
    for (const b of dashes) {
      if (b === a || b.skip || Math.abs(a[cross] - b[cross]) > 1 || Math.abs(a[len] - b[len]) > 2) continue
      const diff = b[axis] - chain.at(-1)[axis]
      if (diff >= a[len] * 1.3 && diff <= a[len] * 2.7) chain.push(b)
    }
    if (chain.length < 4) continue
    const bounds = { ...a, [len]: chain.at(-1)[axis] + chain.at(-1)[len] - a[axis] }
    objects.push(
      vector(
        bounds,
        chain.flatMap((d) => d.paths),
        a.fill,
        scale,
      ),
    )
    for (const d of chain) d.skip = true
  }
  const glyphs = []
  for (const part of parts) {
    if (part.skip) continue
    if (part.arrow) {
      objects.push(part.arrow)
      continue
    }
    const { w, h, n, paths, fill } = part
    const ratio = n / (w * h)
    if (!part.letter || (ratio > 0.84 && w > h * 2.5 && w > 20) || Math.max(w, h) < 3) {
      if (ratio > 0.94 && Math.max(w, h) > 20) {
        objects.push({
          type: 'rect',
          ...scaled(part, scale),
          fill,
          weight: 0,
          stroke: fill,
          transparent: false,
        })
      } else objects.push(vector(part, paths, fill, scale))
    } else glyphs.push(part)
  }
  // Rotated dimensions have a common right edge and a run of
  // adjacent characters. Keep them as a single 90-degree label.
  const columns = []
  for (const p of glyphs.slice().sort((a, b) => a.y - b.y)) {
    if (p.w < 5 || p.h > p.w * 1.6) continue
    const c = columns.findLast((c) => {
      const gap = p.y - c.bottom
      return (
        Math.min(p.w, c.right - c.x) >= Math.max(p.w, c.right - c.x) * 0.4 &&
        gap >= -2 &&
        gap < Math.max(p.w, c.right - c.x) * 0.68 &&
        Math.abs(p.x + p.w - c.right) < Math.max(p.w, c.right - c.x) * 0.38
      )
    })
    if (c) {
      c.list.push(p)
      c.bottom = p.y + p.h
      c.right = Math.max(c.right, p.x + p.w)
      c.x = Math.min(c.x, p.x)
    } else columns.push({ x: p.x, y: p.y, right: p.x + p.w, bottom: p.y + p.h, list: [p] })
  }
  const groups = []
  for (const c of columns) {
    if (c.list.length < 5 || c.bottom - c.y < 3 * (c.right - c.x)) continue
    for (const p of c.list) p.vertical = true
    for (const dot of glyphs) {
      if (
        !dot.vertical &&
        dot.w < 0.35 * (c.right - c.x) &&
        dot.x + dot.w >= c.x - 6 &&
        dot.x + dot.w <= c.x &&
        dot.y >= c.y &&
        dot.y < c.bottom
      ) {
        dot.vertical = true
        c.list.push(dot)
        c.x = Math.min(c.x, dot.x)
      }
    }
    const box = { x: c.x, y: c.y, w: c.right - c.x, h: c.bottom - c.y }
    labels.push({
      ...vector(
        box,
        c.list.flatMap((p) => p.paths),
        c.list[0].fill,
        scale,
      ),
      vertical: true,
      glyphs: c.list.filter((p) => p.w >= box.w * 0.4).length,
    })
  }
  for (const p of glyphs.filter((p) => !p.vertical).sort((a, b) => a.x - b.x)) {
    const line = groups.findLast((g) => {
      if (g.list[0].tone !== p.tone) return false
      const gap = p.x - g.right
      const dy = Math.min(g.bottom, p.y + p.h) - Math.max(g.y, p.y)
      const max = Math.max(g.bottom - g.y, p.h)
      return (
        gap < max * 0.68 &&
        gap > -max * 0.35 &&
        dy >= Math.min(p.h, g.bottom - g.y) * 0.42 &&
        Math.abs(g.bottom - p.y - p.h) < max * 0.6
      )
    })
    if (!line) groups.push({ x: p.x, y: p.y, right: p.x + p.w, bottom: p.y + p.h, list: [p] })
    else {
      line.right = Math.max(line.right, p.x + p.w)
      line.y = Math.min(line.y, p.y)
      line.bottom = Math.max(line.bottom, p.y + p.h)
      line.list.push(p)
    }
  }
  for (const g of groups.sort((a, b) => b.list.length - a.list.length)) {
    if (g.skip) continue
    const list = g.list
    // Dots and accents are often disconnected from their stems.
    if (list.length >= 2)
      for (const other of groups) {
        if (other.skip || other === g || other.list.length !== 1) continue
        const p = other.list[0],
          h = g.bottom - g.y
        if (
          p.x >= g.x - 1 &&
          p.x + p.w <= g.right + 1 &&
          p.h < h * 0.35 &&
          p.w < h * 0.4 &&
          p.y + p.h <= g.y + h * 0.35 &&
          p.y + p.h >= g.y - h * 0.42
        ) {
          list.push(p)
          g.y = Math.min(g.y, p.y)
          other.skip = true
        }
      }
    const b = { x: g.x, y: g.y, w: g.right - g.x, h: g.bottom - g.y }
    const main = list.reduce((a, b) => (a.n > b.n ? a : b))
    const obj = vector(
      b,
      list.flatMap((p) => p.paths),
      main.fill,
      scale,
    )
    if (list.length >= 2 && b.w >= b.h * 0.8 && b.h >= 6) {
      obj.glyphs = list.filter((p) => p.h > b.h * 0.45).length
      labels.push(obj)
    } else objects.push(obj)
  }
  return { objects, labels }
}

export function method(image, scale) {
  const { bg, boxes, photos, parts, clean } = trace(image, scale)
  const { objects, labels } = groupParts(parts, scale)
  return { bg, objects: [...boxes, ...objects, ...photos], labels, clean }
}
