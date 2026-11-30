import { describe, expect, it } from 'vitest'
import { translate } from '../i18n/translate.js'
import {
  buildSegments,
  capitalize,
  changeLine,
  codePointToUtf16,
  filterChanges,
  filterCounts,
  highlightBullets,
  prettyTitle,
  refLabel,
  termChip,
  verdictSentence,
} from './compareText.js'

const tr = (lang) => (key, vars) => translate(lang, key, vars)
const en = tr('en')
const ru = tr('ru')

const payment = {
  status: 'modified',
  risk_delta: 2,
  risk_change: 'Risk increased',
  clause_ref: { number: '5', title: 'PAYMENT' },
  explain: [
    { key: 'term_changed', params: { before: '30 days', after: '90 days' } },
    { key: 'risk_up', params: { from: 'None', to: 'Medium' } },
  ],
}
const capRemoved = {
  status: 'removed',
  risk_delta: 5,
  risk_change: 'Protection removed',
  clause_ref: { number: '11', title: 'LIMITATION OF LIABILITY' },
  explain: [{ key: 'protection_removed', params: {} }],
}
const nonCompete = {
  status: 'added',
  risk_delta: 5,
  risk_change: 'Risk increased',
  clause_ref: { number: '10', title: 'NON-COMPETE' },
  explain: [{ key: 'risky_clause_added', params: { level: 'High' } }],
}
const reworded = {
  status: 'modified',
  risk_delta: 0,
  risk_change: 'No material risk change',
  clause_ref: { number: '', title: 'The client may ask for changes…' },
  explain: [{ key: 'wording_changed', params: {} }],
}

function result(changes, conclusion) {
  return { changes, conclusion: { highlights: [0, 1, 2], ...conclusion } }
}

describe('verdictSentence', () => {
  const riskier = result([capRemoved, nonCompete, payment], {
    verdict: 'Riskier',
    counts: { modified: 1, added: 1, removed: 1, moved: 0 },
    riskier: 2,
    safer: 0,
    protections_removed: 1,
    noise_count: 0,
  })

  it('explains a riskier version in English', () => {
    expect(verdictSentence(riskier, en, 'en')).toEqual({
      tone: 'riskier',
      text: 'The new version is riskier for you: 2 clauses became riskier and 1 protective clause was removed.',
    })
  })

  it('explains a riskier version in Russian with plural forms', () => {
    expect(verdictSentence(riskier, ru, 'ru').text).toBe(
      'Новая версия рискованнее для вас: 2 пункта стали опаснее и 1 защитное условие удалено.',
    )
    const five = result([], {
      verdict: 'Riskier', counts: { modified: 5, added: 0, removed: 0, moved: 0 }, riskier: 5, safer: 0, protections_removed: 0,
    })
    expect(verdictSentence(five, ru, 'ru').text).toBe('Новая версия рискованнее для вас: 5 пунктов стали опаснее.')
    const one = result([], {
      verdict: 'Riskier', counts: { modified: 1, added: 0, removed: 0, moved: 0 }, riskier: 1, safer: 0, protections_removed: 0,
    })
    expect(verdictSentence(one, ru, 'ru').text).toBe('Новая версия рискованнее для вас: 1 пункт стал опаснее.')
  })

  it('says the risk is the same when only wording changed', () => {
    const same = result([reworded], {
      verdict: 'No material risk change', counts: { modified: 6, added: 0, removed: 0, moved: 0 }, riskier: 0, safer: 0,
    })
    expect(verdictSentence(same, ru, 'ru')).toEqual({
      tone: 'same',
      text: 'Существенных изменений риска нет: изменены 6 пунктов, но уровень риска тот же.',
    })
    expect(verdictSentence(same, en, 'en').text).toBe(
      'No material change in risk: 6 clauses changed, but the risk level is the same.',
    )
    const single = result([reworded], { verdict: 'No material risk change', counts: { modified: 1, added: 0, removed: 0, moved: 0 } })
    expect(verdictSentence(single, en, 'en').text).toBe(
      'No material change in risk: 1 clause changed, but the risk level is the same.',
    )
    expect(verdictSentence(single, ru, 'ru').text).toBe(
      'Существенных изменений риска нет: изменён 1 пункт, но уровень риска тот же.',
    )
  })

  it('explains a safer version', () => {
    const safer = result([], {
      verdict: 'Safer', counts: { modified: 0, added: 0, removed: 3, moved: 0 }, riskier: 0, safer: 3, protections_removed: 0,
    })
    expect(verdictSentence(safer, en, 'en').text).toBe('The new version is safer for you: 3 clauses became safer.')
    expect(verdictSentence(safer, ru, 'ru').text).toBe('Новая версия безопаснее для вас: 3 пункта стали безопаснее.')
  })

  it('handles identical documents and formatting-only differences', () => {
    const identical = result([], { verdict: 'No changes', counts: { modified: 0, added: 0, removed: 0, moved: 0 }, noise_count: 0 })
    expect(verdictSentence(identical, en, 'en')).toEqual({ tone: 'identical', text: 'The versions are identical.' })
    const noise = result([], { verdict: 'No changes', counts: { modified: 0, added: 0, removed: 0, moved: 0 }, noise_count: 2 })
    expect(verdictSentence(noise, ru, 'ru')).toEqual({
      tone: 'noise',
      text: 'Отличается только оформление (даты, колонтитулы) — текст договора тот же.',
    })
  })
})

