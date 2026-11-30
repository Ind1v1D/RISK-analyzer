import { describe, expect, it } from 'vitest'
import { applyUsage, canUse, formatKzt, hasLimit, isQuotaError, usageLevel, usagePercent } from './usage.js'

const spaces = (s) => s.replace(/[\s  ]/g, ' ')

describe('usagePercent', () => {
  it('scales and clamps', () => {
    expect(usagePercent(3, 10)).toBe(30)
    expect(usagePercent(0, 1)).toBe(0)
    expect(usagePercent(12, 10)).toBe(100)
    expect(usagePercent(-1, 10)).toBe(0)
  })
  it('is 0 without a limit', () => {
    expect(usagePercent(5, null)).toBe(0)
    expect(usagePercent(5, 0)).toBe(0)
  })
})

describe('usageLevel', () => {
  it('classifies the meter', () => {
    expect(usageLevel(0, 10)).toBe('ok')
    expect(usageLevel(7, 10)).toBe('ok')
    expect(usageLevel(8, 10)).toBe('warn')
    expect(usageLevel(10, 10)).toBe('full')
    expect(usageLevel(1, 1)).toBe('full')
    expect(usageLevel(3, null)).toBe('none')
  })
})

describe('hasLimit', () => {
  it('needs plans enabled and a positive limit', () => {
    expect(hasLimit({ limit: 10, plans_enabled: true })).toBe(true)
    expect(hasLimit({ limit: null, plans_enabled: false })).toBe(false)
    expect(hasLimit({ limit: 10, plans_enabled: false })).toBe(false)
    expect(hasLimit(null)).toBe(false)
  })
})

describe('formatKzt', () => {
  it('formats tenge per language', () => {
    expect(formatKzt(2990, 'en')).toBe('2,990 ₸')
    expect(spaces(formatKzt(9990, 'ru'))).toBe('9 990 ₸')
    expect(formatKzt(0, 'kk')).toBe('0 ₸')
    expect(formatKzt(2990, 'xx')).toBe('2,990 ₸')
  })
})

describe('isQuotaError', () => {
  it('recognises only the 402 quota error', () => {
    expect(isQuotaError({ status: 402, quotaExceeded: true })).toBe(true)
    expect(isQuotaError({ status: 402, quotaExceeded: false })).toBe(false)
    expect(isQuotaError({ status: 429, quotaExceeded: true })).toBe(false)
    expect(isQuotaError(null)).toBe(false)
  })
})

describe('applyUsage', () => {
  it('merges usage into the account state', () => {
    const account = { signed_in: true, email: 'a@b.kz', plan: 'free', used: 0, limit: 1, period: '2026-11', plans_enabled: true }
    expect(applyUsage(account, { plan: 'free', used: 1, limit: 1, period: '2026-11' })).toEqual({ ...account, used: 1 })
    expect(applyUsage(account, null)).toBe(account)
    expect(applyUsage(null, { used: 1 })).toBe(null)
  })
})

describe('canUse', () => {
  const locked = { features: { summary: false, pdf_report: false } }
  const business = { features: { summary: true, pdf_report: true } }
  it('follows the feature map', () => {
    expect(canUse('summary', locked)).toBe(false)
    expect(canUse('pdf_report', locked)).toBe(false)
    expect(canUse('summary', business)).toBe(true)
    expect(canUse('pdf_report', business)).toBe(true)
  })
  it('treats unknown features as locked when a map exists', () => {
    expect(canUse('export_docx', business)).toBe(false)
  })
  it('allows everything without a feature map', () => {
    expect(canUse('summary', null)).toBe(true)
    expect(canUse('summary', {})).toBe(true)
  })
})
