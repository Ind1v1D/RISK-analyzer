import { useEffect, useMemo, useRef, useState } from 'react'
import { AlertTriangle, ArrowLeft, CheckCircle2, Equal, Info, Minus } from 'lucide-react'
import CompareChangePanel from './CompareChangePanel.jsx'
import Icon from './Icon.jsx'
import { useI18n } from '../i18n/I18nContext.jsx'
import {
  REAL_STATUSES,
  buildSegments,
  conclusionCounts,
  filterChanges,
  highlightBullets,
  refLabel,
  verdictSentence,
} from '../lib/compareText.js'
import { scrollBehavior } from '../lib/motion.js'
import { findSoftBreaks, isLineStart } from '../lib/clauseNumbers.js'
import DocPieces from './DocPieces.jsx'
import '../styles/Results.css'

const scrollToId = (id) => document.getElementById(id)?.scrollIntoView({ behavior: scrollBehavior(), block: 'center' })

const TONE_ICON = { riskier: AlertTriangle, safer: CheckCircle2, same: Equal, identical: CheckCircle2, noise: CheckCircle2 }

/** "Conclusion" section, styled like the contract summary on the analysis page. */
function ConclusionCard({ result, onSelect }) {
  const { t, lang } = useI18n()
  const sentence = verdictSentence(result, t, lang)
  const bullets = highlightBullets(result, t, lang)
  const counts = conclusionCounts(result)
  const topics = Array.isArray(result.conclusion?.topics_changed) ? result.conclusion.topics_changed : []

  return (
    <section className="summary-card cmp-conclusion" aria-labelledby="cmp-conclusion-title">
      <h2 id="cmp-conclusion-title" className="summary-card__title">
        {t('compare.conclusion')}
      </h2>
      <p className={`cmp-verdict cmp-verdict--${sentence.tone}`}>
        <span className="cmp-verdict__icon">
          <Icon as={TONE_ICON[sentence.tone] ?? Info} size={18} />
        </span>
        <span>{sentence.text}</span>
      </p>
      {bullets.length > 0 && (
        <div className="summary-card__block">
          <h3>{t('compare.mainChanges')}</h3>
          <ul className="cmp-bullets">
            {bullets.map((bullet) => (
              <li key={bullet.index}>
                <button type="button" className="cmp-link" onClick={() => onSelect(bullet.index, 'panel')}>
                  {bullet.text}
                </button>
              </li>
            ))}
          </ul>
        </div>
      )}
      {topics.length > 0 && (
        <div className="summary-card__block">
          <h3>{t('compare.topicsAffected')}</h3>
          <ul className="cmp-topics">
            {topics.map((topic) => (
              <li key={topic}>{t(`compare.topic.${topic}`)}</li>
            ))}
          </ul>
        </div>
      )}
      {counts.noise > 0 && counts.changed > 0 && (
        <p className="cmp-muted">{t('compare.noiseIgnored', { count: counts.noise })}</p>
      )}
    </section>
  )
}

/** Left column: the new version with changed clauses highlighted by status. */
function ComparedText({ text, changes, activeIndex, onSelect }) {
  const { t, lang } = useI18n()
  const segments = useMemo(() => buildSegments(text, changes), [text, changes])
  const soft = useMemo(() => findSoftBreaks(text), [text])
  let pos = 0

  return (
    <section className="doc-panel">
      <p className="doc-panel__label">{t('compare.docLabel')}</p>
      <ul className="cmp-legend" aria-label={t('compare.legend')}>
        {['modified', 'added', 'moved', 'removed'].map((status) => (
          <li key={status}>
            <span className={`cmp-legend__swatch cmp-legend__swatch--${status}`} aria-hidden="true" />
            {t(`compare.status.${status}`)}
          </li>
        ))}
      </ul>
      <div className="doc-text doc-text--numbered">
        {segments.map((segment, i) => {
          // Segments are consecutive slices of `text` (removed blocks add none),
          // so the running position tells whether a slice starts a line.
          const at = pos
          if (segment.type !== 'removed') pos += segment.text.length
          if (segment.type === 'text') {
            return (
              <span key={`t${i}`}>
                <DocPieces text={segment.text} atLineStart={isLineStart(text, at)} offset={at} soft={soft} />
              </span>
            )
          }
          const active = activeIndex === segment.index
          if (segment.type === 'removed') {
            const ref = refLabel(segment.change.clause_ref, t, lang)
            return (
              <button
                key={`r${segment.index}`}
                id={`cmp-mark-${segment.index}`}
                type="button"
                className={`cmp-removed${active ? ' cmp-removed--active' : ''}`}
                onClick={() => onSelect(segment.index, 'doc')}
              >
                <span className="cmp-removed__label">
                  <Icon as={Minus} />
                  <span>
                    {t('compare.removedHere')}
                    {ref ? `: ${ref}` : ''}
                  </span>
                </span>
                <del className="cmp-removed__text">{segment.change.before_text}</del>
              </button>
            )
          }
          return (
            <mark
              key={`m${segment.index}`}
              id={`cmp-mark-${segment.index}`}
              className={`mark cmp-mark cmp-mark--${segment.change.status}${active ? ' mark--active' : ''}`}
              onClick={() => onSelect(segment.index, 'doc')}
              title={t('compare.markTitle', { status: t(`compare.status.${segment.change.status}`) })}
            >
              <DocPieces text={segment.text} atLineStart={isLineStart(text, at)} offset={at} soft={soft} />
            </mark>
          )
        })}
      </div>
    </section>
  )
}

