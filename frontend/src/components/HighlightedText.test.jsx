import { describe, expect, it } from 'vitest'
import { renderToStaticMarkup } from 'react-dom/server'
import HighlightedText from './HighlightedText.jsx'
import RiskOverview from './RiskOverview.jsx'
import { I18nProvider } from '../i18n/I18nContext.jsx'
import { locateFlags } from '../lib/spans.js'
import { findSoftBreaks } from '../lib/clauseNumbers.js'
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

  it('renders the contract text exactly, with hard-wrap newlines as spaces', () => {
    expect(spans).toHaveLength(2)
    const soft = findSoftBreaks(fullText)
    expect(soft.size).toBeGreaterThan(0)
    const expected = fullText.split('').map((ch, i) => (soft.has(i) ? ' ' : ch)).join('') // UTF-16 units, like the offsets
    expect(textOf(html)).toBe(expected)
  })

  it('keeps a real space where a hard-wrapped line is joined', () => {
    const text = [
      'This Agreement shall be governed by the laws of the State',
      'of Delaware, and Contractor consents to the exclusive jurisdiction of',
      'its courts for any dispute arising under this Agreement in any form.',
    ].join('\n')
    const out = textOf(render(<HighlightedText fullText={text} spans={[]} activeIndex={null} onSelect={() => {}} />))
    expect(out).toContain('the State of Delaware')
    expect(out).not.toContain('Stateof')
  })

  it('gives each highlight a short accessible name', () => {
    expect(html).toContain('aria-label="Clause 2, high risk — show explanation"')
    expect(html).toContain('aria-label="Clause 2.1, low risk — show explanation"')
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
