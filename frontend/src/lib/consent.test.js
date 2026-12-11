import { describe, expect, it } from 'vitest'
import { AI_CONSENT_KEY, hasAiConsent, readAiConsent, saveAiConsent } from './consent.js'

function makeStorage(initial = {}) {
  const store = new Map(Object.entries(initial))
  return {
    getItem: (k) => (store.has(k) ? store.get(k) : null),
    setItem: (k, v) => store.set(k, String(v)),
  }
}

describe('readAiConsent / saveAiConsent', () => {
  it('returns null when unset or invalid', () => {
    expect(readAiConsent(makeStorage())).toBeNull()
    expect(readAiConsent(makeStorage({ [AI_CONSENT_KEY]: 'yes' }))).toBeNull()
    expect(readAiConsent(null)).toBeNull()
  })

  it('persists and reads accepted and declined choices', () => {
    const storage = makeStorage()
    expect(saveAiConsent('accepted', storage)).toBe('accepted')
    expect(readAiConsent(storage)).toBe('accepted')

    expect(saveAiConsent('declined', storage)).toBe('declined')
    expect(readAiConsent(storage)).toBe('declined')
  })

  it('normalizes unknown values to declined (opt-in only)', () => {
    const storage = makeStorage()
    expect(saveAiConsent('maybe', storage)).toBe('declined')
    expect(readAiConsent(storage)).toBe('declined')
  })

  it('handles storage errors gracefully', () => {
    const broken = {
      getItem: () => {
        throw new Error('blocked')
      },
      setItem: () => {
        throw new Error('blocked')
      },
    }
    expect(readAiConsent(broken)).toBeNull()
    expect(saveAiConsent('accepted', broken)).toBe('accepted')
  })
})

describe('hasAiConsent', () => {
  it('returns true only when explicitly accepted', () => {
    expect(hasAiConsent('accepted')).toBe(true)
    expect(hasAiConsent('declined')).toBe(false)
    expect(hasAiConsent(null)).toBe(false)
    expect(hasAiConsent(undefined)).toBe(false)
  })
})
