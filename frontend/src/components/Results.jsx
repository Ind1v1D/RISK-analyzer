import { useMemo, useState } from 'react'
import HighlightedText from './HighlightedText.jsx'
import FlagPanel from './FlagPanel.jsx'
import SummaryCard from './SummaryCard.jsx'
import { locateFlags } from '../lib/spans.js'
import { canUse } from '../lib/usage.js'
import { useI18n } from '../i18n/I18nContext.jsx'
import '../styles/Results.css'

const pad = (n) => String(n).padStart(2, '0')

/** Opens the browser print dialog with a dated document title (-> PDF file name). */
function printReport() {
  const d = new Date()
  const previous = document.title
  document.title = `ClauseCheck-report-${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`
  const restore = () => {
    document.title = previous
    window.removeEventListener('afterprint', restore)
  }
  window.addEventListener('afterprint', restore)
  window.print()
}

/**
 * Results screen — intentionally denser than the landing hero:
 * two columns, highlighted contract on the left, flag-by-flag explanations on
 * the right, scroll-linked in both directions.
 */
const LockIcon = () => (
  <svg width="15" height="15" viewBox="0 0 24 24" fill="none" aria-hidden="true">
    <rect x="5" y="11" width="14" height="9" rx="2" stroke="currentColor" strokeWidth="2" />
    <path d="M8 11V8a4 4 0 0 1 8 0v3" stroke="currentColor" strokeWidth="2" strokeLinecap="round" />
  </svg>
)

/** Shown in the summary's place when the plan of this analysis doesn't include it. */
function LockedSummary({ upgraded, onSeePlans }) {
  const { t } = useI18n()
  return (
    <section className="locked-card" aria-labelledby="locked-summary-title">
      <div className="locked-card__text">
        <h2 id="locked-summary-title" className="locked-card__title">
          <LockIcon /> {t('summary.title')}
        </h2>
        <p>{upgraded ? t('locked.analyzeAgain') : t('locked.summary')}</p>
      </div>
      {!upgraded && (
        <button className="btn-secondary" onClick={onSeePlans}>
          {t('quota.seePlans')}
        </button>
      )}
    </section>
  )
}

export default function Results({ result, onReset, account, onSeePlans }) {
  const { t } = useI18n()
  // Features of the plan this analysis ran on (the server already left out what isn't included).
  const summaryAllowed = canUse('summary', result)
  const pdfAllowed = canUse('pdf_report', result)
  // Strict for the account: only a loaded state that includes the feature means "plan changed".
  const accountHas = (feature) => account?.features?.[feature] === true
  const { full_text: fullText, flags } = result
  const [activeIndex, setActiveIndex] = useState(null)

  const located = useMemo(() => locateFlags(fullText, flags), [fullText, flags])
  // Only flags that truly couldn't be found; overlapped ones are still highlighted.
  const unmatchedCount = located.notFound.length
  // The mark that visually represents the selected flag (itself, or the one it overlaps).
  const activeMark = activeIndex === null ? null : (located.hostOf.get(activeIndex) ?? null)

  const counts = useMemo(() => {
    const c = { High: 0, Medium: 0, Low: 0 }
    flags.forEach((f) => {
      c[f.risk_level] = (c[f.risk_level] || 0) + 1
    })
    return c
  }, [flags])

  /** Select a flag and scroll the *other* column to it. */
  function select(index, from) {
    setActiveIndex(index)
    const markIndex = located.hostOf.get(index) ?? index
    const target =
      from === 'panel' ? document.getElementById(`flag-${markIndex}`) : document.getElementById(`panel-${index}`)
    target?.scrollIntoView({ behavior: 'smooth', block: 'center' })
  }

  return (
    <section className="results">
      <header className="results__bar">
        <div>
          <h1 className="results__title">{t('results.title')}</h1>
          <div className="results__counts">
            <span className="count-pill count-pill--high">{t('results.countHigh', { count: counts.High })}</span>
            <span className="count-pill count-pill--medium">{t('results.countMedium', { count: counts.Medium })}</span>
            <span className="count-pill count-pill--low">{t('results.countLow', { count: counts.Low })}</span>
          </div>
        </div>
        <div className="results__actions">
          {pdfAllowed ? (
            <button className="btn-secondary" onClick={printReport}>
              {t('results.download')}
            </button>
          ) : (
            // Looks disabled but stays clickable: it opens the plans instead.
            <button
              className="btn-secondary btn-secondary--locked"
              onClick={onSeePlans}
              title={accountHas('pdf_report') ? t('locked.pdfAgain') : t('locked.pdf')}
              aria-describedby="pdf-locked-hint"
            >
              <LockIcon /> {t('results.download')}
            </button>
          )}
          <button className="btn-primary" onClick={onReset}>
            {t('results.again')}
          </button>
        </div>
      </header>

      <div className="results__banner" role="note">
        <p>
          <strong>{t('results.banner.title')}</strong> {t('results.banner.body')}
        </p>
      </div>

      {result.ocr && (
        <div className="results__banner results__banner--ocr" role="note">
          <p>{t('ocr.notice')}</p>
        </div>
      )}

      {!pdfAllowed && (
        <p className="results__locked-hint" id="pdf-locked-hint">
          {accountHas('pdf_report') ? t('locked.pdfAgain') : t('locked.pdf')}
        </p>
      )}

      {summaryAllowed ? (
        <SummaryCard summary={result.summary} />
      ) : (
        <LockedSummary upgraded={accountHas('summary')} onSeePlans={onSeePlans} />
      )}

      <div className="results__grid">
        <section className="doc-panel">
          <p className="doc-panel__label">{t('results.docLabel')}</p>
          <HighlightedText
            fullText={fullText}
            spans={located.spans}
            activeIndex={activeMark}
            onSelect={select}
          />
        </section>

        <FlagPanel
          flags={flags}
          activeIndex={activeIndex}
          onSelect={select}
          unmatchedCount={unmatchedCount}
        />
      </div>
    </section>
  )
}
