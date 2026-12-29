import { Presentation, unzipSync, strFromU8 } from './vendor/slides.js'
import { names, isLine, validate } from './scene.js'

const color = (hex) => hex.slice(1).toUpperCase()
export async function makeSlides(model, picture) {
  const error = validate(model)
  if (error) throw Error(error)
  const { width, height, objects, bg } = model
  const ppt = new Presentation()
  const inch = Math.min(13.333333 / Math.max(width, height), 1)
  if (Math.min(width, height) * inch < 1) throw Error('图片长宽比过大，请按内容分段后分别导出。')
  ppt.defineLayout({ name: 'SOURCE', width: width * inch, height: height * inch })
  ppt.layout = 'SOURCE'
  ppt.author = 'image-to-editable-pptx'
  ppt.title = 'Editable slide'
  const slide = ppt.addSlide()
  slide.background = { color: color(bg) }
  for (const [i, o] of objects.entries()) {
    const box = {
      x: o.x * inch,
      y: o.y * inch,
      w: o.w * inch,
      h: o.h * inch,
      objectName: (o.label ? '待核对轮廓' : names[o.type]) + ' ' + (i + 1),
    }
    if (o.type === 'text') {
      slide.addText(o.text, {
        ...box,
        isTextBox: true,
        vert: o.vertical ? 'vert270' : 'horz',
        fontFace: o.font,
        fontSize: Math.max(0.5, o.size * inch * 72),
        color: color(o.fill),
        bold: o.bold,
        margin: 0,
        align: o.align,
        valign: 'middle',
        wrap: false,
        paraSpaceBefore: 0,
        paraSpaceAfter: 0,
        lineSpacingMultiple: 1,
        lang: /[\u3400-\u9fff]/.test(o.text) ? 'zh-CN' : 'en-US',
      })
    } else if (o.type === 'picture') {
      const data = picture(o).toDataURL('image/png')
      if (!data.startsWith('data:image/png')) throw Error('局部图片导出失败，请缩小素材。')
      slide.addImage({ ...box, data, altText: box.objectName })
    } else if (isLine(o)) {
      slide.addShape(ppt.ShapeType.line, {
        ...box,
        flipH: !!o.flipX,
        flipV: !!o.flipY,
        line: {
          color: color(o.fill),
          width: Math.max(0.25, o.weight * inch * 72),
          dashType: o.dashed ? 'dash' : 'solid',
          endArrowType: o.type === 'arrow' ? 'triangle' : 'none',
        },
      })
    } else {
      const custom = o.type === 'vector'
      const points = []
      if (custom)
        for (const path of o.paths) {
          for (let j = 0; j < path.length; j += 2)
            points.push({ x: path[j] * box.w, y: path[j + 1] * box.h, moveTo: j === 0 })
          points.push({ close: true })
        }
      slide.addShape(custom ? ppt.ShapeType.custGeom : ppt.ShapeType[o.type], {
        ...(custom ? { points } : {}),
        ...box,
        fill: { color: color(o.fill), transparency: o.transparent ? 100 : 0 },
        line: o.weight ? { color: color(o.stroke), width: o.weight * inch * 72 } : { transparency: 100 },
        ...(o.type === 'roundRect' ? { rectRadius: Math.min(o.w, o.h) * inch * 0.16 } : {}),
      })
    }
  }
  const buffer = await ppt.write({ outputType: 'arraybuffer', compression: true })
  const zip = unzipSync(new Uint8Array(buffer), { filter: (f) => f.name === 'ppt/slides/slide1.xml' })
  const xml = new DOMParser().parseFromString(strFromU8(zip['ppt/slides/slide1.xml']), 'application/xml')
  const nodes = (tag) => [...xml.getElementsByTagNameNS('*', tag)]
  const texts = nodes('sp').filter((n) => n.getElementsByTagNameNS('*', 't').length)
  const pictures = nodes('pic')
  const shapes = nodes('sp').length - texts.length + nodes('cxnSp').length
  if (
    nodes('parsererror').length ||
    texts.length !== objects.filter((o) => o.type === 'text').length ||
    nodes('custGeom').length !== objects.filter((o) => o.type === 'vector').length ||
    nodes('bodyPr').filter((n) => n.getAttribute('vert') === 'vert270').length !==
      objects.filter((o) => o.type === 'text' && o.vertical).length ||
    pictures.length !== objects.filter((o) => o.type === 'picture').length ||
    texts.length + pictures.length + shapes !== objects.length
  )
    throw Error('PPTX 结构核对未通过，请检查图层。')
  for (const pic of pictures) {
    const box = pic.getElementsByTagNameNS('*', 'ext')[0]
    const area = Number(box.getAttribute('cx')) * Number(box.getAttribute('cy'))
    if (area > width * height * (914400 * inch) ** 2 * 0.55001) throw Error('检测到过大的位图，已拦截。')
  }
  return { buffer, texts: texts.length, pictures: pictures.length, shapes }
}
