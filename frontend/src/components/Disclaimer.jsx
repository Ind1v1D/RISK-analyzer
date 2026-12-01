import { useI18n } from '../i18n/I18nContext.jsx'

/**
 * Persistent, visible disclaimer — rendered in the app footer on every screen.
 * The compare screen is rule-based (no AI), so it gets its own wording.
 */
export default function Disclaimer({ compare = false }) {
  const { t } = useI18n()
  return <footer className="disclaimer">{t(compare ? 'compare.footer' : 'disclaimer.text')}</footer>
}