function EmptyResult({ tone, noise }) {
  const { t } = useI18n()
  const onlyNoise = tone === 'noise'
  return (
    <section className="summary-card cmp-empty" role="status">
      <Icon as={CheckCircle2} size={20} className="cmp-empty__icon" />
      <h2 className="summary-card__title">
        {onlyNoise ? t('compare.emptyNoiseTitle') : t('compare.emptyIdenticalTitle')}
      </h2>
      <p>{onlyNoise ? t('compare.emptyNoiseBody') : t('compare.emptyIdenticalBody')}</p>
      {onlyNoise && <p className="cmp-muted">{t('compare.noiseIgnored', { count: noise })}</p>}
    </section>
  )
}

/**
 * Comparison result, laid out like the analysis results page: title row with
 * count chips, disclaimer, conclusion card, then the new text next to the list
 * of changes (scroll-linked in both directions).
 */
export default function CompareResult({ result, onAgain, onBack }) {
  const { t, lang } = useI18n()
  const changes = useMemo(() => (Array.isArray(result.changes) ? result.changes : []), [result])
  const counts = conclusionCounts(result)
  const sentence = verdictSentence(result, t, lang)
  const [activeIndex, setActiveIndex] = useState(null)
  const [filter, setFilter] = useState('all')
  const pendingScroll = useRef(null)

  // A card hidden by the current filter is scrolled to after the filter resets.
  useEffect(() => {
    if (pendingScroll.current === null) return
    scrollToId(pendingScroll.current)
    pendingScroll.current = null
  }, [filter])

  /** Select a change and scroll the *other* column to it. */
  function select(index, from) {
    setActiveIndex(index)
    if (from === 'doc') {
      const id = `cmp-card-${index}`
      if (!filterChanges(changes, filter).includes(changes[index])) {
        pendingScroll.current = id
        setFilter('all')
      } else {
        scrollToId(id)
      }
    } else {
      scrollToId(`cmp-mark-${index}`)
    }
  }

  const empty = counts.changed === 0

  return (
    <section className="results compare-result" aria-live="polite">
      <header className="results__bar">
        <div>
          <h1 className="results__title">{t('compare.resultTitle')}</h1>
          <div className="results__counts">
            {REAL_STATUSES.map((status) => (
              <span key={status} className={`count-pill cmp-pill cmp-pill--${status}`}>
                {t(`compare.chip.${status}`, { count: counts[status] })}
              </span>
            ))}
          </div>
        </div>
        <div className="results__actions">
          <button type="button" className="btn-secondary" onClick={onBack}>
            <Icon as={ArrowLeft} />
            {t('compare.back')}
          </button>
          <button type="button" className="btn-primary" onClick={onAgain}>
            {t('compare.again')}
          </button>
        </div>
      </header>

      <div className="results__banner" role="note">
        <Icon as={Info} />
        <p>
          <strong>{t('compare.disclaimer')}</strong> {t('compare.bannerBody')}
        </p>
      </div>

      {result.ocr && (
        <div className="results__banner results__banner--ocr" role="note">
          <Icon as={AlertTriangle} />
          <p>{t('ocr.notice')}</p>
        </div>
      )}

      {empty ? (
        <EmptyResult tone={sentence.tone} noise={counts.noise} />
      ) : (
        <>
          <ConclusionCard result={result} onSelect={select} />
          <div className="results__grid">
            <ComparedText
              text={result.new_text || ''}
              changes={changes}
              activeIndex={activeIndex}
              onSelect={select}
            />
            <CompareChangePanel
              changes={changes}
              filter={filter}
              onFilter={setFilter}
              activeIndex={activeIndex}
              onSelect={select}
              unchanged={counts.unchanged}
            />
          </div>
        </>
      )}
    </section>
  )
}
