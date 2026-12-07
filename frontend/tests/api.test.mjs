import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import test from 'node:test'
import { runInNewContext } from 'node:vm'
import ts from 'typescript'

const source = ts.transpileModule(
  readFileSync(new URL('../src/lib/api.ts', import.meta.url), 'utf8'),
  { compilerOptions: { module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2022 } },
).outputText

function loadApi(fetch) {
  const context = {
    exports: {},
    URL,
    Headers,
    window: { location: { origin: 'https://example.test' } },
    fetch,
  }
  runInNewContext(source, context)
  return context.exports
}

for (const [name, headers] of [
  ['object', { 'X-Test': 'preserved' }],
  ['Headers', new Headers({ 'X-Test': 'preserved' })],
  ['tuples', [['X-Test', 'preserved']]],
]) {
  test(`apiGet preserves ${name} headers and adds the JSON default`, async () => {
    let request
    const { apiGet } = loadApi(async (url, init) => {
      request = { url, init }
      return { ok: true, json: async () => ({ ok: true }) }
    })
    await apiGet('/health/?probe=1', 'ar', { headers, credentials: 'include' })
    assert.equal(request.init.headers.get('X-Test'), 'preserved')
    assert.equal(request.init.headers.get('Accept'), 'application/json')
    assert.equal(request.init.credentials, 'include')
    assert.equal(request.url.href, 'https://example.test/api/health/?probe=1&lang=ar')
  })
}

test('apiGet respects a case-insensitive Accept override', async () => {
  const { apiGet } = loadApi(async (_url, init) => {
    assert.equal(init.headers.get('Accept'), 'application/problem+json')
    return { ok: true, json: async () => ({}) }
  })
  await apiGet('health/', undefined, { headers: { accept: 'application/problem+json' } })
})

test('apiGet preserves HTTP errors when the response is not JSON', async () => {
  const { apiGet, ApiError } = loadApi(async () => ({
    ok: false,
    status: 503,
    json: async () => {
      throw new SyntaxError('HTML response')
    },
  }))
  await assert.rejects(apiGet('health/'), (error) => {
    assert.ok(error instanceof ApiError)
    assert.equal(error.status, 503)
    assert.equal(error.body, null)
    return true
  })
})

test('quote context and non-field validation errors remain visible', () => {
  const { ApiError, formErrorMessage } = loadApi()
  for (const field of ['product', 'collection', 'finish', 'non_field_errors']) {
    const error = new ApiError(400, { [field]: ['Please check your selection.'] })
    assert.equal(
      formErrorMessage(error, ['name', 'phone'], 'Try again.'),
      'Please check your selection.',
    )
  }
})

test('visible field errors stay beside their inputs', () => {
  const { ApiError, formErrorMessage } = loadApi()
  assert.equal(
    formErrorMessage(new ApiError(400, { phone: ['Invalid phone.'] }), ['phone'], 'Try again.'),
    undefined,
  )
})

test('form errors retain server messages and a network fallback', () => {
  const { ApiError, formErrorMessage } = loadApi()
  assert.equal(
    formErrorMessage(new ApiError(429, { detail: 'Please wait.' }), ['phone'], 'Try again.'),
    'Please wait.',
  )
  assert.equal(formErrorMessage(new Error('Offline'), ['phone'], 'Try again.'), 'Try again.')
})
