// Plain-language text for the "Compare versions" result, built from the
// structured, rule-based data the backend returns (no AI involved).
//
// Every function takes the translator `t(key, vars)` (and `lang` where a list
// is joined), so the same code produces English, Russian and Kazakh text and
// can be unit-tested without React.

export const REAL_STATUSES = ['modified', 'added', 'removed', 'moved']
export const FILTERS = ['all', 'riskier', 'added', 'removed', 'modified']

const isReal = (change) => REAL_STATUSES.includes(change?.status)

/** 'up' | 'down' | 'same' from the change's risk delta. */
export function riskDirection(change) {
  const delta = Number(change?.risk_delta) || 0
  return delta > 0 ? 'up' : delta < 0 ? 'down' : 'same'
}

/** "LIMITATION OF LIABILITY" -> "Limitation of liability"; other titles unchanged. */
export function prettyTitle(title, lang = 'en') {
  const text = String(title || '').trim()
  if (!/\p{L}/u.test(text) || text !== text.toLocaleUpperCase(lang)) return text
  const lower = text.toLocaleLowerCase(lang)
  return lower.charAt(0).toLocaleUpperCase(lang) + lower.slice(1)
}

/** "Clause 5 · Payment" / "п. 5 Оплата"; unnumbered clauses show only the title. */
export function refLabel(ref, t, lang = 'en') {
  const title = prettyTitle(ref?.title, lang)
  const number = String(ref?.number || '')
  if (!number) return title
  return t('compare.ref.numbered', { number, title }).trim()
}

const isBlankTerm = (value) => value == null || String(value).trim() === '' || String(value).trim() === '—'

/**
 * Key-term chip text. A pair with one empty side ("— → 2 years", from an
 * added or removed clause or a new number) shows just the value.
 */
export function termChip(term) {
  const before = isBlankTerm(term?.before) ? '' : String(term.before)
  const after = isBlankTerm(term?.after) ? '' : String(term.after)
  if (before && after) return `${before} → ${after}`
  return after || before
}

/** "new clause…" -> "New clause…" (locale-aware for ru/kk). */
export function capitalize(text, lang = 'en') {
  const value = String(text || '')
  return value ? value.charAt(0).toLocaleUpperCase(lang) + value.slice(1) : value
}

const levelLabel = (level, t) => t(`compare.level.${['High', 'Medium', 'Low'].includes(level) ? level.toLowerCase() : 'none'}`)

/** One explain item {key, params} -> a translated phrase. */
export function explainPhrase(item, t) {
  const params = item?.params || {}
  switch (item?.key) {
    case 'term_changed': {
      const before = isBlankTerm(params.before) ? '' : params.before
      const after = isBlankTerm(params.after) ? '' : params.after
      if (!before && after) return t('compare.explain.termAdded', { value: after })
      if (before && !after) return t('compare.explain.termRemoved', { value: before })
      return t('compare.explain.termChanged', { before: before || '—', after: after || '—' })
    }
    case 'payment_later':
      return t('compare.explain.paymentLater', { before: params.before, after: params.after })
    case 'payment_sooner':
      return t('compare.explain.paymentSooner', { before: params.before, after: params.after })
    case 'restriction_longer':
      return t('compare.explain.restrictionLonger', { before: params.before, after: params.after })
    case 'restriction_shorter':
      return t('compare.explain.restrictionShorter', { before: params.before, after: params.after })
    case 'risk_up':
      return t('compare.explain.riskUp', { from: levelLabel(params.from, t), to: levelLabel(params.to, t) })
    case 'risk_down':
      return t('compare.explain.riskDown', { from: levelLabel(params.from, t), to: levelLabel(params.to, t) })
    case 'risky_clause_added':
      return t('compare.explain.riskyAdded', { level: levelLabel(params.level, t) })
    case 'risky_clause_removed':
      return t('compare.explain.riskyRemoved', { level: levelLabel(params.level, t) })
    case 'clause_added':
      return t('compare.explain.added')
    case 'clause_removed':
      return t('compare.explain.removed')
    case 'protection_removed':
      return t('compare.explain.protectionRemoved')
    case 'protection_added':
      return t('compare.explain.protectionAdded')
    case 'moved':
      return params.from_ref && params.to_ref
        ? t('compare.explain.moved', { from: params.from_ref, to: params.to_ref })
        : t('compare.explain.movedSomewhere')
    case 'wording_changed':
      return t('compare.explain.wording')
    default:
      return ''
  }
}

