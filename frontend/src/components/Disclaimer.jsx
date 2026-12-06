import { Info } from 'lucide-react'
import { useI18n } from '../i18n/I18nContext.jsx'
import Icon from './Icon.jsx'

/**
 * Persistent, visible disclaimer — rendered in the app footer on every screen.
 * The compare screen is rule-based (no AI), so it gets its own wording.
 */
export default function Disclaimer({ compare = false }) {
  const { t } = useI18n()
  return (
    <footer className="disclaimer">
      <Icon as={Info} />
      <span>{t(compare ? 'compare.footer' : 'disclaimer.text')}</span>
    </footer>
  )
}
