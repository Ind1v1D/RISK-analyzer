import { useState } from 'react'
import { CheckCircle2 } from 'lucide-react'
import { useI18n } from '../i18n/I18nContext.jsx'
import Icon from './Icon.jsx'

// Quotes longer than this don't fit the two-line preview, so they get a toggle.
const PREVIEW_CHARS = 90

/**
 * Side panel listing every flag: risk badge, the flagged excerpt (truncated),
 * and the plain-language explanation a non-lawyer can understand.
 * Entries are scroll-linked with the highlights in the document.
 */
export default function FlagPanel({ flags, activeIndex, onSelect, unmatchedCount }) {
  const { t } = useI18n()
  const [expanded, setExpanded] = useState(() => new Set()) // IMP-3: open cards

  const toggleFull = (i) =>
    setExpanded((prev) => {
      const next = new Set(prev)
      if (next.has(i)) next.delete(i)
      else next.add(i)
      return next
    })

  if (flags.length === 0) {
    return (
      <aside className="flag-panel">
        <div className="empty-state">
          <Icon as={CheckCircle2} size={20} className="empty-state__icon" />
          <strong>{t('panel.emptyTitle')}</strong>
          <p>{t('panel.emptyBody')}</p>
        </div>
      </aside>
    )
  }

  return (
    <aside className="flag-panel">
      <div className="flag-panel__header">
        <h2 className="flag-panel__title">{t('panel.title', { count: flags.length })}</h2>
        <p className="flag-panel__notice">{t('panel.notice')}</p>
      </div>

      {flags.map((flag, i) => (
        <div
          key={i}
          id={`panel-${i}`}
          className={`flag-item${activeIndex === i ? ' flag-item--active' : ''}`}
          onClick={() => onSelect(i, 'panel')}
        >
          <div className="flag-item__head">
            <span className={`risk-badge risk-badge--${flag.risk_level.toLowerCase()}`}>
              {t(`risk.${flag.risk_level.toLowerCase()}`)}
            </span>
            <span className="flag-item__num">#{i + 1}</span>
          </div>
          <p className={`flag-item__quote${expanded.has(i) ? ' flag-item__quote--full' : ''}`}>
            “{flag.clause_text}”
          </p>
          {flag.clause_text.length > PREVIEW_CHARS && (
            <button
              className="flag-item__toggle"
              aria-expanded={expanded.has(i)}
              onClick={(e) => {
                e.stopPropagation() // don't also select the card / scroll the document
                toggleFull(i)
              }}
            >
              {expanded.has(i) ? t('panel.hideFull') : t('panel.showFull')}
            </button>
          )}
          <p className="flag-item__why">{flag.explanation}</p>
        </div>
      ))}

      {unmatchedCount > 0 && (
        <p className="flag-panel__footnote">{t('panel.unmatched', { count: unmatchedCount })}</p>
      )}
    </aside>
  )
}
