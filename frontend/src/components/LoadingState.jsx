import { useEffect, useState } from 'react'
import { Check, ChevronRight } from 'lucide-react'
import { useI18n } from '../i18n/I18nContext.jsx'
import Icon from './Icon.jsx'

// The analysis is one request, so progress is estimated: each step starts at
// a typical time and the last one stays until the result arrives (no looping
// back to "Reading", which would look like starting over).
const STEPS = [
  { key: 'loading.step1', at: 0 },
  { key: 'loading.step2', at: 2500 },
  { key: 'loading.step3', at: 9000 },
]

/**
 * Loading state on the landing page: the three real steps of the analysis
 * (Reading your document -> Finding risky clauses -> Writing explanations) and
 * a grey skeleton of the results layout, so the next screen is no surprise.
 * Monochrome like the rest of the landing.
 */
export default function LoadingState() {
  const { t } = useI18n()
  const [step, setStep] = useState(0)

  useEffect(() => {
    const timers = STEPS.slice(1).map(({ at }, i) => setTimeout(() => setStep(i + 1), at))
    return () => timers.forEach(clearTimeout)
  }, [])

  return (
    <div className="loading">
      <p className="loading__title">{t('loading.title')}</p>
      <ol className="loading__steps">
        {STEPS.map(({ key }, i) => {
          const state = i < step ? 'done' : i === step ? 'current' : 'todo'
          return (
            <li key={key} className={`loading__step loading__step--${state}`} aria-current={state === 'current' ? 'step' : undefined}>
              {i > 0 && <Icon as={ChevronRight} className="loading__arrow" />}
              <span className="loading__marker" aria-hidden="true">
                {state === 'done' ? <Icon as={Check} /> : state === 'current' ? <span className="spinner" /> : null}
              </span>
              <span>{t(key)}</span>
            </li>
          )
        })}
      </ol>
      {/* Announced once per step change. */}
      <p className="visually-hidden" aria-live="polite">
        {t(STEPS[step].key)}
      </p>

      <div className="skeleton" aria-hidden="true">
        <div className="skeleton__title" />
        <div className="skeleton__overview">
          <span style={{ flexGrow: 3 }} />
          <span style={{ flexGrow: 2 }} />
          <span style={{ flexGrow: 2 }} />
        </div>
        <div className="skeleton__grid">
          <div className="skeleton__doc">
            {[92, 100, 84, 0, 96, 100, 70, 0, 88, 100, 94, 60].map((w, i) =>
              w === 0 ? (
                <span key={i} className="skeleton__gap" />
              ) : (
                <span
                  key={i}
                  className={`skeleton__line${i === 5 || i === 6 || i === 9 ? ' skeleton__line--flag' : ''}`}
                  style={{ width: `${w}%` }}
                />
              ),
            )}
          </div>
          <div className="skeleton__panel">
            {[0, 1, 2].map((i) => (
              <div key={i} className="skeleton__item">
                <span className="skeleton__badge" />
                <span className="skeleton__line" style={{ width: '100%' }} />
                <span className="skeleton__line" style={{ width: '72%' }} />
              </div>
            ))}
          </div>
        </div>
      </div>

      <p className="loading__hint">{t('loading.hint')}</p>
    </div>
  )
}
