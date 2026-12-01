import { FileCheck2, Moon, Settings, Sun } from 'lucide-react'
import { useI18n } from '../i18n/I18nContext.jsx'
import { useTheme } from '../theme/ThemeContext.jsx'
import AccountMenu from './AccountMenu.jsx'
import Icon from './Icon.jsx'

/** Solid navbar: logo left, text links + account + theme toggle + settings right. */
export default function Navbar({
  loading,
  onHome,
  onExample,
  onCompare,
  onHowItWorks,
  onSettings,
  account,
  onSignIn,
  onPlans,
  onSignOut,
}) {
  const { t } = useI18n()
  const { theme, toggleTheme } = useTheme()
  const themeLabel = theme === 'dark' ? t('nav.themeToLight') : t('nav.themeToDark')

  return (
    <header className="navbar">
      <button className="navbar__logo" onClick={onHome} title={t('nav.home')}>
        <span className="navbar__mark">
          <Icon as={FileCheck2} />
        </span>
        ClauseCheck
      </button>

      <nav className="navbar__links">
        <button className="navbar__link" onClick={onHowItWorks}>
          {t('nav.howItWorks')}
        </button>
        <button className="navbar__link" onClick={onExample} disabled={loading}>
          {t('nav.example')}
        </button>
        <button className="navbar__link" onClick={onCompare} disabled={loading}>
          {t('nav.compare')}
        </button>

        <div className="navbar__actions">
          <AccountMenu account={account} onSignIn={onSignIn} onPlans={onPlans} onSignOut={onSignOut} />
          <button
            className="icon-btn"
            onClick={toggleTheme}
            title={themeLabel}
            aria-label={themeLabel}
          >
            <Icon as={theme === 'dark' ? Sun : Moon} size={18} />
          </button>
          <button
            className="icon-btn"
            onClick={onSettings}
            title={t('nav.settings')}
            aria-label={t('nav.settings')}
          >
            <Icon as={Settings} size={18} />
          </button>
        </div>
      </nav>
    </header>
  )
}
