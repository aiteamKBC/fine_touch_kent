import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { createRequire } from 'node:module'
import { runInNewContext } from 'node:vm'
import test from 'node:test'
import ts from 'typescript'

const require = createRequire(import.meta.url)
const source = ts.transpileModule(
  readFileSync(new URL('../src/stores/cart.ts', import.meta.url), 'utf8'),
  {
    compilerOptions: { module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2022 },
  },
).outputText

function store() {
  const saved = new Map()
  const context = {
    exports: {},
    require,
    localStorage: {
      getItem: (key) => saved.get(key) ?? null,
      setItem: (key, value) => saved.set(key, value),
      removeItem: (key) => saved.delete(key),
    },
  }
  runInNewContext(source, context)
  return { ...context.exports, saved }
}
const piece = {
  slug: 'nameplate',
  name: 'Nameplate',
  collection: 'Leyenda',
  finish: null,
  image: null,
  unitPrice: 1800,
}
const engraving = {
  line1: 'Ahmed',
  line2: 'Director',
  style: 'classic',
  base_finish: 'walnut',
  engraving: 'gold',
}

test('distinct engraved names and plain pieces remain separate cart lines', () => {
  const { useCart, cartSubtotal } = store()
  useCart.getState().add(piece)
  useCart.getState().add({ ...piece, personalization: engraving })
  useCart.getState().add({ ...piece, personalization: { ...engraving, line1: 'Mona' } })
  const lines = useCart.getState().lines
  assert.equal(lines.length, 3)
  assert.equal(new Set(lines.map((line) => line.key)).size, 3)
  assert.equal(cartSubtotal(lines), 5400)
})

test('matching engraving merges quantities and persists its full details', () => {
  const { useCart, saved } = store()
  useCart.getState().add({ ...piece, personalization: engraving }, 2)
  useCart.getState().add({ ...piece, personalization: { ...engraving } }, 1)
  const lines = useCart.getState().lines
  assert.equal(lines.length, 1)
  assert.equal(lines[0].qty, 3)
  assert.deepEqual(JSON.parse(saved.get('kent-cart')).state.lines[0].personalization, engraving)
  useCart.getState().remove(lines[0].key)
  assert.equal(useCart.getState().lines.length, 0)
})
