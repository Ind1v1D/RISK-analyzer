import { useState } from 'react'
import { ArrowDown, ArrowUp, Equal } from 'lucide-react'
import { useI18n } from '../i18n/I18nContext.jsx'
import Icon from './Icon.jsx'
import { FILTERS, changeLine, filterChanges, filterCounts, refLabel, riskDirection, termChip } from '../lib/compareText.js'

const RISK_ICON = { up: ArrowUp, down: ArrowDown, same: Equal }

/** The existing del/ins word diff. */
function WordDiff({ parts }) {
  const { t } = useI18n()
  return (
    <p className="compare-diff" aria-label={t('compare.wordDiff')}>
      {parts.map((part, i) =>
        part.kind === 'removed' ? (
          <del key={i}>{part.text}</del>
        ) : part.kind === 'added' ? (
          <ins key={i}>{part.text}</ins>
        ) : (
          <span key={i}>{part.text}</span>
        ),
      )}
    </p>
  )
}

function ChangeCard({ change, index, active, onSelect }) {
  const { t, lang } = useI18n()
  const [open, setOpen] = useState(false)
  const direction = riskDirection(change)
  const ref = refLabel(change.clause_ref, t, lang)
  const line = changeLine(change, t, lang)
  const terms = (Array.isArray(change.key_terms) ? change.key_terms : []).map(termChip).filter(Boolean)
  const select = () => onSelect(index, 'panel')

  return (
    <article
      id={`cmp-card-${index}`}
      className={`flag-item cmp-card${active ? ' flag-item--active' : ''}`}
      onClick={select}
      onKeyDown={(e) => {
        if (e.target === e.currentTarget && (e.key === 'Enter' || e.key === ' ')) {
          e.preventDefault()
          select()
        }
      }}
      tabIndex={0}
      aria-current={active ? 'true' : undefined}
    >
      <div className="flag-item__head">
        <span className={`cmp-status cmp-status--${change.status}`}>{t(`compare.status.${change.status}`)}</span>
        <span className={`cmp-risk cmp-risk--${direction}`}>
          <Icon as={RISK_ICON[direction]} />
          {t(`compare.riskBadge.${direction}`)}
        </span>
      </div>
      {ref && <h3 className="cmp-card__ref">{ref}</h3>}
      {line && <p className="flag-item__why">{line}</p>}
      {terms.length > 0 && (
        <div className="cmp-terms">
          {terms.map((term, i) => (
            <span key={i}>{term}</span>
          ))}
        </div>
      )}
      <button
        type="button"
        className="flag-item__toggle cmp-card__toggle"
        aria-expanded={open}
        onClick={(e) => {
          e.stopPropagation() // don't also select the card / scroll the document
          setOpen((v) => !v)
        }}
      >
        {open ? t('compare.hideDetails') : t('compare.showDetails')}
      </button>
      {open && (
        <div className="cmp-card__details" onClick={(e) => e.stopPropagation()}>
          {change.before_text && (
            <p className="compare-change__text">
              <b>{t('compare.before')}:</b> {change.before_text}
            </p>
          )}
          {change.after_text && (
            <p className="compare-change__text">
              <b>{t('compare.after')}:</b> {change.after_text}
            </p>
          )}
          {change.status === 'modified' && Array.isArray(change.word_diff) && <WordDiff parts={change.word_diff} />}
        </div>
      )}
    </article>
  )
}

/**
 * Right column: filter tabs and one card per real change (unchanged clauses
 * and formatting noise are never listed). Mirrors FlagPanel on the analysis page.
 */
export default function CompareChangePanel({ changes, filter, onFilter, activeIndex, onSelect, unchanged }) {
  const { t } = useI18n()
  const counts = filterCounts(changes)
  const visible = new Set(filterChanges(changes, filter))

  return (
    <aside className="flag-panel cmp-panel">
      <div className="flag-panel__header">
        <h2 className="flag-panel__title">{t('compare.panelTitle', { count: counts.all })}</h2>
        <div className="cmp-filters" role="group" aria-label={t('compare.filterLabel')}>
          {FILTERS.map((key) => (
            <button
              key={key}
              type="button"
              className={`cmp-filter${filter === key ? ' cmp-filter--active' : ''}`}
              aria-pressed={filter === key}
              onClick={() => onFilter(key)}
            >
              {t(`compare.filter.${key}`)} <span className="cmp-filter__count">{counts[key]}</span>
            </button>
          ))}
        </div>
      </div>

      {visible.size === 0 && <p className="flag-panel__footnote">{t('compare.filterEmpty')}</p>}
      {changes.map((change, index) =>
        visible.has(change) ? (
          <ChangeCard key={index} change={change} index={index} active={activeIndex === index} onSelect={onSelect} />
        ) : null,
      )}

      {unchanged > 0 && <p className="flag-panel__footnote">{t('compare.unchangedCount', { count: unchanged })}</p>}
    </aside>
  )
}
