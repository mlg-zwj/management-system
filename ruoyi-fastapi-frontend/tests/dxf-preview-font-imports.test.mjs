import { readFileSync } from 'node:fs'
import { resolve } from 'node:path'
import assert from 'node:assert/strict'

const source = readFileSync(resolve('src/components/DxfPreview/index.vue'), 'utf8')
const packageJson = JSON.parse(readFileSync(resolve('package.json'), 'utf8'))

assert.doesNotMatch(
  source,
  /@fontsource\/noto-sans-mono/,
  'DxfPreview should not import the unpinned noto-sans-mono package'
)

assert.match(
  source,
  /@fontsource\/noto-sans\/files\/noto-sans-latin-400-normal\.woff\?url/,
  'DxfPreview should keep using the installed latin Noto Sans font'
)

assert.equal(
  packageJson.dependencies['@fontsource/noto-sans-mono'],
  undefined,
  'package.json should not declare an unused font package missing from package-lock'
)
