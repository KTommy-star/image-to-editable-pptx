import { $, notify, fileInput, download } from './ui.js'
import { demo } from './demo.js'
import { editor } from './canvas.js'
import { fit, font, clamp, isLine, names, cropImage, validate } from './scene.js'

const source = document.createElement('canvas')
const original = source.getContext('2d', { willReadFrequently: true, alpha: false })
const props = [
  'x',
  'y',
  'w',
  'h',
  'weight',
  'transparent',
  'trim',
  'text',
  'size',
  'font',
  'align',
  'bold',
  'fill',
  'stroke',
]
let model,
  index = -1,
  name,
  revision = 0,
  busy = false,
  processing
let history = [],
  future = [],
  field
let crops = new Map()
const selected = () => model.objects[index]
const editable = () => !busy
const message = (s) => {
  $('message').textContent = s
}
function picture(o) {
  const key = [...Object.values(o.crop), o.trim].join(':')
  if (!crops.has(key)) {
    let pixels = o.crop.w * o.crop.h
    for (const item of crops.values()) pixels += item.width * item.height
    while (crops.size && (crops.size >= 32 || pixels > 14e6)) {
      const [id, old] = crops.entries().next().value
      pixels -= old.width * old.height
      crops.delete(id)
    }
    crops.set(key, cropImage(source, o))
  }
  return crops.get(key)
}
const board = editor({
  source,
  model: () => model,
  selected,
  select,
  remember,
  refresh,
  picture,
  add,
  editable,
})

function state() {
  return { model: structuredClone(model), index }
}
function remember(id) {
  if (field && field === id) return
  field = id
  history.push(state())
  if (history.length > 50) history.shift()
  future = []
  $('report').className = 'hint'
  $('report').textContent = '仅导出已重建的对象，描摹底图不会写入幻灯片。'
}
function restore(from, to) {
  if (!editable() || !from.length) return
  to.push(state())
  const saved = from.pop()
  model = saved.model
  board.setTool('select')
  select(saved.index)
  $('report').textContent = '可在重建预览中核对修改，再导出。'
  $('report').className = 'hint'
}
$('undo').onclick = () => restore(history, future)
$('redo').onclick = () => restore(future, history)
function select(i) {
  index = i
  field = null
  refresh()
  const row = $('layers').querySelector('[aria-pressed=true]')
  if (row) {
    const box = $('layers')
    const d = row.getBoundingClientRect().top - box.getBoundingClientRect().top
    if (d < 0 || d + row.offsetHeight > box.clientHeight)
      box.scrollTop += d - box.clientHeight / 2 + row.offsetHeight / 2
  }
}
function add(o) {
  if (
    o.type === 'picture' &&
    o.crop.w * o.crop.h + model.objects.reduce((n, obj) => n + (obj.crop ? obj.crop.w * obj.crop.h : 0), 0) >
      24e6
  ) {
    notify('局部图片总计最多 2400 万像素，请缩小裁取范围。')
    return
  }
  if (model.objects.length >= 500) {
    notify('一页最多 500 个对象，请先精简图层。')
    return
  }
  remember()
  model.objects.push(fit(o, model.width, model.height))
  select(model.objects.length - 1)
}
function layers() {
  const nodes = document.createDocumentFragment()
  for (let i = model.objects.length - 1; i >= 0; i--) {
    const o = model.objects[i]
    const btn = document.createElement('button')
    btn.setAttribute('aria-pressed', i === index)
    const chip = document.createElement('i')
    chip.style.background = o.transparent ? 'transparent' : o.fill || 'var(--wash)'
    const label = document.createElement('span')
    label.textContent = i + 1 + '  ' + (o.type === 'text' ? o.text || '空文本' : names[o.type])
    if (o.source === 'ocr' && o.confidence < 70) {
      label.textContent = '待核对 ' + o.confidence + '% · ' + label.textContent
      btn.classList.add('warn')
    }
    btn.title = label.textContent
    btn.append(chip, label)
    btn.onclick = () => {
      board.setTool('select')
      select(i)
      $('layers').querySelector('[aria-pressed=true]')?.focus({ preventScroll: true })
    }
    nodes.append(btn)
  }
  $('layers').replaceChildren(nodes)
}
function refresh(mode) {
  board.draw()
  const o = selected()
  if (mode !== 'drag') {
    const n = model.objects.length
    const t = model.objects.filter((a) => a.type === 'text').length
    const p = model.objects.filter((a) => a.type === 'picture').length
    $('stats').textContent = t + ' 段文字  ·  ' + (n - t - p) + ' 个形状  ·  ' + p + ' 张独立图片'
    $('undo').disabled = !history.length
    $('redo').disabled = !future.length
    $('clear').disabled = !n
    $('up').disabled = index === n - 1
    $('down').disabled = index <= 0
    $('bg').value = model.bg
    $('properties').hidden = !o
    $('empty').hidden = !!o
    $('kind').textContent = o
      ? names[o.type] +
        (o.source === 'ocr' && o.confidence !== undefined ? ' · 置信度 ' + o.confidence + '%' : '')
      : '未选择'
    layers()
  }
  if (!o) return
  const isText = o.type === 'text',
    pic = o.type === 'picture'
  $('words').hidden = $('textProps').hidden = !isText
  $('paint').hidden = pic
  $('cut').hidden = !pic
  $('strokeProps').hidden = pic || isText
  $('strokeLabel').hidden = $('noFill').hidden = isLine(o)
  $('weight').min = isLine(o) ? '0.1' : '0'
  for (const key of props) {
    if (o[key] === undefined || key === mode) continue
    if (typeof o[key] === 'boolean') $(key).checked = o[key]
    else $(key).value = typeof o[key] === 'number' ? +o[key].toFixed(2) : o[key]
  }
}

