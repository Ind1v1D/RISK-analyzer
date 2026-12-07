import { AlertTriangle, FileText, GitCompare, HelpCircle } from 'lucide-react'
import InputCard from './InputCard.jsx'
import Icon from './Icon.jsx'
import { useI18n } from '../i18n/I18nContext.jsx'
import LoadingState from './LoadingState.jsx'
import { hasLimit } from '../lib/usage.js'
import '../styles/Hero.css'

/**
 * The landing page: a large headline, a short subline, the input field (the
 * main call to action) and a row of plain text links for the secondary
 * actions. Monochrome by design: Hero.css maps every colour token to the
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
            <p className="input-note">{t('input.privacyNote')}</p>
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
    </section>
  )
}
