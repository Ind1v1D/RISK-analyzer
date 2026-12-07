import { describe, expect, it } from 'vitest'
import { minimapTicks, riskCounts, riskProportions, startHere } from './riskOverview.js'

const flag = (risk_level) => ({ risk_level, clause_text: 'x', explanation: 'y' })

describe('riskCounts', () => {
  it('counts each level and ignores unknown ones', () => {
    const flags = [flag('High'), flag('Low'), flag('High'), flag('Odd'), null]
    expect(riskCounts(flags)).toEqual({ High: 2, Medium: 0, Low: 1 })
  })

  it('handles no flags', () => {
    expect(riskCounts()).toEqual({ High: 0, Medium: 0, Low: 0 })
  })
})

describe('riskProportions', () => {
  it('leaves out empty levels and keeps high-to-low order', () => {
    expect(riskProportions({ High: 1, Medium: 0, Low: 3 })).toEqual([
      { level: 'High', count: 1, percent: 25 },
      { level: 'Low', count: 3, percent: 75 },
    ])
  })

  it('always adds up to exactly 100', () => {
    for (const counts of [
      { High: 1, Medium: 1, Low: 1 },
      { High: 2, Medium: 5, Low: 7 },
      { High: 3, Medium: 3, Low: 1 },
      { High: 1, Medium: 0, Low: 0 },
    ]) {
      const total = riskProportions(counts).reduce((sum, p) => sum + p.percent, 0)
      expect(total).toBe(100)
    }
  })

  it('gives a tie to the higher level', () => {
    expect(riskProportions({ High: 1, Medium: 1, Low: 1 }).map((p) => p.percent)).toEqual([34, 33, 33])
  })

  it('returns nothing when there are no flags', () => {
    expect(riskProportions({ High: 0, Medium: 0, Low: 0 })).toEqual([])
    expect(riskProportions(undefined)).toEqual([])
  })
})

describe('startHere', () => {
  it('picks the high-risk flags in panel order', () => {
    const flags = [flag('Low'), flag('High'), flag('Medium'), flag('High')]
    expect(startHere(flags)).toEqual({ level: 'High', indices: [1, 3] })
  })

  it('falls back to the highest level present', () => {
    expect(startHere([flag('Low'), flag('Medium')])).toEqual({ level: 'Medium', indices: [1] })
    expect(startHere([flag('Low')])).toEqual({ level: 'Low', indices: [0] })
  })

  it('returns null without flags', () => {
    expect(startHere([])).toBeNull()
  })
})

describe('minimapTicks', () => {
  it('turns offsets into sorted, clamped percentages', () => {
    const items = [
      { index: 0, level: 'Low', offset: 750 },
      { index: 1, level: 'High', offset: 0 },
      { index: 2, level: 'Medium', offset: 1200 },
      { index: 3, level: 'High', offset: -5 },
    ]
    expect(minimapTicks(items, 1000)).toEqual([
      { index: 1, level: 'High', top: 0 },
      { index: 3, level: 'High', top: 0 },
      { index: 0, level: 'Low', top: 75 },
      { index: 2, level: 'Medium', top: 100 },
    ])
  })

  it('skips unmeasured items and an empty document', () => {
    expect(minimapTicks([{ index: 0, level: 'High', offset: Number.NaN }], 100)).toEqual([])
    expect(minimapTicks([{ index: 0, level: 'High', offset: 10 }], 0)).toEqual([])
  })
})
