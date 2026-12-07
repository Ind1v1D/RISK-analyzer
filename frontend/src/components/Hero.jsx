import { AlertTriangle, FileText, GitCompare, HelpCircle, Languages, Scale, Trash2 } from 'lucide-react'
import InputCard from './InputCard.jsx'
import LandingExample from './LandingExample.jsx'
import Icon from './Icon.jsx'
import { useI18n } from '../i18n/I18nContext.jsx'
import LoadingState from './LoadingState.jsx'
import { hasLimit } from '../lib/usage.js'
import '../styles/Hero.css'

const STEP_KEYS = ['landing.step1', 'landing.step2', 'landing.step3']

/**
 * The landing page: a large headline, a short subline, the input field (the
 * main call to action), a quiet trust line, a row of plain text links for the
 * secondary actions, then an example result and the three steps. Monochrome by design: Hero.css maps every colour token to the
 * --mono-* grays inside .hero. The loading state takes the field's place.
 */
export default function Hero({
  loading,
  error,
  quotaError = false, // the error is the 402 monthly plan limit: offer plans (and sign-in for guests)
  account,
  input,
  onInputChange,
  onRun,
  onExample,
  onHowItWorks,
  onCompare,
  onSeePlans,
  onSignIn,
}) {
  const { t } = useI18n()
  const guest = account && !account.signed_in
  const showGuestNote = guest && hasLimit(account) && !quotaError
  return (
    <section className="hero">
      <div className="hero__inner">
        <h1 className="hero__headline">{t('hero.headline')}</h1>
        <p className="hero__sub">{t('hero.sub')}</p>

        {error && (
          <div className="hero__error" role="alert">
            <p className="hero__error-text">
              <Icon as={AlertTriangle} />
              <span>{error}</span>
            </p>
            {quotaError && (
              <div className="hero__error-actions">
                <button className="btn-primary" onClick={onSeePlans}>
                  {t('quota.seePlans')}
                </button>
                {guest && (
                  <button className="pill-btn" onClick={onSignIn}>
                    {t('quota.signIn')}
                  </button>
                )}
              </div>
            )}
          </div>
        )}

        {loading ? (
          <LoadingState />
        ) : (
          <>
            <InputCard input={input} onInputChange={onInputChange} onSubmit={onRun} />
            {/* IMP-1: privacy notice + disclaimer, visible before any upload */}
            <ul className="trust">
              <li>
                <Icon as={Trash2} />
                {t('trust.deleted')}
              </li>
              <li>
                <Icon as={Languages} />
                {t('trust.languages')}
              </li>
              <li>
                <Icon as={Scale} />
                {t('trust.notAdvice')}
              </li>
            </ul>
            {showGuestNote && (
              <p className="input-note input-note--plan">
                {t('plans.guestNote', { count: account.limit })}{' '}
                <button className="link-btn" onClick={onSignIn}>
                  {t('plans.guestCta')}
                </button>
              </p>
            )}
          </>
        )}

        {!loading && (
          <div className="hero__ctas">
            <button className="text-link" onClick={onExample}>
              <Icon as={FileText} />
              {t('hero.seeExample')}
            </button>
            <button className="text-link" onClick={onHowItWorks}>
              <Icon as={HelpCircle} />
              {t('hero.learnHow')}
            </button>
            <button className="text-link" onClick={onCompare}>
              <Icon as={GitCompare} />
              {t('hero.compare')}
            </button>
          </div>
        )}
      </div>

      {/* Show, don't tell: what a result looks like, then the three steps. */}
      {!loading && (
        <div className="hero__inner">
          <LandingExample />
          <section className="landing-section" aria-labelledby="landing-steps-title">
            <h2 id="landing-steps-title" className="landing-section__title">
              {t('landing.stepsTitle')}
            </h2>
            <ol className="steps">
              {STEP_KEYS.map((key, i) => (
                <li key={key} className="steps__item">
                  <span className="steps__num" aria-hidden="true">
                    {i + 1}
                  </span>
                  <p className="steps__text">{t(key)}</p>
                </li>
              ))}
            </ol>
          </section>
        </div>
      )}
    </section>
  )
}
