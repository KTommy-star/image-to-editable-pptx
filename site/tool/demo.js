import { paint } from './scene.js'

// Draw an editable slide once. Its flattened copy is used only as a tracing guide.
export function demo(source) {
  source.width = 1280
  source.height = 720
  const g = source.getContext('2d')
  const objects = []
  const navy = '#12233e',
    blue = '#2559db',
    mint = '#007a70',
    slate = '#485f79'
  function shape(type, x, y, w, h, fill, weight = 0) {
    objects.push({ type, x, y, w, h, fill, weight, stroke: fill, transparent: false })
  }
  function text(value, x, y, w, size, fill = navy, bold = true, align = 'left') {
    objects.push({
      type: 'text',
      text: value,
      x,
      y,
      w,
      h: Math.ceil(size * 1.4),
      size,
      font: 'Arial',
      align,
      fill,
      bold,
      source: 'ocr',
    })
  }
  shape('rect', 68, 61, 12, 22, blue)
  text('RESEARCH   /   METHODS', 96, 57, 330, 20, blue)
  text('01', 1142, 52, 68, 24, slate, true, 'right')
  text('From signal to insight', 64, 101, 1040, 70)
  shape('rect', 68, 241, 322, 256, '#e7efff')
  shape('rect', 478, 241, 322, 256, '#122f63')
  shape('rect', 888, 241, 322, 256, '#ddf6ee')
  shape('arrow', 403, 368, 60, 1, slate, 4)
  shape('arrow', 813, 368, 60, 1, slate, 4)
  const crop = { x: 127, y: 291, w: 204, h: 90 }
  for (let i = 0; i < 3; i++)
    shape('roundRect', 572 + 40 * i, 313 - 15 * i, 54, 70, ['#4d75bc', '#7ba6ff', '#d4e7ff'][i])
  for (let i = 0; i < 4; i++)
    shape(
      'rect',
      973 + 41 * i,
      273 + [79, 43, 61, 13][i],
      28,
      [28, 64, 46, 94][i],
      ['#66bdae', mint, '#66bdae', mint][i],
    )
  text('Input', 84, 404, 290, 36, navy, true, 'center')
  text('Encoding', 494, 404, 290, 36, '#ffffff', true, 'center')
  text('Output', 904, 404, 290, 36, navy, true, 'center')
  shape('rect', 68, 563, 1142, 2, '#d9e2ed')
  shape('ellipse', 68, 614, 18, 18, mint)
  text('Editable text, native shapes and individual artwork', 105, 603, 1088, 28, slate, false)
  g.fillStyle = '#ffffff'
  g.fillRect(0, 0, 1280, 720)
  for (const o of objects) paint(g, o)
  g.strokeStyle = blue
  g.lineWidth = 5
  g.lineJoin = 'round'
  g.beginPath()
  for (let i = 0; i < 196; i++) {
    const v = Math.cos(i * 0.17) * Math.sin(i * 0.045) * 38
    g.lineTo(131 + i, 336 + v)
  }
  g.stroke()
  objects.push({ type: 'picture', ...crop, crop, trim: true })
  return { width: 1280, height: 720, bg: '#ffffff', objects }
}
