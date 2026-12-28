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