const RISK_KEYS = ['risk_up', 'risk_down']

/**
 * One line: the main phrases, then the risk change in brackets, e.g.
 * "condition changed: 30 days → 90 days (risk higher: none → medium)".
 */
export function changeLine(change, t, lang = 'en') {
  const items = Array.isArray(change?.explain) ? change.explain : []
  const main = items.filter((item) => !RISK_KEYS.includes(item.key)).map((item) => explainPhrase(item, t)).filter(Boolean)
  const risk = items.filter((item) => RISK_KEYS.includes(item.key)).map((item) => explainPhrase(item, t)).filter(Boolean)
  const head = main.join('; ')
  if (!head) return capitalize(risk.join('; '), lang)
  return capitalize(risk.length ? `${head} (${risk.join('; ')})` : head, lang)
}

/** "Main changes" bullets: [{ index, text }] for the top highlights. */
export function highlightBullets(result, t, lang = 'en') {
  const changes = Array.isArray(result?.changes) ? result.changes : []
  const indices = Array.isArray(result?.conclusion?.highlights) ? result.conclusion.highlights : []
  return indices
    .filter((index) => isReal(changes[index]))
    .slice(0, 3)
    .map((index) => {
      const change = changes[index]
      const ref = refLabel(change.clause_ref, t, lang)
      const line = changeLine(change, t, lang)
      return { index, text: ref && line ? `${ref}: ${line}` : ref || line }
    })
}

function joinList(parts, lang) {
  if (parts.length < 2) return parts.join('')
  try {
    return new Intl.ListFormat(lang, { style: 'long', type: 'conjunction' }).format(parts)
  } catch {
    return parts.join(', ')
  }
}

/** Counts used by the sentence; falls back to counting `changes` if `conclusion` is missing. */
export function conclusionCounts(result) {
  const changes = Array.isArray(result?.changes) ? result.changes : []
  const c = result?.conclusion || {}
  const real = changes.filter(isReal)
  const count = (status) => c.counts?.[status] ?? changes.filter((x) => x.status === status).length
  return {
    verdict: c.verdict ?? result?.verdict ?? 'No changes',
    modified: count('modified'),
    added: count('added'),
    removed: count('removed'),
    moved: count('moved'),
    changed: REAL_STATUSES.reduce((sum, status) => sum + count(status), 0),
    unchanged: c.unchanged ?? changes.filter((x) => x.status === 'unchanged').length,
    noise: c.noise_count ?? changes.filter((x) => x.status === 'noise').length,
    riskier: c.riskier ?? real.filter((x) => x.risk_delta > 0 && x.risk_change !== 'Protection removed').length,
    safer: c.safer ?? real.filter((x) => x.risk_delta < 0).length,
    protections: c.protections_removed ?? real.filter((x) => x.risk_change === 'Protection removed').length,
  }
}

/**
 * The verdict sentence: { tone, text } where tone is
 * 'riskier' | 'safer' | 'same' | 'identical' | 'noise'.
 */
export function verdictSentence(result, t, lang = 'en') {
  const n = conclusionCounts(result)
  if (n.changed === 0) {
    return n.noise > 0
      ? { tone: 'noise', text: t('compare.sentence.onlyNoise') }
      : { tone: 'identical', text: t('compare.sentence.identical') }
  }
  const parts = []
  if (n.riskier) parts.push(t('compare.part.riskier', { count: n.riskier }))
  if (n.protections) parts.push(t('compare.part.protections', { count: n.protections }))
  if (n.safer) parts.push(t('compare.part.safer', { count: n.safer }))
  const details = joinList(parts, lang)
  if (n.verdict === 'Riskier') return { tone: 'riskier', text: t('compare.sentence.riskier', { details }) }
  if (n.verdict === 'Safer') return { tone: 'safer', text: t('compare.sentence.safer', { details }) }
  if (parts.length) return { tone: 'same', text: t('compare.sentence.balanced', { details }) }
  return { tone: 'same', text: t('compare.sentence.same', { count: n.changed }) }
}