for (const id of [...props, 'bg']) {
  const input = $(id)
  input.oninput = () => {
    const o = selected()
    if ((!o && id !== 'bg') || !editable()) return
    let value = input.value
    if (input.type === 'checkbox') value = input.checked
    if (input.type === 'number') {
      if (!Number.isFinite(input.valueAsNumber)) return
      value = clamp(input.valueAsNumber, Number(input.min || 0), Number(input.max || 30000))
    }
    remember(id)
    if (id === 'bg') model.bg = value
    else {
      delete o.source
      o[id] = value
      if (o.type === 'picture' && id === 'h') o.w = (o.h * o.crop.w) / o.crop.h
      if (id === 'transparent' && o.transparent && !o.weight) o.weight = 2
      fit(o, model.width, model.height)
    }
    refresh(id)
  }
  input.onchange = input.onblur = () => {
    field = null
    refresh('drag')
  }
}
$('fitText').onclick = () => {
  const o = selected()
  if (o?.type !== 'text') return
  remember()
  delete o.source
  const g = document.createElement('canvas').getContext('2d')
  g.font = font({ ...o, size: 100 })
  const lines = o.text.split('\n')
  const longest = Math.max(...lines.map((row) => g.measureText(row).width), 1)
  o.size = Math.max(1, Math.floor(10 * Math.min(4096, (o.w * 98) / longest, o.h / lines.length / 1.17)) / 10)
  board.setView('preview')
  refresh()
}
function shift(n) {
  if (!selected() || !model.objects[index + n]) return
  remember()
  const obj = model.objects.splice(index, 1)[0]
  model.objects.splice(index + n, 0, obj)
  select(index + n)
}
$('up').onclick = () => shift(1)
$('down').onclick = () => shift(-1)
$('copy').onclick = () => {
  const o = selected()
  if (o) add({ ...o, x: o.x + 14, y: o.y + 14, source: 'manual' })
}
$('remove').onclick = () => {
  if (!selected()) return
  remember()
  model.objects.splice(index, 1)
  board.setTool('select')
  select(Math.min(index, model.objects.length - 1))
}
$('clear').onclick = () => {
  remember()
  model.objects = []
  board.setTool('select')
  select(-1)
  message('已清空对象，可以撤销。')
}
document.addEventListener('keydown', (e) => {
  if (!editable() || e.target.matches('input,textarea,select')) return
  if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'z') {
    e.preventDefault()
    $(e.shiftKey ? 'redo' : 'undo').click()
    return
  }
  if (!selected() || !['canvas', 'layers'].some((id) => $(id).contains(e.target))) return
  if (e.key === 'Delete' || e.key === 'Backspace') {
    e.preventDefault()
    $('remove').click()
  }
  const step = e.shiftKey ? 10 : 1
  const delta = { ArrowLeft: [-step, 0], ArrowRight: [step, 0], ArrowUp: [0, -step], ArrowDown: [0, step] }[
    e.key
  ]
  if (delta) {
    e.preventDefault()
    remember()
    const o = selected()
    delete o.source
    o.x += delta[0]
    o.y += delta[1]
    fit(o, model.width, model.height)
    refresh()
    $('canvas').focus({ preventScroll: true })
  }
})
function setBusy(value, ocr = false) {
  busy = value
  document.querySelector('.workspace').inert = value
  for (const key of ['file', 'demo', 'lang', 'export']) $(key).disabled = value
  $('ocr').disabled = value && !ocr
  $('ocr').textContent = ocr ? '取消识别' : '识别文字'
}
function reset(data, title, example = false) {
  revision++
  model = data
  crops.clear()
  name = title
  $('sourceName').textContent = title + '  ·  ' + model.width + ' × ' + model.height
  history = []
  future = []
  board.reset(example ? 'preview' : 'overlay')
  select(example ? model.objects.findIndex((o) => o.text === 'From signal to insight') : -1)
  $('report').textContent = '仅导出已重建的对象，描摹底图不会写入幻灯片。'
  $('report').className = 'hint'
}
function example() {
  reset(demo(source), '示例图', true)
  message('试着点选标题或形状，修改右侧属性。也可以打开、拖入或粘贴自己的图片。')
}
$('demo').onclick = example
function scaled(canvas, limit, maxScale = 1) {
  const image = document.createElement('canvas')
  const s = Math.min(maxScale, limit / Math.max(canvas.width, canvas.height))
  image.width = Math.max(1, Math.round(canvas.width * s))
  image.height = Math.max(1, Math.round(canvas.height * s))
  const g = image.getContext('2d', { willReadFrequently: true })
  g.fillStyle = '#fff'
  g.fillRect(0, 0, image.width, image.height)
  g.drawImage(canvas, 0, 0, image.width, image.height)
  return g
}
function analyze(g, scale, ocr = false) {
  const image = g.getImageData(0, 0, g.canvas.width, g.canvas.height)
  return new Promise((resolve, reject) => {
    const worker = new Worker(new URL('analyze.js', import.meta.url), { type: 'module' })
    worker.onmessage = (e) => {
      worker.terminate()
      resolve(e.data)
    }
    worker.onerror = () => {
      worker.terminate()
      reject(Error('图像分析未完成，请尝试较小的图片。'))
    }
    worker.postMessage({ image, scale, ocr, ...(ocr ? { objects: model.objects, bg: model.bg } : {}) }, [
      image.data.buffer,
    ])
  })
}
async function openImage(file) {
  if (!editable()) return
  if (!/^image\/(png|jpeg|webp)$/.test(file.type) || file.size > 45 * 1024 ** 2)
    throw Error('请选择 45 MB 以内的 PNG、JPEG 或 WebP。')
  setBusy(true)
  let bitmap
  try {
    message('读取图片，检查图形…')
    bitmap = await createImageBitmap(file)
    const { width, height } = bitmap
    if (width * height > 24e6 || Math.max(width, height) > 16000 || Math.min(width, height) < 16)
      throw Error('请使用边长在 16–16000 像素、总计不超过 2400 万像素的图片。')
    const g = scaled(bitmap, 1800)
    const { objects, bg } = await analyze(g, width / g.canvas.width)
    source.width = width
    source.height = height
    original.fillStyle = '#ffffff'
    original.fillRect(0, 0, width, height)
    original.drawImage(bitmap, 0, 0)
    reset({ width, height, bg, objects: objects.map((o) => fit(o, width, height)) }, file.name)
    message(
      '找到 ' +
        objects.length +
        ' 个候选对象。' +
        (objects.some((o) => o.source === 'plot') ? '图框内的散点保留为独立位图，无法逐点编辑。' : '') +
        '请核对图层，点击「识别文字」添加文本框。',
    )
  } catch (error) {
    message('图片未替换。')
    throw error
  } finally {
    bitmap?.close()
    setBusy(false)
  }
}
fileInput('file', openImage, 'drop')
document.addEventListener('paste', (e) => {
  const file = [...e.clipboardData.files].find((f) => f.type.startsWith('image/'))
  if (file) {
    e.preventDefault()
    openImage(file).catch((err) => notify(err.message))
  }
})

