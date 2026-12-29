import { recognize } from './ocr.js'
import { fit } from './scene.js'

export function traceImage(g, scale, job) {
  const image = g.getImageData(0, 0, g.canvas.width, g.canvas.height)
  return new Promise((resolve, reject) => {
    const worker = new Worker(new URL('method-worker.js', import.meta.url), { type: 'module' })
    job.worker = {
      terminate() {
        worker.terminate()
        resolve(null)
      },
    }
    worker.onmessage = ({ data }) => {
      worker.terminate()
      if (data.error) reject(Error(data.error))
      else resolve(data)
    }
    worker.onerror = () => {
      worker.terminate()
      reject(Error('拆解失败，请尝试较小的图。'))
    }
    worker.postMessage({ image, scale }, [image.data.buffer])
  })
}

// Lay out isolated labels at a consistent x-height. OCR never sees
// frame edges, long branches, photographs or the figure background.
export async function readLabels(result, g, scale, width, height, lang, progress, job) {
  const { labels, clean, objects } = result
  if (!labels.length) return objects
  const sheet = document.createElement('canvas')
  const ctx = sheet.getContext('2d')
  const row = 64
  // Cap the OCR bitmap and keep each dimension inside mobile canvas limits.
  const pitch = Math.min(row, Math.floor(12000 / labels.length))
  sheet.width = Math.ceil(
    Math.max(180, ...labels.map((o) => Math.min(1000, 32 * (o.vertical ? o.h / o.w : o.w / o.h)))) + 64,
  )
  sheet.height = Math.max(row, labels.length * pitch)
  ctx.fillStyle = '#fff'
  ctx.fillRect(0, 0, sheet.width, sheet.height)
  g.putImageData(new ImageData(clean, g.canvas.width, g.canvas.height), 0, 0)
  labels.forEach((o, i) => {
    const target = pitch / 2
    const ratio = o.vertical ? Math.min(target / o.w, 1000 / o.h) : Math.min(target / o.h, 1000 / o.w)
    ctx.save()
    ctx.translate(32, i * pitch + Math.floor(pitch * 0.22))
    if (o.vertical) {
      ctx.translate(o.h * ratio, 0)
      ctx.rotate(Math.PI / 2)
    }
    ctx.drawImage(
      g.canvas,
      o.x / scale,
      o.y / scale,
      o.w / scale,
      o.h / scale,
      0,
      0,
      o.w * ratio,
      o.h * ratio,
    )
    ctx.restore()
  })
  let rows = []
  try {
    rows = await recognize(sheet, lang, progress, job)
  } catch {
    result.ocrFailed = true
  }
  sheet.width = sheet.height = 1
  if (job.cancelled) return []
  for (const [i, o] of labels.entries()) {
    const words = rows.filter((r) => Math.floor((r.y + r.h / 2) / pitch) === i)
    const text = words.map((r) => r.text).join(' ')
    const confidence = words.length ? Math.round(Math.min(...words.map((r) => r.confidence))) : 0
    const font = /[\u3400-\u9fff]/u.test(text) ? 'Microsoft YaHei' : 'Arial'
    ctx.font = '100px "' + font + '"'
    const m = ctx.measureText(text)
    const length = o.vertical ? o.h : o.w,
      thick = o.vertical ? o.w : o.h
    const size = Math.min(
      (thick * 100) / Math.max(30, m.actualBoundingBoxAscent + m.actualBoundingBoxDescent),
      (length * 100) / m.width,
    )
    const count = text.replace(/[^\p{L}\p{N}]/gu, '').length
    const plausible =
      !o.glyphs || /[\u3400-\u9fff]/u.test(text) || Math.abs(count - o.glyphs) <= Math.max(1, o.glyphs * 0.15)
    if (
      text &&
      !/\p{L}[:,]\s+\p{Ll}/u.test(text) &&
      !/^[^a-zA-Z0-9\u3400-\u9fff(]+/.test(text) &&
      plausible &&
      confidence >= 78 &&
      size > thick * 0.79 &&
      size < thick * 2
    ) {
      const h = o.vertical ? o.h * 1.06 : size * 1.18,
        w = o.vertical ? size * 1.18 : o.w * 1.06
      objects.push(
        fit(
          {
            type: 'text',
            text,
            vertical: !!o.vertical,
            confidence,
            source: 'ocr',
            font,
            bold: false,
            fill: o.fill,
            align: 'center',
            size,
            x: o.x + (o.w - w) / 2,
            y: o.y + (o.h - h) / 2,
            w,
            h,
            outline: o,
          },
          width,
          height,
        ),
      )
    } else objects.push({ ...o, guess: text || '', label: true })
  }
  return objects
}
