import { describe, expect, it, vi } from 'vitest'
import { afterScroll, prefersReducedMotion, scrollBehavior } from './motion.js'

const fakeWindow = (reduce, withScrollEnd = false) => {
  const listeners = {}
  const win = {
    matchMedia: (q) => ({ matches: reduce && q.includes('reduce') }),
    setTimeout: (fn, ms) => setTimeout(fn, ms),
    clearTimeout: (id) => clearTimeout(id),
    addEventListener: (type, fn) => {
      listeners[type] = fn
    },
    removeEventListener: (type) => {
      delete listeners[type]
    },
    fire: (type) => listeners[type]?.(),
  }
  if (withScrollEnd) win.onscrollend = null
  return win
}

describe('motion preferences', () => {
  it('uses smooth scrolling unless reduced motion is requested', () => {
    expect(scrollBehavior(fakeWindow(false))).toBe('smooth')
    expect(scrollBehavior(fakeWindow(true))).toBe('auto')
    expect(prefersReducedMotion(undefined)).toBe(false)
  })
})

describe('afterScroll', () => {
  it('runs once on scrollend', () => {
    vi.useFakeTimers()
    const win = fakeWindow(false, true)
    const fn = vi.fn()
    afterScroll(fn, { win, fallbackMs: 500 })
    win.fire('scrollend')
    vi.advanceTimersByTime(1000)
    expect(fn).toHaveBeenCalledTimes(1)
    vi.useRealTimers()
  })

  it('falls back to a timer and can be cancelled', () => {
    vi.useFakeTimers()
    const win = fakeWindow(false)
    const fn = vi.fn()
    afterScroll(fn, { win, fallbackMs: 500 })
    vi.advanceTimersByTime(500)
    expect(fn).toHaveBeenCalledTimes(1)

    const other = vi.fn()
    const cancel = afterScroll(other, { win, fallbackMs: 500 })
    cancel()
    vi.advanceTimersByTime(1000)
    expect(other).not.toHaveBeenCalled()
    vi.useRealTimers()
  })
})
