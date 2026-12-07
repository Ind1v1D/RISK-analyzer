import { AlertTriangle } from 'lucide-react'
import Icon from './Icon.jsx'
import { useI18n } from '../i18n/I18nContext.jsx'

/**
 * Landing page: a static preview of one flagged clause, drawn the way the real
 * results show it (the clause underlined in the contract text, a risk badge and
 * the plain-language explanation), but in black and white. The content is the
 * one-sided termination clause of the bundled sample contract, translated.
 */
export default function LandingExample() {
  const { t } = useI18n()
  return (
    <section className="landing-section" aria-labelledby="landing-example-title">
      <h2 id="landing-example-title" className="landing-section__title">
        {t('landing.exampleTitle')}
      </h2>
      <figure className="example">
        <div className="example__grid">
          <div className="example__doc">
            <p className="example__label">{t('landing.exampleClauseLabel')}</p>
            <p className="example__text">
              <span className="example__num" aria-hidden="true">
                2.
              </span>
              {t('landing.exampleLead')}{' '}
              <mark className="example__mark">{t('landing.exampleFlagged')}</mark>
            </p>
          </div>
          <div className="example__note">
            <p className="example__head">
              <span className="mono-badge">
                <Icon as={AlertTriangle} />
                {t('risk.high')}
              </span>
              <span className="example__flag-num">#1</span>
            </p>
            <p className="example__label">{t('landing.exampleWhyLabel')}</p>
            <p className="example__why">{t('landing.exampleWhy')}</p>
          </div>
        </div>
        <figcaption className="example__caption">{t('landing.exampleCaption')}</figcaption>
      </figure>
    </section>
  )
}
