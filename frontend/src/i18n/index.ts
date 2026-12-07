import i18n from 'i18next'
import { initReactI18next } from 'react-i18next'
import { DEFAULT_LANG, isLang } from '@/lib/i18n-config'
import ar from './ar.json'
import en from './en.json'

const fromPath = window.location.pathname.split('/')[1]

void i18n.use(initReactI18next).init({
  resources: { ar: { translation: ar }, en: { translation: en } },
  lng: isLang(fromPath) ? fromPath : DEFAULT_LANG,
  fallbackLng: DEFAULT_LANG,
  interpolation: { escapeValue: false }, // React escapes
  returnNull: false,
})

export default i18n