/** Real changes matching a filter tab. */
export function filterChanges(changes, filter) {
  const real = (changes || []).filter(isReal)
  if (filter === 'riskier') return real.filter((c) => riskDirection(c) === 'up')
  if (filter === 'added' || filter === 'removed' || filter === 'modified') return real.filter((c) => c.status === filter)
  return real
}

export function filterCounts(changes) {
  return Object.fromEntries(FILTERS.map((f) => [f, filterChanges(changes, f).length]))
}

/**
 * The backend (Python) sends offsets in Unicode code points; JavaScript strings
 * index UTF-16 code units, so every character outside the BMP (emoji, some CJK)
 * shifts later offsets by one. Returns a function mapping a code-point offset
 * to a UTF-16 index (clamped to the text), built once per text.
 */
export function codePointToUtf16(text) {
  const value = String(text || '')
  if (!/[\uD800-\uDFFF]/.test(value)) return (offset) => Math.min(Math.max(offset, 0), value.length)
  const map = []
  let unit = 0
  for (const ch of value) {
    map.push(unit)
    unit += ch.length
  }
  map.push(unit)
  return (offset) => map[Math.min(Math.max(offset, 0), map.length - 1)]
}

/**
 * Splits the new version's text into segments for rendering:
 *   { type: 'text', text }
 *   { type: 'mark', text, index, change }    // a changed clause (index into changes)
 *   { type: 'removed', index, change }       // where a removed clause used to be
 * Marks never overlap; a removed marker never lands inside a mark.
 * Offsets from the backend are code points (see codePointToUtf16).
 */
export function buildSegments(newText, changes) {
  const text = String(newText || '')
  const list = Array.isArray(changes) ? changes : []
  const toUtf16 = codePointToUtf16(text)
  const marks = []
  const removed = []
  list.forEach((change, index) => {
    if (!isReal(change)) return
    if (change.status === 'removed') {
      if (Number.isInteger(change.anchor)) removed.push({ index, change, pos: toUtf16(change.anchor) })
      return
    }
    const { after_start: cpStart, after_end: cpEnd } = change
    if (Number.isInteger(cpStart) && Number.isInteger(cpEnd) && cpStart >= 0 && cpEnd > cpStart) {
      const start = toUtf16(cpStart)
      const end = toUtf16(cpEnd)
      if (end > start && end <= text.length) marks.push({ index, change, start, end })
    }
  })
  marks.sort((a, b) => a.start - b.start || a.end - b.end)
  const kept = []
  for (const mark of marks) {
    const last = kept[kept.length - 1]
    if (!last || mark.start >= last.end) kept.push(mark)
  }
  for (const item of removed) {
    const host = kept.find((m) => item.pos > m.start && item.pos < m.end)
    if (host) item.pos = host.end
  }
  removed.sort((a, b) => a.pos - b.pos || (a.change.order ?? 0) - (b.change.order ?? 0))

  const events = [
    ...removed.map((r) => ({ pos: r.pos, rank: 0, r })),
    ...kept.map((m) => ({ pos: m.start, rank: 1, m })),
  ].sort((a, b) => a.pos - b.pos || a.rank - b.rank)

  const segments = []
  let cursor = 0
  for (const event of events) {
    if (event.pos > cursor) {
      segments.push({ type: 'text', text: text.slice(cursor, event.pos) })
      cursor = event.pos
    }
    if (event.r) {
      segments.push({ type: 'removed', index: event.r.index, change: event.r.change })
    } else {
      segments.push({ type: 'mark', text: text.slice(event.m.start, event.m.end), index: event.m.index, change: event.m.change })
      cursor = event.m.end
    }
  }
  if (cursor < text.length) segments.push({ type: 'text', text: text.slice(cursor) })
  return segments
}
