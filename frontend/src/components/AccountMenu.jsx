import { useEffect, useRef, useState } from 'react'
import '../styles/Account.css'
import { useI18n } from '../i18n/I18nContext.jsx'
import { hasLimit } from '../lib/usage.js'
import UsageMeter from './UsageMeter.jsx'

const UserIcon = () => (
  <svg width="17" height="17" viewBox="0 0 24 24" fill="none" aria-hidden="true">
    <circle cx="12" cy="8" r="4" stroke="currentColor" strokeWidth="2" />
    <path d="M4 20c1.5-3.5 4.5-5 8-5s6.5 1.5 8 5" stroke="currentColor" strokeWidth="2" strokeLinecap="round" />
  </svg>
)

export function PlanBadge({ plan }) {
  const { t } = useI18n()
  return <span className={`plan-badge plan-badge--${plan}`}>{t(`plan.${plan}`)}</span>
}

/**
 * Navbar account area. Signed out: a "Sign in" button. Signed in: a disclosure
 * button (icon + plan badge) that opens a small panel with the email, the
 * usage meter, "Change plan" and "Sign out". Closes on Escape / outside click.
 */
export default function AccountMenu({ account, onSignIn, onPlans, onSignOut }) {
  const { t } = useI18n()
  const [open, setOpen] = useState(false)
  const root = useRef(null)
  const trigger = useRef(null)

  useEffect(() => {
    if (!open) return undefined
    const onDown = (e) => {
      if (!root.current?.contains(e.target)) setOpen(false)
    }
    const onKey = (e) => {
      if (e.key === 'Escape') {
        setOpen(false)
        trigger.current?.focus()
      }
    }
    document.addEventListener('mousedown', onDown)
    window.addEventListener('keydown', onKey)
    return () => {
      document.removeEventListener('mousedown', onDown)
      window.removeEventListener('keydown', onKey)
    }
  }, [open])

  if (!account?.signed_in) {
    return (
      <button className="pill-btn navbar__signin" onClick={onSignIn}>
        {t('nav.signIn')}
      </button>
    )
  }

  const choose = (fn) => () => {
    setOpen(false)
    fn()
  }

  return (
    <div className="account" ref={root}>
      <button
        ref={trigger}
        className="account__trigger"
        aria-expanded={open}
        aria-controls="account-panel"
        aria-label={t('account.menu', { email: account.email })}
        title={account.email}
        onClick={() => setOpen((v) => !v)}
      >
        <UserIcon />
        <PlanBadge plan={account.plan} />
      </button>

      {open && (
        <div className="account__panel" id="account-panel">
          <p className="account__label">{t('account.signedInAs')}</p>
          <p className="account__email">{account.email}</p>
          <div className="account__plan">
            <PlanBadge plan={account.plan} />
          </div>
          {hasLimit(account) && <UsageMeter used={account.used} limit={account.limit} />}
          <div className="account__actions">
            {hasLimit(account) && (
              <button className="account__item" onClick={choose(onPlans)}>
                {t('account.changePlan')}
              </button>
            )}
            <button className="account__item" onClick={choose(onSignOut)}>
              {t('account.signOut')}
            </button>
          </div>
        </div>
      )}
    </div>
  )
}
