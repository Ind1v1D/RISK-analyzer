import { ShieldCheck } from 'lucide-react'
import { useI18n } from '../i18n/I18nContext.jsx'
import { useEscape } from '../lib/useEscape.js'
import Icon from './Icon.jsx'

/**
 * First-visit opt-in dialog asking whether anonymized contract excerpts and
 * analysis results may be used to improve ClauseCheck's AI.
 */
export default function AiConsentModal({ onChoose }) {
  const { t } = useI18n()
  useEscape(() => onChoose('declined'))

  return (
    <div className="modal-backdrop">
      <div
        className="modal consent-modal"
        role="dialog"
        aria-modal="true"
        aria-labelledby="ai-consent-title"
      >
        <h2 className="modal__title consent-modal__title" id="ai-consent-title">
          <Icon as={ShieldCheck} size={22} className="consent-modal__icon" />
          <span>{t('consent.title')}</span>
        </h2>

        <p className="consent-modal__lead">{t('consent.lead')}</p>

        <ul className="consent-modal__points">
          <li>{t('consent.point1')}</li>
          <li>{t('consent.point2')}</li>
          <li>{t('consent.point3')}</li>
        </ul>

        <div className="consent-modal__actions">
          <button type="button" className="pill-btn" onClick={() => onChoose('declined')}>
            {t('consent.decline')}
          </button>
          <button type="button" className="btn-primary" onClick={() => onChoose('accepted')}>
            {t('consent.accept')}
          </button>
        </div>
      </div>
    </div>
  )
}
