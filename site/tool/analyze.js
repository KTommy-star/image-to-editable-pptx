import { shapes, prepare } from './detect.js'
self.onmessage = ({ data: { image, scale, ocr, objects, bg } }) => {
  if (ocr) {
    const pixels = prepare(image, scale, objects, bg)
    postMessage({ pixels }, [pixels.buffer])
  } else postMessage(shapes(image, scale))
}
