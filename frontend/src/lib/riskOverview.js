// Pure helpers for the results overview (stacked risk bar, "start here" line)
// and the mini-map next to the document. No DOM access, so they are unit-tested.

export const LEVELS = ['High', 'Medium', 'Low']

/** { High, Medium, Low } counts; unknown levels are ignored. */
export function riskCounts(flags = []) {
  const counts = { High: 0, Medium: 0, Low: 0 }
  for (const flag of flags) {
    if (flag && flag.risk_level in counts) counts[flag.risk_level] += 1
  }
  return counts
}

/**
 * Segments of the stacked bar, highest level first, empty levels left out.
 * Percentages are whole numbers that always add up to 100 (largest remainder),
 * so the segments fill the bar exactly.
 */
export function riskProportions(counts) {
  const present = LEVELS.filter((level) => (counts?.[level] ?? 0) > 0)
  const total = present.reduce((sum, level) => sum + counts[level], 0)
  if (total === 0) return []
  const parts = present.map((level, order) => {
    const exact = (counts[level] / total) * 100
    return { level, count: counts[level], percent: Math.floor(exact), rest: exact % 1, order }
  })
  let missing = 100 - parts.reduce((sum, p) => sum + p.percent, 0)
  // Ties go to the higher risk level, so a 1/1/1 split reads 34/33/33.
  const byRest = [...parts].sort((a, b) => b.rest - a.rest || a.order - b.order)
  for (const part of byRest) {
    if (missing <= 0) break
    part.percent += 1
    missing -= 1
  }
  return parts.map(({ level, count, percent }) => ({ level, count, percent }))
}

/**
 * Where to start reading: the flags of the highest level present, in panel
 * order. Returns { level, indices } or null when there are no flags.
 */
export function startHere(flags = []) {
  for (const level of LEVELS) {
    const indices = []
    flags.forEach((flag, i) => {
      if (flag?.risk_level === level) indices.push(i)
    })
    if (indices.length) return { level, indices }
  }
  return null
}

/**
 * Mini-map ticks. Each item is { index, level, offset } where offset is the
 * clause's distance from the top of the document (pixels, or characters before
 * layout is measured) and total is the document height in the same unit.
 * Returns { index, level, top } with top as a percentage clamped to 0..100,
 * sorted from the top of the document down.
 */
export function minimapTicks(items = [], total = 0) {
  if (!(total > 0)) return []
  return items
    .filter((item) => Number.isFinite(item?.offset))
    .map(({ index, level, offset }) => ({
      index,
      level,
      top: Math.min(100, Math.max(0, (offset / total) * 100)),
    }))
    .sort((a, b) => a.top - b.top || a.index - b.index)
}
