import { hex } from './detect.js'

function splitLines(blocks) {
  const rows = []
  for (const block of blocks || [])
    for (const p of block.paragraphs)
      for (const line of p.lines) {
        const words = line.words || []
        let group = []
        const flush = () => {
          if (!group.length) return
          const x = group[0].bbox.x0,
            r = group.at(-1).bbox.x1
          const y = Math.min(...group.map((w) => w.bbox.y0)),
            b = Math.max(...group.map((w) => w.bbox.y1))
          const text = group
            .map((w) => w.text.trim())
            .join(' ')
            .replace(/([\u3400-\u9fff]) +(?=[\u3400-\u9fff。，])/g, '$1')
            .replace(/[\x00-\x1f]/g, '')
            .trim()
          const confidence = group.reduce((n, w) => n + w.confidence, 0) / group.length
          if (text && r > x && b > y && /[\p{L}\p{N}]/u.test(text) && (confidence >= 30 || text.length > 3))
            rows.push({ text, x, y, w: r - x, h: b - y, confidence })
          group = []
        }
        for (const word of words) {
          const prev = group.at(-1)
          if (prev && word.bbox.x0 - prev.bbox.x1 > Math.max(12, (line.bbox.y1 - line.bbox.y0) * 1.2)) flush()
          group.push(word)
        }
        flush()
      }
  return rows.slice(0, 240)
}

export async function recognize(canvas, lang, progress, controller) {
  const { default: T } = await import('./vendor/tesseract.esm.min.js')
  if (controller.cancelled) return []
  const base = new URL('./vendor/', import.meta.url).href
  let rejectLoad
  const failure = new Promise((_, reject) => {
    rejectLoad = reject
  })
  const engine = await Promise.race([
    failure,
    T.createWorker(lang, 1, {
      workerPath: base + 'worker.min.js',
      workerBlobURL: false,
      corePath: base,
      langPath: base,
      cacheMethod: 'none',
      logger: (m) => {
        if (m.status === 'recognizing text') progress('文字识别 ' + Math.round(m.progress * 100) + '%')
        else if (m.status.includes('language')) progress('加载本地语言包…')
      },
      errorHandler: () => rejectLoad(Error('识别失败，请检查浏览器兼容性。')),
    }),
  ])
  controller.worker = engine
  try {
    if (controller.cancelled) return []
    await engine.setParameters({ tessedit_pageseg_mode: T.PSM.SPARSE_TEXT, user_defined_dpi: '200' })
    const { data } = await engine.recognize(canvas, {}, { text: true, blocks: true })
    return splitLines(data.blocks)
  } finally {
    await engine.terminate()
  }
}

export function textObjects(rows, raw, mask, sourceW, sourceH) {
  const { width, height, data } = raw
  const scale = sourceW / width
  const ctx = document.createElement('canvas').getContext('2d')
  const objects = []
  for (const row of rows) {
    const colors = new Map()
    let fill = '#1b263a',
      best = 0
    for (let y = row.y; y < Math.min(height, row.y + row.h); y++)
      for (let x = row.x; x < Math.min(width, row.x + row.w); x++) {
        const k = (y * width + x) * 4
        if (mask[k] > 65) continue
        const id = (data[k] >> 4) * 256 + (data[k + 1] >> 4) * 16 + (data[k + 2] >> 4)
        const n = (colors.get(id) || 0) + 1
        colors.set(id, n)
        if (n > best) {
          best = n
          fill = hex(data[k], data[k + 1], data[k + 2])
        }
      }
    const font = /[\u3400-\u9fff]/u.test(row.text) ? 'Microsoft YaHei' : 'Arial'
    ctx.font = '100px "' + font + '",sans-serif'
    const metrics = ctx.measureText(row.text)
    const ink = Math.max(20, metrics.actualBoundingBoxAscent + metrics.actualBoundingBoxDescent)
    const size =
      Math.round(Math.max(2, Math.min((row.h * 100) / ink, (row.w * 104) / metrics.width) * scale) * 10) / 10
    const w = Math.min(sourceW, Math.ceil(Math.max(row.w * scale, (metrics.width * size) / 100) * 1.08))
    const h = Math.min(sourceH, Math.ceil(1.22 * size))
    const x = Math.max(0, Math.min(sourceW - w, Math.round((row.x + row.w / 2) * scale - w / 2)))
    const y = Math.max(0, Math.min(sourceH - h, Math.round((row.y + row.h / 2) * scale - h / 2)))
    objects.push({
      type: 'text',
      source: 'ocr',
      text: row.text,
      x,
      y,
      w,
      h,
      size,
      font,
      fill,
      align: 'center',
      bold: false,
      confidence: Math.round(row.confidence),
    })
  }
  return objects
}