$('ocr').onclick = async () => {
  if (processing) {
    processing.cancelled = true
    processing.worker?.terminate()
    processing = null
    setBusy(false)
    message('已取消识别，保留原有对象。')
    return
  }
  const job = (processing = { cancelled: false })
  const current = revision
  setBusy(true, true)
  const progress = (info) => {
    if (!job.cancelled) message(info)
  }
  progress('准备在本机识别…')
  try {
    const g = scaled(source, 2600, 2)
    const { width, height } = g.canvas
    const [{ pixels }, { recognize, textObjects }] = await Promise.all([
      analyze(g, model.width / width, true),
      import('./ocr.js'),
    ])
    if (job.cancelled) return
    const raw = g.getImageData(0, 0, width, height)
    g.putImageData(new ImageData(pixels, width, height), 0, 0)
    const rows = await recognize(g.canvas, $('lang').value, progress, job)
    if (job.cancelled || current !== revision) return
    const keep = model.objects.filter((o) => o.source !== 'ocr')
    const found = textObjects(rows, raw, pixels, model.width, model.height)
      .filter(
        (next) =>
          !keep.some((o) => {
            if (o.type !== 'text') return false
            const x = next.x + next.w / 2,
              y = next.y + next.h / 2
            return x >= o.x && x <= o.x + o.w && y >= o.y && y <= o.y + o.h
          }),
      )
      .slice(0, 500 - keep.length)
    if (!found.length) {
      message('没有可添加的文字，请核对语言或用文字工具框选。')
      return
    }
    remember()
    model.objects = keep.concat(found)
    board.setView('preview')
    const firstUncertain = found.findIndex((o) => o.confidence < 70)
    select(keep.length + Math.max(0, firstUncertain))
    const unsure = found.filter((o) => o.confidence < 70).length
    message(
      '已添加 ' +
        found.length +
        ' 个文本框。' +
        (unsure ? '其中 ' + unsure + ' 个置信度偏低。' : '') +
        '请核对文字与字号后导出。',
    )
  } catch {
    progress('识别未完成，请检查所选语言包能否加载，或手动添加文本框。')
  } finally {
    if (processing === job) {
      processing = null
      setBusy(false)
    }
  }
}
$('export').onclick = async () => {
  const error = validate(model)
  if (error) {
    const match = /第 (\d+) 个对象/.exec(error)
    if (match) select(+match[1] - 1)
    notify(error)
    return
  }
  setBusy(true)
  message('正在生成幻灯片并检查 PPTX 结构…')
  try {
    const { makeSlides } = await import('./export.js')
    const { buffer, texts, shapes, pictures } = await makeSlides(model, picture)
    download(
      name.replace(/\.[^.]+$/, '') + '-editable.pptx',
      buffer,
      'application/vnd.openxmlformats-officedocument.presentationml.presentation',
    )
    $('report').className = 'hint success'
    $('report').textContent =
      'PPTX 核对通过 · ' + texts + ' 个文本框，' + shapes + ' 个原生形状，' + pictures + ' 张独立图片。'
    message('已导出 1 页 PPTX。请在 PowerPoint 中核对字体和细节。')
  } catch (err) {
    message('导出未完成。')
    notify(err.message)
  } finally {
    setBusy(false)
  }
}
example()
