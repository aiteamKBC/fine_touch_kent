import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import test from 'node:test'
import { runInNewContext } from 'node:vm'
import ts from 'typescript'

const source = ts.transpileModule(
  readFileSync(new URL('../src/lib/requestPayload.ts', import.meta.url), 'utf8'),
  { compilerOptions: { module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2022 } },
).outputText
const context = { exports: {}, FormData, Date }
runInNewContext(source, context)
const { requestPayload, earliestRequestDate } = context.exports

test('uploads retain structured request details and boolean consent', () => {
  const file = new File(['artwork'], 'logo.pdf', { type: 'application/pdf' })
  const details = { line1: 'اسم عربي', style: 'classic' }
  const body = requestPayload(
    {
      request_details: details,
      privacy_consent: true,
      confidential: false,
      quantity: 2,
      collection: null,
    },
    [file],
  )
  assert.ok(body instanceof FormData)
  assert.deepEqual(JSON.parse(body.get('request_details')), details)
  assert.equal(body.get('privacy_consent'), 'true')
  assert.equal(body.get('confidential'), 'false')
  assert.equal(body.has('collection'), false)
  assert.equal(body.getAll('files').length, 1)
  assert.equal(body.get('files').name, 'logo.pdf')
})

test('requests without attachments keep a JSON body', () => {
  const data = { request_details: { offices: 10 }, privacy_consent: true }
  assert.equal(requestPayload(data), data)
})

test('minimum request date crosses calendar and year boundaries', () => {
  assert.equal(earliestRequestDate(new Date(2026, 11, 28, 23, 30)), '2027-01-04')
  assert.equal(earliestRequestDate(new Date(2028, 1, 25)), '2028-03-03')
})
