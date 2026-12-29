import { cutout, dominant, hex } from './detect.js'
export const names = {
  text: '文本',
  rect: '矩形',
  roundRect: '圆角矩形',
  ellipse: '椭圆',
  line: '直线',
  arrow: '箭头',
  picture: '独立图片',
  vector: '自由曲线',
}
export const isLine = (o) => ['line', 'arrow'].includes(o.type)
export const clamp = (n, a, b) => Math.max(a, Math.min(b, n))
export const font = (o) => (o.bold ? 'bold ' : '') + o.size + 'px "' + o.font + '", "PingFang SC", sans-serif'
export const center = (o) => [o.x + o.w / 2, o.y + o.h / 2]
export function fit(o, w, h) {
  if (o.type === 'picture') {
    const ratio = o.crop.w / o.crop.h
    o.w = Math.min(o.w, h * ratio, w)
    o.h = o.w / ratio
  }
  o.w = clamp(o.w, 1, w)
  o.h = clamp(o.h, 1, h)
  o.x = clamp(o.x, 0, w - o.w)
  o.y = clamp(o.y, 0, h - o.h)
  return o
}
export function colorAt(c, x, y) {
  const px = c.getImageData(
    clamp(Math.round(x), 0, c.canvas.width - 1),
    clamp(Math.round(y), 0, c.canvas.height - 1),
    1,
    1,
  ).data
  return hex(...px)
}
export function create(type, box, source) {
  const { x, y, w, h } = box
  const o = { type, x, y, w, h }
  if (type === 'picture') return { ...o, crop: { ...box }, trim: false }
  if (type === 'text')
    return {
      ...o,
      text: '文字',
      fill: '#17263c',
      size: Math.max(2, Math.round(Math.min(h * 0.7, w * 0.46))),
      align: 'center',
      font: 'Arial',
      bold: false,
    }
  let fill = colorAt(source, ...center(o))
  // An empty gap is a common place for a connector. Use a contrasting
  // colour there, instead of sampling the blank background as the stroke.
  if (isLine(o)) {
    const [r, g, b] = [1, 3, 5].map((i) => parseInt(fill.slice(i, i + 2), 16))
    fill = r * 0.299 + g * 0.587 + b * 0.114 > 145 ? '#17263c' : '#ffffff'
  }
  if (w * h < 2000000 && !isLine(o)) fill = dominant(source.getImageData(x, y, w, h).data, w, h, false)
  return {
    ...o,
    fill,
    stroke: '#16263d',
    weight: isLine(o) ? Math.max(2, Math.round(source.canvas.width / 400)) : 0,
    transparent: false,
  }
}
export function cropImage(source, o) {
  const { x, y, w, h } = o.crop
  const canvas = document.createElement('canvas')
  canvas.width = w
  canvas.height = h
  const g = canvas.getContext('2d')
  g.drawImage(source, x, y, w, h, 0, 0, w, h)
  if (o.trim) g.putImageData(cutout(g.getImageData(0, 0, w, h)), 0, 0)
  return canvas
}
export function endpoints(o) {
  const { x, y, w, h } = o
  return [x + (o.flipX ? w : 0), y + (o.flipY ? h : 0), x + (o.flipX ? 0 : w), y + (o.flipY ? 0 : h)]
}
export function vectorPath(g, o) {
  g.beginPath()
  for (const points of o.paths) {
    g.moveTo(o.x + points[0] * o.w, o.y + points[1] * o.h)
    for (let j = 2; j < points.length; j += 2) g.lineTo(o.x + points[j] * o.w, o.y + points[j + 1] * o.h)
    g.closePath()
  }
}
export function paint(g, o, picture) {
  const { x, y, w, h, type } = o
  if (type === 'picture') {
    g.drawImage(picture(o), x, y, w, h)
    return
  }
  g.save()
  g.fillStyle = o.fill
  g.strokeStyle = o.stroke || o.fill
  g.lineWidth = o.weight || 1
  if (type === 'text') {
    g.font = font(o)
    g.textAlign = o.align
    g.textBaseline = 'middle'
    const lines = o.text.split('\n')
    if (o.vertical) {
      g.translate(x + w / 2, y + h / 2)
      g.rotate(-Math.PI / 2)
      const tx = o.align === 'left' ? -h / 2 : o.align === 'right' ? h / 2 : 0
      lines.forEach((line, i) => g.fillText(line, tx, (i - (lines.length - 1) / 2) * o.size * 1.15))
      g.restore()
      return
    }
    const tx = x + (o.align === 'center' ? w / 2 : o.align === 'right' ? w : 0)
    lines.forEach((row, i) => g.fillText(row, tx, y + h / 2 + (i - (lines.length - 1) / 2) * o.size * 1.15))
  } else if (o.type === 'vector') {
    vectorPath(g, o)
    if (!o.transparent) g.fill('evenodd')
    if (o.weight) g.stroke()
  } else if (isLine(o)) {
    const [ax, ay, bx, by] = endpoints(o)
    g.beginPath()
    if (o.dashed) g.setLineDash([o.weight * 3, o.weight * 3])
    g.moveTo(ax, ay)
    g.lineTo(bx, by)
    g.strokeStyle = o.fill
    g.stroke()
    if (o.type === 'arrow') {
      const angle = Math.atan2(by - ay, bx - ax)
      const length = Math.min(Math.hypot(h, w) * 0.5, (o.weight || 1) * 4)
      g.beginPath()
      g.moveTo(bx, by)
      for (const delta of [-0.42, 0.42])
        g.lineTo(bx - length * Math.cos(angle + delta), by - length * Math.sin(angle + delta))
      g.closePath()
      g.fill()
    }
  } else {
    g.beginPath()
    if (type === 'ellipse') g.ellipse(x + w / 2, y + h / 2, w / 2, h / 2, 0, 0, Math.PI * 2)
    else g.roundRect(x, y, w, h, type === 'roundRect' ? Math.min(w, h) * 0.16 : 0)
    if (!o.transparent) g.fill()
    if (o.weight) g.stroke()
  }
  g.restore()
}
export function validate(model) {
  const { width, height, objects } = model
  if (!objects.length) return '请先重建至少一个对象。'
  const g = document.createElement('canvas').getContext('2d')
  for (const [i, o] of objects.entries()) {
    const at = '第 ' + (i + 1) + ' 个对象'
    if (
      ![o.x, o.y, o.w, o.h].every(Number.isFinite) ||
      o.x < 0 ||
      o.y < 0 ||
      o.x + o.w > width + 0.01 ||
      o.y + o.h > height + 0.01
    )
      return at + ' 已超出画布。'
    if (o.type === 'text') {
      if (!o.text.trim()) return at + ' 缺少文字。'
      const lines = o.text.split('\n')
      g.font = font(o)
      if (
        lines.some((row) => g.measureText(row).width > (o.vertical ? o.h : o.w) * 1.04) ||
        o.size * lines.length * 1.1 > (o.vertical ? o.w : o.h) * 1.1
      )
        return at + ' 文字超出范围，请减小字号或加大文本框。'
    }
    if (
      o.type === 'picture' &&
      (o.w * o.h > width * height * 0.55 || o.crop.w * o.crop.h > width * height * 0.55)
    )
      return at + ' 覆盖了大半页面，请只裁独立素材。'
    if (o.transparent && !o.weight) return at + ' 无填充也无边框。'
  }
  return ''
}
