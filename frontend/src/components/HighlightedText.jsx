import { useI18n } from '../i18n/I18nContext.jsx'

/**
 * Renders the original contract text with each flagged clause marked by a
 * coloured underline and a dot in the left margin (step 5 of the pipeline);
 * only the selected clause gets a background tint. Highlights act as buttons
 * (click, Enter or Space) that select the matching flag in the side panel.
 * The margin dot names the risk level, so colour is not the only signal.
 */
export default function HighlightedText({ fullText, spans, activeIndex, onSelect, textRef }) {
  const { t } = useI18n()

  const nodes = []
  let cursor = 0
  for (const span of spans) {
    if (span.start > cursor) {
      nodes.push(<span key={`t${cursor}`}>{fullText.slice(cursor, span.start)}</span>)
    }
    const level = span.flag.risk_level.toLowerCase()
    const risk = t(`risk.${level}`)
    const active = activeIndex === span.index
    nodes.push(
      <mark
        key={`m${span.index}`}
        id={`flag-${span.index}`}
        className={`mark mark--risk mark--${level}${active ? ' mark--active' : ''}`}
        role="button"
        tabIndex={0}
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
        {fullText.slice(span.start, span.end)}
      </mark>,
    )
    cursor = span.end
  }
  if (cursor < fullText.length) {
    nodes.push(<span key={`t${cursor}`}>{fullText.slice(cursor)}</span>)
  }

  return (
    <p className="doc-text doc-text--results" ref={textRef}>
      {nodes}
    </p>
  )
}
