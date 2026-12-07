import { describe, expect, it } from 'vitest'
import { renderToStaticMarkup } from 'react-dom/server'
import HighlightedText from './HighlightedText.jsx'
import RiskOverview from './RiskOverview.jsx'
import { I18nProvider } from '../i18n/I18nContext.jsx'
import { locateFlags } from '../lib/spans.js'
import { translate } from '../i18n/translate.js'

const decode = (s) =>
  s.replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&quot;/g, '"').replace(/&#x27;/g, "'").replace(/&amp;/g, '&')
const textOf = (html) => decode(html.replace(/<[^>]+>/g, ''))

const fullText = [
  'SERVICE AGREEMENT',
  '',
  '1. SERVICES. Contractor will design and develop the Client website, including',
  'up to eight pages, source files, and basic search-engine optimization setup.',
  '',
  '2. TERM. Client may terminate this Agreement at any time, for any reason or',
  'no reason, upon written notice. Emoji 😀 and "quotes" & <angles> stay intact.',
  '',
  '2.1 Contractor must give thirty (30) days notice before ceasing any work in',
  'progress, and shall bear all costs of performing the services in full.',
].join('\n')

const flags = [
  { risk_level: 'High', clause_text: 'Client may terminate this Agreement at any time', explanation: 'x' },
  { risk_level: 'Low', clause_text: '2.1 Contractor must give thirty (30) days notice', explanation: 'y' },
]

const render = (ui) => renderToStaticMarkup(<I18nProvider>{ui}</I18nProvider>)

describe('HighlightedText', () => {
  const { spans } = locateFlags(fullText, flags)
  const html = render(<HighlightedText fullText={fullText} spans={spans} activeIndex={0} onSelect={() => {}} />)

  it('renders the contract text exactly, character for character', () => {
    expect(spans).toHaveLength(2)
    expect(textOf(html)).toBe(fullText)
  })

  it('hangs clause numbers, including one inside a highlight', () => {
    const numbers = [...html.matchAll(/<span class="clause-num">([^<]*)<\/span>/g)].map((m) => m[1])
    expect(numbers).toEqual(['1.', '2.', '2.1'])
  })

  it('makes highlights keyboard buttons and names the risk on the margin dot', () => {
    expect(html).toContain('role="button"')
    expect(html).toContain('tabindex="0"')
    expect(html).toContain('aria-current="true"')
    expect(html).toMatch(/class="mark-dot" role="img" aria-label="High risk"/)
  })
})

describe('RiskOverview', () => {
  const list = [
    { risk_level: 'Medium' },
    { risk_level: 'High' },
    { risk_level: 'Low' },
    { risk_level: 'High' },
  ]

  it('lists the counts as text and jump links to the high-risk clauses', () => {
    const html = render(<RiskOverview flags={list} onJump={() => {}} />)
    expect(textOf(html)).toContain('2 high')
    expect(textOf(html)).toContain('Start with these 2 high-risk clauses:')
    expect([...html.matchAll(/aria-label="Go to flagged clause #(\d+)"/g)].map((m) => m[1])).toEqual(['2', '4'])
  })

  it('renders nothing without flags', () => {
    expect(render(<RiskOverview flags={[]} onJump={() => {}} />)).toBe('')
  })

  it('uses the right Russian plural forms', () => {
    expect(translate('ru', 'overview.startHigh', { count: 1 })).toBe('Начните с 1 пункта высокого риска:')
    expect(translate('ru', 'overview.startHigh', { count: 3 })).toBe('Начните с 3 пунктов высокого риска:')
    expect(translate('ru', 'overview.startHigh', { count: 21 })).toBe('Начните с 21 пункта высокого риска:')
    expect(translate('en', 'overview.startLow', { count: 1 })).toBe('Start with this low-risk clause:')
  })
})
