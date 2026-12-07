import { useLayoutEffect, useState } from 'react'
import { useI18n } from '../i18n/I18nContext.jsx'
import { minimapTicks } from '../lib/riskOverview.js'

const KEY = { High: 'high', Medium: 'medium', Low: 'low' }

/** Ticks from character positions: a rough first guess until layout is measured. */
function estimate(spans, length) {
  return minimapTicks(
    spans.map((s) => ({ index: s.index, level: s.flag.risk_level, offset: s.start })),
    length,
  )
}

/**
 * A thin strip beside the document with a tick at the relative position of
 * every highlighted clause. Positions are measured from the rendered marks and
 * re-measured when the document's size changes (fonts, window, language).
 *
 * It is a pointer shortcut only: the same clauses are reachable by keyboard
 * through the highlights, the flag list and the "start here" links, so the
 * strip is hidden from assistive technology and kept out of the tab order.
 * Hidden on narrow screens (CSS).
 */
export default function MiniMap({ docRef, spans, textLength, activeMark, onJump }) {
  const { t } = useI18n()
  const [ticks, setTicks] = useState(() => estimate(spans, textLength))

  useLayoutEffect(() => {
    const doc = docRef.current
    if (!doc) return undefined
    const measure = () => {
      const box = doc.getBoundingClientRect()
      if (!box.height) return
      const items = spans.map((s) => {
        const el = document.getElementById(`flag-${s.index}`)
        const offset = el ? el.getBoundingClientRect().top - box.top : Number.NaN
        return { index: s.index, level: s.flag.risk_level, offset }
      })
      setTicks(minimapTicks(items, box.height))
    }
    measure()
    // Web fonts change line breaks; measure again once they have loaded.
    let live = true
    document.fonts?.ready.then(() => {
      if (live) measure()
    })
    if (typeof ResizeObserver === 'undefined') {
      return () => {
        live = false
      }
    }
    const observer = new ResizeObserver(measure)
    observer.observe(doc)
    return () => {
      live = false
      observer.disconnect()
    }
  }, [docRef, spans])

  if (ticks.length === 0) return null

  return (
    <div className="minimap" aria-hidden="true">
      <div className="minimap__track">
        {ticks.map((tick) => {
          const label = `#${tick.index + 1} · ${t(`risk.${KEY[tick.level]}`)}`
          return (
            <button
              key={tick.index}
              type="button"
              tabIndex={-1}
              className={`minimap__tick minimap__tick--${KEY[tick.level]}${
                activeMark === tick.index ? ' minimap__tick--active' : ''
              }`}
              style={{ top: `${tick.top}%` }}
              title={label}
              onClick={() => onJump(tick.index)}
            />
          )
        })}
      </div>
    </div>
  )
}