describe('highlightBullets', () => {
  const res = result([capRemoved, nonCompete, payment, reworded], {})

  it('builds plain-language bullets in English', () => {
    expect(highlightBullets(res, en, 'en').map((b) => b.text)).toEqual([
      'Clause 11 · Limitation of liability: A protection for you (liability cap) was removed',
      'Clause 10 · Non-compete: New clause with high risk',
      'Clause 5 · Payment: Condition changed: 30 days → 90 days (risk higher: none → medium)',
    ])
  })

  it('builds plain-language bullets in Russian', () => {
    const bullets = highlightBullets(res, ru, 'ru')
    expect(bullets.map((b) => b.index)).toEqual([0, 1, 2])
    expect(bullets[2].text).toBe('п. 5 Payment: Условие изменено: 30 days → 90 days (риск выше: нет → средний)')
    expect(bullets[1].text).toBe('п. 10 Non-compete: Новый пункт, риск: высокий')
  })

  it('skips missing or non-change highlights', () => {
    const odd = { changes: [{ status: 'unchanged' }], conclusion: { highlights: [0, 7] } }
    expect(highlightBullets(odd, en, 'en')).toEqual([])
    expect(highlightBullets({}, en, 'en')).toEqual([])
  })
})

describe('small helpers', () => {
  it('prettifies all-caps titles only', () => {
    expect(prettyTitle('LIMITATION OF LIABILITY')).toBe('Limitation of liability')
    expect(prettyTitle('ОПЛАТА', 'ru')).toBe('Оплата')
    expect(prettyTitle('Payment terms')).toBe('Payment terms')
  })

  it('labels unnumbered clauses by their title', () => {
    expect(refLabel({ number: '', title: 'The client may ask…' }, en)).toBe('The client may ask…')
  })

  it('uses the moved fallback when clause numbers are unknown', () => {
    const moved = { status: 'moved', explain: [{ key: 'moved', params: { from_ref: '', to_ref: '' } }] }
    expect(changeLine(moved, en)).toBe('Moved to another place, text unchanged')
  })

  it('filters and counts changes', () => {
    const changes = [capRemoved, nonCompete, payment, reworded, { status: 'unchanged' }, { status: 'noise' }]
    expect(filterCounts(changes)).toEqual({ all: 4, riskier: 3, added: 1, removed: 1, modified: 2 })
    expect(filterChanges(changes, 'riskier')).toEqual([capRemoved, nonCompete, payment])
  })
})

