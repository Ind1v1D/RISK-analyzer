import { useEffect, useState } from 'react'
import { changePlan, fetchPlans } from '../api.js'
import '../styles/Account.css'
import { useI18n } from '../i18n/I18nContext.jsx'
import { formatKzt } from '../lib/usage.js'
import { useEscape } from '../lib/useEscape.js'

// Plan-specific lines from the business case; Business's paid features are added
// from the feature map that /api/plans returns (plans.py is the single source).
const BENEFITS = { free: ['b1', 'b2', 'b3'], basic: ['b1', 'b2', 'b3'], business: ['b1'] }
const FEATURES = ['summary', 'pdf_report']

/**
 * Plan cards (Free / Basic / Business) with a DEMO checkout: choosing a plan
 * switches it immediately through POST /api/account/plan. No payment is taken
 * and there are deliberately no card or payment fields anywhere.
 * Prices and limits come from the backend (plans.py), the single source of truth.
 */
export default function PricingModal({ account, onClose, onAccount, onSignIn }) {
  const { t, lang } = useI18n()
  const [plans, setPlans] = useState(null)
  const [checkoutFromServer, setCheckoutFromServer] = useState(null) // /api/plans demo_checkout
  const [loadError, setLoadError] = useState(false)
  const [switching, setSwitching] = useState(null) // plan id being switched to
  const [status, setStatus] = useState('') // success message
  const [error, setError] = useState('')
  useEscape(onClose)

  useEffect(() => {
    const controller = new AbortController()
    fetchPlans(controller.signal)
      .then((data) => {
        setPlans(data.plans)
        setCheckoutFromServer(Boolean(data.demo_checkout))
      })
      .catch((err) => {
        if (err.code !== 'aborted') setLoadError(true)
      })
    return () => controller.abort()
  }, [])

  const signedIn = Boolean(account?.signed_in)
  const currentPlan = account?.plan ?? 'free' // guests are on Free
  // DEMO_CHECKOUT on the server; when off, the cards stay visible but cannot be chosen.
  const checkoutOn = checkoutFromServer ?? Boolean(account?.demo_checkout)

  async function choose(planId) {
    setSwitching(planId)
    setStatus('')
    setError('')
    try {
      const next = await changePlan(planId, lang)
      onAccount(next)
      setStatus(t('pricing.switched', { plan: t(`plan.${planId}`) }))
    } catch (err) {
      setError(err.code === 'network' ? t('errors.network') : err.message || t('auth.error'))
    } finally {
      setSwitching(null)
    }
  }

  return (
    <div className="modal-backdrop" onClick={onClose}>
      <div
        className="modal modal--wide"
        role="dialog"
        aria-modal="true"
        aria-labelledby="pricing-title"
        onClick={(e) => e.stopPropagation()}
      >
        <h2 className="modal__title" id="pricing-title">
          {t('pricing.title')}
        </h2>
        <p className="modal__hint pricing__subtitle">{t('pricing.subtitle')}</p>

        <p className="pricing__demo" role="note">
          {checkoutOn ? t('pricing.demoNote') : t('pricing.checkoutOff')}
        </p>

        {!plans && !loadError && <p className="modal__hint">{t('pricing.loading')}</p>}
        {loadError && (
          <p className="auth-form__error" role="alert">
            {t('pricing.loadFailed')}
          </p>
        )}

        {plans && (
          <ul className="pricing__grid">
            {plans.map(({ id, price_kzt: price, monthly_limit: limit, features = {} }) => {
              const current = id === currentPlan
              const name = t(`plan.${id}`)
              return (
                <li key={id} className={`plan-card${current ? ' plan-card--current' : ''}`}>
                  <div className="plan-card__head">
                    <h3 className="plan-card__name">{name}</h3>
                    {current && <span className="plan-card__current">{t('pricing.current')}</span>}
                  </div>
                  <p className="plan-card__price">{t('pricing.perMonth', { price: formatKzt(price, lang) })}</p>
                  <p className="plan-card__limit">{t('pricing.limit', { count: limit })}</p>
                  <ul className="plan-card__benefits">
                    {(BENEFITS[id] ?? []).map((b) => (
                      <li key={b}>{t(`pricing.${id}.${b}`)}</li>
                    ))}
                    {id === 'business' &&
                      FEATURES.filter((f) => features[f]).map((f) => (
                        <li key={f}>{t(`pricing.feature.${f}`)}</li>
                      ))}
                  </ul>
                  {current ? (
                    <button className="pill-btn plan-card__btn" disabled>
                      {t('pricing.current')}
                    </button>
                  ) : !checkoutOn ? (
                    <button className="pill-btn plan-card__btn" disabled>
                      {t('pricing.switch', { plan: name })}
                    </button>
                  ) : signedIn ? (
                    <button
                      className="btn-primary plan-card__btn"
                      onClick={() => choose(id)}
                      disabled={switching !== null}
                      aria-busy={switching === id}
                    >
                      {switching === id ? t('auth.loading') : t('pricing.switch', { plan: name })}
                    </button>
                  ) : (
                    <button className="pill-btn plan-card__btn" onClick={onSignIn}>
                      {t('pricing.signInToSwitch')}
                    </button>
                  )}
                </li>
              )
            })}
          </ul>
        )}

        <div aria-live="polite">
          {status && <p className="pricing__status">{status}</p>}
        </div>
        {error && (
          <p className="auth-form__error" role="alert">
            {error}
          </p>
        )}

        <button className="pill-btn modal__close" onClick={onClose}>
          {t('pricing.close')}
        </button>
      </div>
    </div>
  )
}
