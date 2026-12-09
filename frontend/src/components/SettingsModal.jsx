import { Check } from 'lucide-react'
import { useI18n } from '../i18n/I18nContext.jsx'
import Icon from './Icon.jsx'
import { useEscape } from '../lib/useEscape.js'

/** Settings dialog — interface language and AI improvement data consent. */
export default function SettingsModal({ onClose, aiConsent, onAiConsentChange }) {
  const { t, lang, setLang, languages } = useI18n()
  useEscape(onClose)
  const consentAccepted = aiConsent === 'accepted'

  return (
    <div className="modal-backdrop" onClick={onClose}>
      <div
        className="modal"
        role="dialog"
        aria-modal="true"
        aria-label={t('settings.title')}
        onClick={(e) => e.stopPropagation()}
      >
        <h2 className="modal__title">{t('settings.title')}</h2>

        <h3 className="modal__section">{t('settings.language')}</h3>
        <div className="lang-options" role="radiogroup" aria-label={t('settings.language')}>
          {languages.map(({ code, label }) => (
            <button
              key={code}
              role="radio"
              aria-checked={lang === code}
              className={`lang-option${lang === code ? ' lang-option--active' : ''}`}
              onClick={() => setLang(code)}
            >
              <span>{label}</span>
              {lang === code && <Icon as={Check} size={18} />}
            </button>
          ))}
        </div>
        <p className="modal__hint">{t('settings.languageHint')}</p>

        <h3 className="modal__section modal__section--spaced">{t('settings.aiConsent')}</h3>
        <div className="lang-options" role="radiogroup" aria-label={t('settings.aiConsent')}>
          <button
            type="button"
            role="radio"
            aria-checked={!consentAccepted}
            className={`lang-option${!consentAccepted ? ' lang-option--active' : ''}`}
            onClick={() => onAiConsentChange?.('declined')}
          >
            <span>{t('settings.aiConsentDecline')}</span>
            {!consentAccepted && <Icon as={Check} size={18} />}
          </button>
          <button
            type="button"
            role="radio"
            aria-checked={consentAccepted}
            className={`lang-option${consentAccepted ? ' lang-option--active' : ''}`}
            onClick={() => onAiConsentChange?.('accepted')}
          >
            <span>{t('settings.aiConsentAccept')}</span>
            {consentAccepted && <Icon as={Check} size={18} />}
          </button>
        </div>
        <p className="modal__hint">{t('settings.aiConsentHint')}</p>

        <button className="pill-btn modal__close" onClick={onClose}>
          {t('settings.close')}
        </button>
      </div>
    </div>
  )
}
