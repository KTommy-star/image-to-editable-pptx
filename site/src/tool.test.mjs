import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { shapes, cutout } from '../tool/detect.js'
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
