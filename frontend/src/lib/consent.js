export const AI_CONSENT_KEY = 'clausecheck.aiDataConsent'

const normalizeChoice = (value) => (value === 'accepted' ? 'accepted' : 'declined')

/**
 * Reads the user's saved AI-improvement data consent choice ('accepted' | 'declined'),
 * or null when they haven't answered the prompt yet.
 */
export function readAiConsent(storage = typeof localStorage !== 'undefined' ? localStorage : null) {
  if (!storage) return null
  try {
    const saved = storage.getItem(AI_CONSENT_KEY)
    return saved === 'accepted' || saved === 'declined' ? saved : null
  } catch {
    return null
  }
}

/**
 * Persists the AI-improvement data consent choice ('accepted' | 'declined').
 * Unknown values default safely to 'declined' (opt-in only).
 */
export function saveAiConsent(choice, storage = typeof localStorage !== 'undefined' ? localStorage : null) {
  const normalized = normalizeChoice(choice)
  if (storage) {
    try {
      storage.setItem(AI_CONSENT_KEY, normalized)
    } catch {
      // Storage unavailable (private mode / quota): choice still applies in memory.
    }
  }
  return normalized
}

/** True only when the user explicitly opted in to sharing anonymized data. */
export function hasAiConsent(choice) {
  return choice === 'accepted'
}
