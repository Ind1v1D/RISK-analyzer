import { useI18n } from '../i18n/I18nContext.jsx'
import { riskCounts, riskProportions, startHere } from '../lib/riskOverview.js'

const KEY = { High: 'high', Medium: 'medium', Low: 'low' }
const COUNT_KEY = { High: 'results.countHigh', Medium: 'results.countMedium', Low: 'results.countLow' }
const START_KEY = { High: 'overview.startHigh', Medium: 'overview.startMedium', Low: 'overview.startLow' }

/**
 * "Start here" strip under the results title: one stacked bar with the
 * High / Medium / Low proportion (the legend under it carries the same numbers
 * as text), then the clauses of the highest level present as jump links.
 */
export default function RiskOverview({ flags, onJump }) {
  const { t } = useI18n()
  const counts = riskCounts(flags)
  const parts = riskProportions(counts)
  const start = startHere(flags)
  if (!start) return null

  return (
    <section className="overview" aria-label={t('overview.label')}>
      <div className="overview__bar" aria-hidden="true">
        {parts.map((part) => (
          <span
            key={part.level}
            className={`overview__seg overview__seg--${KEY[part.level]}`}
            style={{ flexGrow: part.percent }}
          />
        ))}
      </div>
      <ul className="overview__legend">
        {['High', 'Medium', 'Low'].map((level) => (
          <li key={level} className={counts[level] ? '' : 'overview__legend--zero'}>
            <span className={`overview__swatch overview__seg--${KEY[level]}`} aria-hidden="true" />
            {t(COUNT_KEY[level], { count: counts[level] })}
          </li>
        ))}
      </ul>
      <p className="overview__start">
        <span>{t(START_KEY[start.level], { count: start.indices.length })}</span>
        {start.indices.map((i) => (
          <button
            key={i}
            type="button"
            className={`overview__jump overview__jump--${KEY[start.level]}`}
            onClick={() => onJump(i)}
            aria-label={t('overview.jump', { n: i + 1 })}
          >
            #{i + 1}
          </button>
        ))}
      </p>
    </section>
  )
}
