import { useEffect, useRef, useState } from 'react'
import { signIn, signUp } from '../api.js'
import '../styles/Account.css'
import { useI18n } from '../i18n/I18nContext.jsx'
import { useEscape } from '../lib/useEscape.js'

const MIN_PASSWORD = 8 // same rule as the backend (accounts.PASSWORD_MIN)

/** Sign in / create account dialog. Calls onSuccess(accountState) and lets the parent close it. */
export default function AuthModal({ initialMode = 'signin', onClose, onSuccess }) {
  const { t, lang } = useI18n()
  const [mode, setMode] = useState(initialMode) // 'signin' | 'signup'
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const emailInput = useRef(null)
  useEscape(onClose)

  useEffect(() => {
    emailInput.current?.focus()
  }, [mode])

  function switchMode(next) {
    setMode(next)
    setError('')
  }

  async function submit(e) {
    e.preventDefault()
    if (busy) return
    setBusy(true)
    setError('')
    try {
      const call = mode === 'signup' ? signUp : signIn
      const account = await call({ email, password, lang })
      onSuccess(account)
    } catch (err) {
      setError(err.code === 'network' ? t('errors.network') : err.message || t('auth.error'))
      setBusy(false)
    }
  }

  const tabs = [
    { id: 'signin', label: t('auth.tab.signin') },
    { id: 'signup', label: t('auth.tab.signup') },
  ]

  return (
    <div className="modal-backdrop" onClick={onClose}>
      <div
        className="modal modal--narrow"
        role="dialog"
        aria-modal="true"
        aria-labelledby="auth-title"
        onClick={(e) => e.stopPropagation()}
      >
        <h2 className="modal__title" id="auth-title">
          {t('auth.title')}
        </h2>

        <div className="auth-tabs" role="tablist" aria-label={t('auth.title')}>
          {tabs.map(({ id, label }) => (
            <button
              key={id}
              type="button"
              role="tab"
              id={`auth-tab-${id}`}
              aria-selected={mode === id}
              aria-controls="auth-form"
              className={`auth-tab${mode === id ? ' auth-tab--active' : ''}`}
              onClick={() => switchMode(id)}
            >
              {label}
            </button>
          ))}
        </div>

        <form
          id="auth-form"
          className="auth-form"
          role="tabpanel"
          aria-labelledby={`auth-tab-${mode}`}
          onSubmit={submit}
        >
          <label className="field">
            <span className="field__label">{t('auth.email')}</span>
            <input
              ref={emailInput}
              className="field__input"
              type="email"
              name="email"
              autoComplete="email"
              required
              maxLength={254}
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              disabled={busy}
            />
          </label>

          <label className="field">
            <span className="field__label">{t('auth.password')}</span>
            <input
              className="field__input"
              type="password"
              name="password"
              autoComplete={mode === 'signup' ? 'new-password' : 'current-password'}
              required
              minLength={mode === 'signup' ? MIN_PASSWORD : undefined}
              maxLength={256}
              aria-describedby={mode === 'signup' ? 'auth-password-hint' : undefined}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              disabled={busy}
            />
            {mode === 'signup' && (
              <span className="field__hint" id="auth-password-hint">
                {t('auth.passwordHint')}
              </span>
            )}
          </label>

          {error && (
            <p className="auth-form__error" role="alert">
              {error}
            </p>
          )}

          <p className="modal__hint">{t('auth.privacy')}</p>

          <div className="modal__buttons">
            <button type="button" className="pill-btn" onClick={onClose}>
              {t('auth.cancel')}
            </button>
            <button type="submit" className="btn-primary" disabled={busy} aria-busy={busy}>
              {busy ? t('auth.loading') : t(`auth.submit.${mode}`)}
            </button>
          </div>
        </form>
      </div>
    </div>
  )
}
