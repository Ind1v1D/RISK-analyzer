import { useI18n } from '../i18n/I18nContext.jsx'
import { usageLevel, usagePercent } from '../lib/usage.js'

/** "3 / 10 analyses this month" plus a bar that turns amber at 80 % and red at the limit. */
export default function UsageMeter({ used, limit }) {
  const { t } = useI18n()
  const label = t('account.usage', { used, count: limit })
  return (
    <div className={`usage-meter usage-meter--${usageLevel(used, limit)}`}>
      <span className="usage-meter__label">{label}</span>
      <div
        className="usage-meter__track"
        role="progressbar"
        aria-label={label}
        aria-valuemin={0}
        aria-valuemax={limit}
        aria-valuenow={Math.min(used, limit)}
      >
        <div className="usage-meter__fill" style={{ width: `${usagePercent(used, limit)}%` }} />
      </div>
    </div>
  )
}
