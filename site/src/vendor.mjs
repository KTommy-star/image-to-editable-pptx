// Build only the runtime modules this page uses. No CDN or visitors' files at build time.
import { cpSync, mkdirSync, readFileSync, readdirSync, writeFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { gzipSync, gunzipSync } from 'node:zlib'
import { build } from 'esbuild'

process.chdir(fileURLToPath(new URL('.', import.meta.url)))
const out = '../tool/vendor'
mkdirSync(out, { recursive: true })
const packages = new Set()
const copy = (pkg, file, name = file.split('/').pop()) => {
  packages.add(pkg)
  cpSync('node_modules/' + pkg + '/' + file, out + '/' + name, { recursive: true })
}

async function bundle(file, contents) {
  const result = await build({
    stdin: { contents, resolveDir: process.cwd() },
    outfile: out + '/' + file,
    bundle: true,
    format: 'esm',
    platform: 'browser',
    target: 'es2022',
    minify: true,
    metafile: true,
    legalComments: 'inline',
  })
  for (const source of Object.keys(result.metafile.inputs)) {
    const pkg = source.match(/^node_modules\/((?:@[^/]+\/)?[^/]+)/)?.[1]
    if (pkg) packages.add(pkg)
  }
}
await bundle(
  'slides.js',
  "export {default as Presentation} from 'pptxgenjs'; export { unzipSync, strFromU8 } from 'fflate'",
)
for (const file of ['tesseract.esm.min.js', 'worker.min.js', 'worker.min.js.LICENSE.txt']) {
  copy('tesseract.js', 'dist/' + file)
}
for (const variant of ['', '-simd', '-relaxedsimd']) {
  copy('tesseract.js-core', 'tesseract-core' + variant + '-lstm.wasm.js')
}
for (const lang of ['eng', 'chi_sim']) {
  copy('@tesseract.js-data/' + lang, '4.0.0_best_int/' + lang + '.traineddata.gz')
}

// The upstream Simplified Chinese file still configures the legacy classifier.
// Comment out only its retired flags. Keep offsets and all model data intact.
const chinese = out + '/chi_sim.traineddata.gz'
const bytes = gunzipSync(readFileSync(chinese))
const offset = (i) => Number(bytes.readBigInt64LE(4 + i * 8))
if (bytes.readUInt32LE(0) !== 24 || offset(0) !== 196 || offset(17) !== 2162) {
  throw Error('Review the new Tesseract data layout before updating chi_sim.')
}
const config = bytes.subarray(offset(0), offset(17))
const legacy =
  /^(language_model_ngram_\w+|language_model_use_sigmoidal_certainty|segsearch_max_char_wh_ratio|classify_integer_matcher_multiplier|assume_fixed_pitch_char_segment|allow_blob_division)\s/gm
for (const hit of config.toString('latin1').matchAll(legacy)) config[hit.index] = 35
writeFileSync(chinese, gzipSync(bytes, { level: 9 }))

const notices = [
  'chi_sim.traineddata: disabled legacy classifier options in the config section for Tesseract.js LSTM. Model data unmodified.',
]
for (const pkg of [...packages].sort()) {
  const base = 'node_modules/' + pkg + '/'
  const info = JSON.parse(readFileSync(base + 'package.json'))
  const header = pkg + ' ' + info.version + ' · ' + info.license + ' · https://www.npmjs.com/package/' + pkg
  const licenses = readdirSync(base).filter((f) => /^(license|copying|notice)(\.|$)/i.test(f))
  notices.push([header, ...licenses.map((f) => readFileSync(base + f, 'utf8'))].join('\n'))
}
writeFileSync(out + '/licenses.txt', notices.join('\n\n'))
