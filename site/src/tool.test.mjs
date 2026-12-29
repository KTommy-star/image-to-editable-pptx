import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { shapes, cutout } from '../tool/detect.js'
import { method } from '../tool/trace.js'
import { separate } from '../tool/split.js'
import { fit } from '../tool/scene.js'
test('discovers editable geometry, removes connected background, keeps the picture aspect ratio', () => {
  const data = new Uint8ClampedArray(100 * 80 * 4).fill(255)
  for (let y = 15; y < 55; y++) for (let x = 10; x < 70; x++) data[(y * 100 + x) * 4] = 0
  const image = { data, width: 100, height: 80 }
  const { objects } = shapes(image, 1)
  assert.equal(objects.length, 1)
  assert.equal(objects[0].type, 'rect')
  assert.equal(objects[0].w, 60)
  cutout(image)
  assert.equal(data[3], 0)
  assert.equal(data[(20 * 100 + 20) * 4 + 3], 255)
  const pic = fit({ type: 'picture', x: 30, y: 1, w: 100, h: 99, crop: { w: 3, h: 2 } }, 90, 90)
  assert.equal(pic.h, 60)
  assert.equal(pic.x, 0)
})
test('project links to a local tool without loading a vendor bundle on entry', () => {
  const html = (path) => readFileSync(new URL(path, import.meta.url), 'utf8')
  assert.match(html('../index.html'), /href="tool\/"/)
  const tool = html('../tool/index.html')
  assert.match(tool, /type="module" src="app.js"/)
  assert.doesNotMatch(tool, /<script[^>]+src="(?:https?:|vendor\/)/)
})

test('keeps compact artwork inside a panel and recovers a native arrow', () => {
  const data = new Uint8ClampedArray(500 * 250 * 4).fill(255)
  function box(x, y, w, h, c) {
    for (let j = y; j < y + h; j++) for (let i = x; i < x + w; i++) data.set(c, 4 * (j * 500 + i))
  }
  box(30, 30, 220, 140, [210, 220, 245])
  box(55, 60, 60, 50, [20, 90, 210])
  box(65, 50, 40, 70, [20, 90, 210])
  box(75, 70, 20, 20, [255, 255, 255])
  box(250, 100, 90, 2, [0, 0, 0])
  box(335, 96, 4, 10, [0, 0, 0])
  const { objects } = shapes({ data, width: 500, height: 250 }, 1)
  assert.ok(objects.some((o) => o.type === 'rect' && o.w === 220))
  assert.equal(objects.filter((o) => o.type === 'picture').length, 1)
  assert.ok(objects.some((o) => o.type === 'arrow'))
})

test('keeps a scattered plot region separate from the editable frame', () => {
  const data = new Uint8ClampedArray(300 * 200 * 4).fill(255)
  const pixel = (x, y, c) => data.set(c, 4 * (y * 300 + x))
  for (let y = 35; y <= 160; y++)
    for (let x = 40; x <= 202; x++) {
      if (y === 35 || y === 160 || x === 40 || x === 202) pixel(x, y, [0, 0, 0])
      else if ((x + y * 23) % 11 === 0) pixel(x, y, [25, 100, 240])
    }
  const { objects } = shapes({ data, width: 300, height: 200 }, 1)
  assert.equal(objects.filter((o) => o.source === 'plot').length, 1)
  assert.equal(objects.filter((o) => o.type === 'line').length, 4)
})

test('a regular dashed shaft between two icons stays a single editable arrow', () => {
  const data = new Uint8ClampedArray(480 * 240 * 4).fill(255)
  function box(x, y, w, h, c = [0, 0, 0]) {
    for (let j = y; j < y + h; j++) for (let i = x; i < x + w; i++) data.set(c, 4 * (j * 480 + i))
  }
  for (const x of [50, 222]) {
    box(x, 60, 60, 50, [20, 90, 210])
    box(x + 10, 50, 40, 70, [20, 90, 210])
    box(x + 20, 70, 20, 20, [255, 255, 255])
  }
  box(112, 81, 8, 8)
  for (let i = 0; i < 7; i++) box(130 + i * 14, 84, 6, 2)
  const run = () => shapes({ data, width: 480, height: 240 }, 1).objects.filter((o) => o.dashed)
  const [arrow] = run()
  assert.equal(arrow.type, 'arrow')
  assert.ok(arrow.flipX)
  box(130, 84, 84, 2, [255, 255, 255])
  assert.equal(run().length, 0)
})

test('rebuilds a panel, an arrow and a hollow freeform without embedding the diagram', () => {
  const width = 500,
    height = 250,
    data = new Uint8ClampedArray(width * height * 4).fill(255)
  const box = (x, y, w, h, color = [0, 0, 0]) => {
    for (let j = y; j < y + h; j++) for (let i = x; i < x + w; i++) data.set(color, 4 * (j * width + i))
  }
  box(20, 20, 120, 70)
  box(23, 23, 114, 64, [205, 228, 249])
  box(155, 54, 56, 3)
  for (let k = 0; k < 8; k++) box(211 + k, 48 + k, 1, 15 - 2 * k)
  box(260, 20, 34, 64, [20, 90, 200])
  box(245, 35, 64, 34, [20, 90, 200])
  box(266, 42, 20, 20, [255, 255, 255])
  const { objects } = method({ data, width, height }, 1)
  assert.ok(objects.some((o) => o.type === 'rect' && o.fill === '#cde4f9' && o.weight === 3))
  assert.ok(objects.some((o) => o.type === 'arrow' && !o.flipX))
  assert.ok(objects.some((o) => o.type === 'vector' && o.paths.length === 2))
  assert.ok(!objects.some((o) => o.type === 'picture'))
})

test('rotated labels retain descenders, original contours and scaled coordinates', () => {
  const width = 600,
    height = 270,
    data = new Uint8ClampedArray(width * height * 4).fill(255)
  for (let k = 0; k < 9; k++) {
    const top = 30 + k * 11
    for (let j = top; j < top + 8; j++)
      for (let i = 120; i < (k === 3 ? 136 : 132); i++) data.set([0, 0, 0], 4 * (j * width + i))
  }
  const { labels } = method({ data, width, height }, 2)
  assert.equal(labels.length, 1)
  const [label] = labels
  assert.equal(label.vertical, true)
  assert.equal(label.x, 240)
  assert.equal(label.w, 32)
  assert.equal(label.paths.length, 9)
})

test('a partial marquee splits paths into independently normalized pieces without mutating undo state', () => {
  const original = {
    x: 30,
    y: 45,
    w: 100,
    h: 50,
    type: 'vector',
    paths: [[0, 0, 1, 0, 1, 1, 0, 1]],
    weight: 0,
    fill: '#000000',
  }
  const before = structuredClone(original)
  const [outside, inside] = separate(original, { x: 10, y: 30, w: 60, h: 80 })
  assert.deepEqual([outside.x, outside.w, inside.x, inside.w], [70, 60, 30, 40])
  for (const o of [outside, inside]) {
    assert.ok(o.paths.flat().every((n) => n >= 0 && n <= 1))
    assert.equal(o.fill, original.fill)
  }
  assert.equal(separate(original, { x: 0, y: 0, w: 200, h: 200 }), null)
  assert.equal(separate(original, { x: 0, y: 0, w: 5, h: 5 }), null)
  assert.deepEqual(original, before)
})
