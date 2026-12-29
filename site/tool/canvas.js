import { separate } from './split.js'
import { $, notify } from './ui.js'
import { fit, paint, vectorPath, clamp, isLine, colorAt, endpoints, create } from './scene.js'

const icons = {
  select: 'M5 3l14 10-6 1 4 6-3 1-4-6-4 5Z',
  text: 'M4 7V4h16v3m-8-3v16m-4 0h8',
  rect: 'M3 5h18v14H3z',
  roundRect: 'M8 5h8q5 0 5 5v4q0 5-5 5H8q-5 0-5-5v-4q0-5 5-5Z',
  ellipse: 'M2 12a10 8 0 1 0 20 0 10 8 0 1 0-20 0',
  line: 'M4 20 20 4',
  arrow: 'M4 20 20 4m-11 0h11v11',
  picture: 'M3 3h18v18H3zM4 17l5-6 4 3 3-4 5 6M11 8a1 1 0 1 0-2 0 1 1 0 1 0 2 0',
}
const hitContext = document.createElement('canvas').getContext('2d')
function hit(o, x, y, tol) {
  if (isLine(o)) {
    const [ax, ay, bx, by] = endpoints(o)
    const dx = bx - ax,
      dy = by - ay
    const t = clamp(((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy), 0, 1)
    return Math.hypot(x - ax - dx * t, y - ay - dy * t) < Math.max(tol, o.weight / 2)
  }
  if (x < o.x || x > o.x + o.w || y < o.y || y > o.y + o.h) return false
  if (o.type === 'vector') {
    vectorPath(hitContext, o)
    hitContext.lineWidth = Math.max(4, o.weight)
    return (!o.transparent && hitContext.isPointInPath(x, y, 'evenodd')) || hitContext.isPointInStroke(x, y)
  }
  if (o.type === 'ellipse') return ((x - o.x) / o.w - 0.5) ** 2 + ((y - o.y) / o.h - 0.5) ** 2 <= 0.25
  return true
}

export function editor({ source, model, selected, select, remember, refresh, picture, add, editable }) {
  const canvas = $('canvas')
  const c = canvas.getContext('2d', { alpha: false })
  const views = [...document.querySelectorAll('[data-view]')]
  const types = [...document.querySelectorAll('[data-type]')]
  let view = 'overlay',
    tool = 'select',
    drag,
    raf
  function render() {
    const { width, height, bg, objects } = model()
    const scale = Math.min(1, 2400 / Math.max(width, height))
    const w = Math.round(width * scale),
      h = Math.round(height * scale)
    if (canvas.width !== w || canvas.height !== h) {
      canvas.width = w
      canvas.height = h
    }
    c.setTransform(w / width, 0, 0, h / height, 0, 0)
    if (view === 'preview') {
      c.fillStyle = bg
      c.fillRect(0, 0, width, height)
      for (const o of objects) paint(c, o, picture)
    } else {
      c.drawImage(source, 0, 0)
      if (view === 'source') return
    }
    const px = width / Math.max(1, canvas.clientWidth)
    const o = selected()
    if (view === 'overlay') {
      c.strokeStyle = '#155dce9c'
      c.setLineDash([5 * px, 3 * px])
      c.lineWidth = px
      for (const a of objects) if (a !== o) c.strokeRect(a.x, a.y, a.w, a.h)
      c.setLineDash([])
    }
    const box = drag?.box || o
    if (box && tool !== 'pick') {
      const { x, y, w: ow, h: oh } = box
      c.lineWidth = 3 * px
      c.strokeStyle = '#ffffffd9'
      c.strokeRect(x, y, ow, oh)
      c.lineWidth = 1.6 * px
      c.strokeStyle = '#1457dc'
      c.strokeRect(x, y, ow, oh)
      c.fillStyle = '#ffffff'
      for (const [ax, ay] of [
        [x, y],
        [x + ow, y],
        [x, y + oh],
        [x + ow, y + oh],
      ]) {
        c.fillRect(ax - 3 * px, ay - 3 * px, 6 * px, 6 * px)
        c.strokeRect(ax - 3 * px, ay - 3 * px, 6 * px, 6 * px)
      }
    }
  }
  function draw() {
    if (raf) return
    raf = requestAnimationFrame(() => {
      raf = 0
      render()
    })
  }
  function setView(value) {
    view = value
    for (const btn of views) btn.setAttribute('aria-pressed', value === btn.dataset.view)
    canvas.style.touchAction = value === 'source' ? 'auto' : 'none'
    if (view === 'source') setTool('select')
    if (tool === 'pick' && view !== 'overlay') setTool('select')
    draw()
  }
  function setTool(value) {
    tool = value
    for (const btn of types) btn.setAttribute('aria-pressed', value === btn.dataset.type)
    $('split').setAttribute('aria-pressed', value === 'split')
    if (value === 'split') setView('preview')
    $('pick').setAttribute('aria-pressed', value === 'pick')
    if (value !== 'select' && (view === 'source' || value === 'picture' || value === 'pick'))
      setView('overlay')
    canvas.style.cursor = value === 'select' ? 'default' : 'crosshair'
    $('hint').textContent =
      value === 'select'
        ? '点选对象，拖动移动，拖角点缩放。方向键可微调。'
        : value === 'split'
          ? '在已选曲线上拖框，框内笔画将成为独立对象。按 Esc 取消。'
          : value === 'pick'
            ? '在原图上点选所需颜色。'
            : value === 'picture'
              ? '拖框裁取局部素材，保留原始宽高比。'
              : '在画布上拖框添加对象。按 Esc 取消。'
    draw()
  }
  for (const btn of views) btn.onclick = () => setView(btn.dataset.view)
  for (const btn of types) {
    const type = btn.dataset.type
    btn.insertAdjacentHTML(
      'afterbegin',
      '<svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linejoin="round" stroke-linecap="round"><path d="' +
        icons[type] +
        '"/></svg>',
    )
    btn.onclick = () => setTool(type)
  }
  $('split').onclick = () => {
    setTool(tool === 'split' ? 'select' : 'split')
    if (tool === 'split') canvas.scrollIntoView({ block: 'nearest' })
  }
  $('pick').onclick = () => setTool(tool === 'pick' ? 'select' : 'pick')
  $('zoom').onchange = () => {
    const k = Number($('zoom').value)
    canvas.style.width = k * 100 + '%'
    canvas.style.maxWidth = 'calc((72vh - 36px) * ' + (k * model().width) / model().height + ')'
    draw()
  }
  new ResizeObserver(draw).observe(canvas)
  const point = (e) => {
    const rect = canvas.getBoundingClientRect()
    return [
      clamp(Math.round(((e.clientX - rect.left) * model().width) / rect.width), 0, model().width),
      clamp(Math.round(((e.clientY - rect.top) * model().height) / rect.height), 0, model().height),
    ]
  }
  function corner(o, x, y, tol) {
    if (!o) return
    for (const a of [1, 0])
      for (const b of [1, 0]) {
        if (Math.hypot(x - o.x - a * o.w, y - o.y - b * o.h) < tol) return { a, b }
      }
  }
  canvas.onpointerdown = (e) => {
    if (view === 'source' || !editable() || e.button !== 0 || drag) return
    const [x, y] = point(e)
    const { objects, width } = model()
    const tol = ((e.pointerType === 'touch' ? 17 : 8) * width) / canvas.clientWidth
    canvas.focus({ preventScroll: true })
    if (tool === 'pick') {
      if (selected()) {
        remember()
        selected().fill = colorAt(source.getContext('2d'), x, y)
        delete selected().source
      }
      setTool('select')
      setView('preview')
      refresh()
      return
    }
    if (tool === 'select') {
      const handle = corner(selected(), x, y, tol)
      if (!handle) select(objects.findLastIndex((o) => hit(o, x, y, tol)))
      if (!selected()) return
      drag = { x, y, handle, start: { ...selected() }, id: e.pointerId }
    } else drag = { x, y, id: e.pointerId, type: tool }
    canvas.setPointerCapture(e.pointerId)
  }
  canvas.onpointermove = (e) => {
    const [x, y] = point(e)
    const o = selected()
    const { width, height } = model()
    if (!drag) {
      if (view !== 'source' && tool === 'select') {
        const handle = corner(o, x, y, (9 * width) / canvas.clientWidth)
        canvas.style.cursor = handle
          ? handle.a === handle.b
            ? 'nwse-resize'
            : 'nesw-resize'
          : o && hit(o, x, y, (8 * width) / canvas.clientWidth)
            ? 'move'
            : 'default'
      }
      return
    }
    if (drag.id !== e.pointerId) return
    const dx = x - drag.x,
      dy = y - drag.y
    if (drag.type) {
      drag.box = { x: Math.min(drag.x, x), y: Math.min(drag.y, y), w: Math.abs(dx), h: Math.abs(dy) }
      drag.flipX = dx < 0
      drag.flipY = dy < 0
      draw()
    } else if (o) {
      if (!drag.changed && (dx || dy)) {
        remember()
        drag.changed = true
      }
      if (!drag.changed) return
      delete o.source
      const s = drag.start
      if (drag.handle) {
        const { a, b } = drag.handle
        o.w = clamp(s.w + (a ? dx : -dx), 1, a ? width - s.x : s.x + s.w)
        o.h = clamp(s.h + (b ? dy : -dy), 1, b ? height - s.y : s.y + s.h)
        if (o.type === 'picture') {
          const ratio = o.crop.w / o.crop.h
          if (Math.abs(dy) * ratio > Math.abs(dx)) o.w = o.h * ratio
          o.w = Math.min(o.w, (b ? height - s.y : s.y + s.h) * ratio, a ? width - s.x : s.x + s.w)
          o.h = o.w / ratio
        }
        o.x = a ? s.x : s.x + s.w - o.w
        o.y = b ? s.y : s.y + s.h - o.h
      } else {
        o.x = s.x + dx
        o.y = s.y + dy
      }
      fit(o, width, height)
      refresh('drag')
    }
  }
  canvas.onpointerup = (e) => {
    if (!drag || drag.id !== e.pointerId) return
    const { width, height } = model()
    const { box, type, flipX, flipY } = drag
    drag = null
    if (type) {
      if (!box || Math.max(box.w, box.h) < 3 || (!isLine({ type }) && Math.min(box.w, box.h) < 3)) {
        notify('请按住并拖动，画出对象范围。')
        draw()
        return
      }
      box.w = Math.max(box.w, 1)
      box.h = Math.max(box.h, 1)
      box.x = Math.min(box.x, width - box.w)
      box.y = Math.min(box.y, height - box.h)
      if (type === 'picture' && box.w * box.h > width * height * 0.55) {
        notify('仅裁独立图像，请选取小于整页 55% 的区域。')
        draw()
        return
      }
      if (type === 'split') {
        const m = model(),
          idx = m.objects.indexOf(selected())
        const pieces = separate(selected(), box)
        setTool('select')
        if (m.objects.length >= 500) return notify('已达到单页 500 个对象上限。')
        if (!pieces) return notify('请在选中曲线上框住部分笔画，框内外都要有内容。')
        remember()
        m.objects.splice(idx, 1, ...pieces)
        select(idx + 1)
        return
      }
      const o = create(type, box, source.getContext('2d'))
      if (isLine(o)) Object.assign(o, { flipX, flipY })
      setTool('select')
      add(o)
      if (type === 'text') {
        $('text').focus({ preventScroll: true })
        $('text').select()
      }
    }
    refresh()
  }
  canvas.onpointercancel = () => {
    drag = null
    refresh()
  }
  window.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') {
      drag = null
      setTool('select')
      select(-1)
    }
  })
  return {
    draw,
    setTool,
    setView,
    reset(view) {
      drag = null
      $('zoom').value = '1'
      $('zoom').onchange()
      setTool('select')
      setView(view)
    },
  }
}
