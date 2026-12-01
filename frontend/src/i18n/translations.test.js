import { describe, expect, it } from 'vitest'
import { translations } from './translations.js'

// Icons are rendered in JSX (components/Icon.jsx), so UI strings stay text only.
// Typographic arrows inside sentences ("30 days → 90 days") and "·" separators are text.
const ICON_GLYPHS = /[\u2190-\u21FF\u2300-\u23FF\u2500-\u27BF\u2B00-\u2BFF\u{1F000}-\u{1FFFF}]/u
const ALLOWED = /[\u2192\u00B7]/g // → and ·

const strings = (value) => (typeof value === 'string' ? [value] : Object.values(value))

describe('translations', () => {
  for (const [lang, dict] of Object.entries(translations)) {
    it(`[${lang}] contain no emoji or symbol glyphs used as icons`, () => {
      const offenders = Object.entries(dict).filter(([, value]) =>
        strings(value).some((s) => ICON_GLYPHS.test(s.replace(ALLOWED, ''))),
      )
      expect(offenders.map(([key]) => key)).toEqual([])
    })
  }
})
