import { useEffect, useMemo, useRef, useState } from 'react'
import { AlertTriangle, FileDown, Info, Lock } from 'lucide-react'
import HighlightedText from './HighlightedText.jsx'
import Icon from './Icon.jsx'
import FlagPanel from './FlagPanel.jsx'
import MiniMap from './MiniMap.jsx'
import RiskOverview from './RiskOverview.jsx'
import SummaryCard from './SummaryCard.jsx'
import { locateFlags } from '../lib/spans.js'
import { canUse } from '../lib/usage.js'
import { afterScroll, prefersReducedMotion, scrollBehavior } from '../lib/motion.js'
import { useI18n } from '../i18n/I18nContext.jsx'
import '../styles/Results.css'

const pad = (n) => String(n).padStart(2, '0')

/** Scrolls `el` to the middle of `box` (a scrolling panel) without moving the page. */
function scrollWithin(box, el, behavior) {
  if (!box || !el || box.scrollHeight <= box.clientHeight) return
  const top = el.getBoundingClientRect().top - box.getBoundingClientRect().top + box.scrollTop
  box.scrollTo({ top: top - (box.clientHeight - el.offsetHeight) / 2, behavior })
}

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

/** Shown in the summary's place when the plan of this analysis doesn't include it. */
function LockedSummary({ upgraded, onSeePlans }) {
  const { t } = useI18n()
  return (
    <section className="locked-card" aria-labelledby="locked-summary-title">
      <div className="locked-card__text">
        <h2 id="locked-summary-title" className="locked-card__title">
          <Icon as={Lock} size={18} /> {t('summary.title')}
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

/**
 * Results screen — intentionally denser than the landing hero:
 * two columns, highlighted contract on the left, flag-by-flag explanations on
 * the right, scroll-linked in both directions.
 */
export default function Results({ result, onReset, account, onSeePlans }) {
  const { t } = useI18n()
  // Features of the plan this analysis ran on (the server already left out what isn't included).
  const summaryAllowed = canUse('summary', result)
  const pdfAllowed = canUse('pdf_report', result)
  // Strict for the account: only a loaded state that includes the feature means "plan changed".
  const accountHas = (feature) => account?.features?.[feature] === true
  const { full_text: fullText, flags } = result
  const [activeIndex, setActiveIndex] = useState(null)
  const docRef = useRef(null)
  // The clause that briefly pulses after a jump (null, or a mark index).
  const [pulseIndex, setPulseIndex] = useState(null)
  const pulseJob = useRef({ cancelScroll: null, timer: null, frame: null })

  function stopPulse() {
    const job = pulseJob.current
    job.cancelScroll?.()
    clearTimeout(job.timer)
    cancelAnimationFrame(job.frame)
    pulseJob.current = { cancelScroll: null, timer: null, frame: null }
  }

  useEffect(() => stopPulse, [])

  /** Pulses the mark (~600 ms) once it has scrolled into view. Skipped for reduced motion. */
  function pulse(markIndex, el) {
    stopPulse()
    setPulseIndex(null) // restarts the animation when the same clause is pulsed again
    if (prefersReducedMotion()) return
    const start = () => {
      pulseJob.current.frame = requestAnimationFrame(() => {
        setPulseIndex(markIndex)
        pulseJob.current.timer = setTimeout(() => setPulseIndex(null), 700)
      })
    }
    const box = el.getBoundingClientRect()
    const visible = box.top >= 0 && box.bottom <= window.innerHeight
    if (visible) start()
    else pulseJob.current.cancelScroll = afterScroll(start)
  }

  const located = useMemo(() => locateFlags(fullText, flags), [fullText, flags])
  // Only flags that truly couldn't be found; overlapped ones are still highlighted.
  const unmatchedCount = located.notFound.length
  // The mark that visually represents the selected flag (itself, or the one it overlaps).
  const activeMark = activeIndex === null ? null : (located.hostOf.get(activeIndex) ?? null)

  /**
   * Select a flag and bring it into view.
   *   from 'mark'  (a highlight in the text): scroll the flag list to its card.
   *   from 'panel' (a card): scroll the document to the clause.
   *   from 'overview' / 'map': scroll the document, and the flag list inside itself.
   * A flag whose clause wasn't found in the text has only its card to go to.
   */
  function select(index, from) {
    setActiveIndex(index)
    const behavior = scrollBehavior()
    const card = document.getElementById(`panel-${index}`)
    const markIndex = located.hostOf.get(index)
    const mark = markIndex === undefined ? null : document.getElementById(`flag-${markIndex}`)
    if (from === 'mark' || !mark) {
      card?.scrollIntoView({ behavior, block: 'center' })
      return
    }
    mark.scrollIntoView({ behavior, block: 'center' })
    pulse(markIndex, mark)
    if (from !== 'panel') scrollWithin(card?.closest('.flag-panel'), card, behavior)
  }

  return (
    <section className="results">
      <header className="results__bar">
        <h1 className="results__title">{t('results.title')}</h1>
        <div className="results__actions">
          {pdfAllowed ? (
            <button className="btn-secondary" onClick={printReport}>
              <Icon as={FileDown} />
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
              <Icon as={Lock} />
              {t('results.download')}
            </button>
          )}
          <button className="btn-primary" onClick={onReset}>
            {t('results.again')}
          </button>
        </div>
      </header>

      <RiskOverview flags={flags} onJump={(i) => select(i, 'overview')} />

      <div className="results__banner" role="note">
        <Icon as={Info} />
        <p>
          <strong>{t('results.banner.title')}</strong> {t('results.banner.body')}
        </p>
      </div>

      {result.ocr && (
        <div className="results__banner results__banner--ocr" role="note">
          <Icon as={AlertTriangle} />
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

      <div className="results__grid results__grid--map">
        <section className="doc-panel">
          <p className="doc-panel__label">{t('results.docLabel')}</p>
          <HighlightedText
            fullText={fullText}
            spans={located.spans}
            activeIndex={activeMark}
            pulseIndex={pulseIndex}
            onSelect={select}
            textRef={docRef}
          />
        </section>

        <MiniMap
          docRef={docRef}
          spans={located.spans}
          textLength={fullText.length}
          activeMark={activeMark}
          onJump={(i) => select(i, 'map')}
        />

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
