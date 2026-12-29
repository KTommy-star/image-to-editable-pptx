import { method } from './trace.js'
self.onmessage = ({ data: { image, scale } }) => {
  try {
    const result = method(image, scale)
    postMessage(result, [result.clean.buffer])
  } catch (e) {
    postMessage({ error: e.message })
  }
}
