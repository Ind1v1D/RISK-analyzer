// Pure helpers for plans and the monthly usage meter (S4-05). No React here,
// so they are easy to unit-test (usage.test.js).

export const PLAN_IDS = ['free', 'basic', 'business']

const LOCALES = { en: 'en-US', ru: 'ru-RU', kk: 'kk-KZ' }

/** True when the account state has a real monthly limit to show. */
export function hasLimit(account) {
  return Boolean(account && account.plans_enabled !== false && Number.isFinite(account.limit) && account.limit > 0)
}

/** Meter fill in percent, clamped to 0..100 (a downgrade can leave used > limit). */
export function usagePercent(used, limit) {
  if (!Number.isFinite(limit) || limit <= 0) return 0
  const pct = (Math.max(0, Number(used) || 0) / limit) * 100
  return Math.min(100, Math.round(pct))
}

/** 'ok' below 80 %, 'warn' from 80 %, 'full' at or over the limit, 'none' without a limit. */
export function usageLevel(used, limit) {
  if (!Number.isFinite(limit) || limit <= 0) return 'none'
  if (used >= limit) return 'full'
  return used / limit >= 0.8 ? 'warn' : 'ok'
}

/** Price as "2,990 ₸" / "2 990 ₸" in the UI language's number format. */
export function formatKzt(amount, lang = 'en') {
  const number = new Intl.NumberFormat(LOCALES[lang] ?? LOCALES.en, { maximumFractionDigits: 0 }).format(amount)
  return `${number} ₸`
}

/** An ApiError from /api/analyze that means "monthly plan limit reached" (HTTP 402). */
export function isQuotaError(err) {
  return Boolean(err && err.status === 402 && err.quotaExceeded)
}

/** Account state updated with {plan, used, limit, period} from an analyze response or a 402. */
export function applyUsage(account, usage) {
  if (!account || !usage) return account
  const { plan, used, limit, period } = usage
  return { ...account, plan, used, limit, period }
}

/**
 * May `holder` (an analyze result or the account state) use `feature`
 * ('summary' | 'pdf_report')? The server enforces this; the UI only explains it.
 * Without a feature map (older responses) everything is allowed.
 */
export function canUse(feature, holder) {
  const features = holder?.features
  if (!features || typeof features !== 'object') return true
  return features[feature] === true
}
