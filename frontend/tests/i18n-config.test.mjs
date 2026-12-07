import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import test from 'node:test'
import { runInNewContext } from 'node:vm'
import ts from 'typescript'

const source = ts.transpileModule(
  readFileSync(new URL('../src/lib/i18n-config.ts', import.meta.url), 'utf8'),
  { compilerOptions: { module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2022 } },
).outputText

function languageConfig(cookie, languages = ['ar-EG'], language = 'ar-EG') {
  const context = { exports: {}, document: { cookie }, navigator: { languages, language } }
  runInNewContext(source, context)
  return context.exports
}

test('a saved language takes precedence over browser preferences', () => {
  assert.equal(languageConfig('theme=dark; lang=en; consent=necessary').preferredLang(), 'en')
  assert.equal(languageConfig('lang=ar', ['en-US']).preferredLang(), 'ar')
})

test('invalid saved language values are ignored in full', () => {
  assert.equal(languageConfig('lang=english').preferredLang(), 'ar')
  assert.equal(languageConfig('lang=arbitrary', ['en-US']).preferredLang(), 'ar')
})

test('similarly named cookies do not change the language', () => {
  assert.equal(languageConfig('otherlang=en; theme=dark').preferredLang(), 'ar')
})

test('Arabic is the default even for an English browser', () => {
  assert.equal(languageConfig('', ['en-GB']).preferredLang(), 'ar')
  assert.equal(languageConfig('', ['fr-FR']).preferredLang(), 'ar')
  assert.equal(languageConfig('', [], 'en-US').preferredLang(), 'ar')
})

test('only supported route languages are accepted and their direction is correct', () => {
  const config = languageConfig('')
  assert.equal(config.isLang('ar'), true)
  assert.equal(config.isLang('en'), true)
  assert.equal(config.isLang('fr'), false)
  assert.equal(config.isLang(undefined), false)
  assert.equal(config.dirFor('ar'), 'rtl')
  assert.equal(config.dirFor('en'), 'ltr')
})