describe('buildSegments', () => {
  const text = 'Intro.\n\n1. A. One.\n\n2. B. Two.'
  const a = text.indexOf('1. A')
  const b = text.indexOf('2. B')

  it('marks changed clauses and places removed markers where they were', () => {
    const changes = [
      { status: 'modified', after_start: b, after_end: text.length, order: 3 },
      { status: 'removed', anchor: a + '1. A. One.'.length, order: 2 },
      { status: 'unchanged', after_start: a, after_end: a + 10, order: 1 },
    ]
    const segments = buildSegments(text, changes)
    expect(segments.map((s) => s.type)).toEqual(['text', 'removed', 'text', 'mark'])
    expect(segments[0].text).toBe('Intro.\n\n1. A. One.')
    expect(segments[3]).toMatchObject({ index: 0, text: '2. B. Two.' })
    expect(segments.filter((s) => s.type !== 'removed').map((s) => s.text).join('')).toBe(text)
  })

  it('never nests a removed marker inside a highlighted clause', () => {
    const changes = [
      { status: 'added', after_start: 0, after_end: text.length },
      { status: 'removed', anchor: 3 },
    ]
    expect(buildSegments(text, changes).map((s) => s.type)).toEqual(['mark', 'removed'])
  })
})

describe('explanation lines', () => {
  it('capitalises the first letter of every one-line explanation', () => {
    expect(capitalize('новый пункт', 'ru')).toBe('Новый пункт')
    expect(capitalize('')).toBe('')
    expect(changeLine(nonCompete, en)).toBe('New clause with high risk')
    expect(changeLine(nonCompete, ru, 'ru')).toBe('Новый пункт, риск: высокий')
    expect(changeLine(reworded, tr('kk'), 'kk')).toMatch(/^Т/)
  })

  it('explains direction-aware payment and restriction periods', () => {
    const later = {
      status: 'modified',
      risk_delta: 2,
      explain: [{ key: 'payment_later', params: { before: '30 дней', after: '90 дней' } }],
    }
    expect(changeLine(later, ru, 'ru')).toBe('Оплата позже: 30 дней → 90 дней — хуже для вас')
    expect(changeLine(later, en)).toBe('Payment later: 30 дней → 90 дней — worse for you')
    const shorter = { status: 'modified', explain: [{ key: 'restriction_shorter', params: { before: '2 years', after: '1 year' } }] }
    expect(changeLine(shorter, en)).toBe('Restriction is shorter: 2 years → 1 year — better for you')
  })

  it('never shows a dash pair for a term that only exists on one side', () => {
    expect(termChip({ before: '—', after: '2 years' })).toBe('2 years')
    expect(termChip({ before: '$500', after: '—' })).toBe('$500')
    expect(termChip({ before: '30 days', after: '90 days' })).toBe('30 days → 90 days')
    const added = { status: 'modified', explain: [{ key: 'term_changed', params: { before: '—', after: '2 years' } }] }
    expect(changeLine(added, en)).toBe('New condition: 2 years')
    const removed = { status: 'modified', explain: [{ key: 'term_changed', params: { before: '2 years', after: '—' } }] }
    expect(changeLine(removed, ru, 'ru')).toBe('Условие удалено: 2 years')
  })
})

describe('code-point offsets from the backend', () => {
  // Python counts code points: '😀' is 1 there but 2 UTF-16 units in JS.
  const text = 'Intro 😀 and 🚀.\n\n1. A. One.\n\n2. B. Two.'
  const cp = (s) => [...s].length // code-point length, as Python's len()

  it('maps code-point offsets to UTF-16 indexes', () => {
    const toUtf16 = codePointToUtf16(text)
    const clause = '2. B. Two.'
    const cpStart = cp(text.slice(0, text.indexOf(clause)))
    expect(cpStart).toBe(text.indexOf(clause) - 2) // two emoji before it
    expect(toUtf16(cpStart)).toBe(text.indexOf(clause))
    expect(toUtf16(cp(text))).toBe(text.length)
    expect(codePointToUtf16('plain')(3)).toBe(3)
  })

  it('highlights the right clause after an emoji', () => {
    const clause = '2. B. Two.'
    const start = cp(text.slice(0, text.indexOf(clause)))
    const anchor = cp(text.slice(0, text.indexOf('1. A. One.') + '1. A. One.'.length))
    const changes = [
      { status: 'modified', after_start: start, after_end: start + cp(clause) },
      { status: 'removed', anchor },
    ]
    const segments = buildSegments(text, changes)
    expect(segments.find((s) => s.type === 'mark').text).toBe(clause)
    expect(segments.map((s) => s.type)).toEqual(['text', 'removed', 'text', 'mark'])
    expect(segments[0].text.endsWith('1. A. One.')).toBe(true)
  })
})
