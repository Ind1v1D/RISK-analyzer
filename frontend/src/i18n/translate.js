import { DEFAULT_LANG, translations } from './translations.js'

/**
 * translate('ru', 'key', { count: 3 }) -> translated string with {placeholders}
 * and plural forms resolved (Intl.PluralRules on `count`). Pure, so helpers
 * that build sentences can be unit-tested without React.
 */
export function translate(lang, key, vars = {}) {
  const dict = translations[lang] ?? translations[DEFAULT_LANG]
  let value = dict[key] ?? translations[DEFAULT_LANG][key] ?? key
  if (value && typeof value === 'object') {
    const category = new Intl.PluralRules(lang).select(Number(vars.count ?? 0))
    value = value[category] ?? value.other
  }
  return String(value).replace(/\{(\w+)\}/g, (whole, name) => (name in vars ? String(vars[name]) : whole))
}
