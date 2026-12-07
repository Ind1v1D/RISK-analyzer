import { useMemo } from 'react'
import { useI18n } from '../i18n/I18nContext.jsx'
import { clauseNumberAt, findSoftBreaks, isLineStart } from '../lib/clauseNumbers.js'
import DocPieces from './DocPieces.jsx'

/**
 * Renders the original contract text with each flagged clause marked by a
 * coloured underline and a dot in the left margin (step 5 of the pipeline);
 * only the selected clause gets a background tint. Highlights act as buttons
 * (click, Enter or Space) that select the matching flag in the side panel.
 * The margin dot names the risk level, so colour is not the only signal.
 * Clause numbers found at line starts hang in the same margin (DocPieces).
 * `pulseIndex` briefly animates the clause the user just jumped to.
 */
export default function HighlightedText({ fullText, spans, activeIndex, pulseIndex = null, onSelect, textRef }) {
  const { t, lang } = useI18n()
  const soft = useMemo(() => findSoftBreaks(fullText), [fullText])

  const nodes = []
  let cursor = 0
  for (const span of spans) {
    if (span.start > cursor) {
      nodes.push(
        <span key={`t${cursor}`}>
          <DocPieces
            text={fullText.slice(cursor, span.start)}
            atLineStart={isLineStart(fullText, cursor)}
            offset={cursor}
            soft={soft}
          />
        </span>,
      )
    }
    const level = span.flag.risk_level.toLowerCase()
    const risk = t(`risk.${level}`)
    const active = activeIndex === span.index
    // A short accessible name instead of the whole clause text.
    const clause = clauseNumberAt(fullText, span.start)
    const label = clause
      ? t('mark.labelClause', { n: clause, risk: risk.toLocaleLowerCase(lang) })
      : t('mark.labelFlag', { n: span.index + 1, risk: risk.toLocaleLowerCase(lang) })
    nodes.push(
      <mark
        key={`m${span.index}`}
        id={`flag-${span.index}`}
        className={`mark mark--risk mark--${level}${active ? ' mark--active' : ''}${
          pulseIndex === span.index ? ' mark--pulse' : ''
        }`}
        role="button"
        tabIndex={0}
        aria-label={label}
        aria-current={active ? 'true' : undefined}
        onClick={() => onSelect(span.index, 'mark')}
        onKeyDown={(e) => {
          if (e.key === 'Enter' || e.key === ' ') {
            e.preventDefault()
            onSelect(span.index, 'mark')
          }
        }}
        title={t('mark.title', { risk })}
      >
        <span className="mark-dot" role="img" aria-label={risk} title={risk} />
        <DocPieces
          text={fullText.slice(span.start, span.end)}
          atLineStart={isLineStart(fullText, span.start)}
          offset={span.start}
          soft={soft}
        />
      </mark>,
    )
    cursor = span.end
  }
  if (cursor < fullText.length) {
    nodes.push(
      <span key={`t${cursor}`}>
        <DocPieces text={fullText.slice(cursor)} atLineStart={isLineStart(fullText, cursor)} offset={cursor} soft={soft} />
      </span>,
    )
  }

  return (
    <p className="doc-text doc-text--results doc-text--numbered" ref={textRef}>
      {nodes}
    </p>
  )
}
