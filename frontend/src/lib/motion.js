// Motion preferences: smooth scrolling and the short "pulse" on a clause are
// only used when the user hasn't asked the system to reduce motion.

export function prefersReducedMotion(win = typeof window === 'undefined' ? undefined : window) {
  return Boolean(win?.matchMedia?.('(prefers-reduced-motion: reduce)')?.matches)
}

/** 'smooth', or 'auto' (an instant jump) when reduced motion is requested. */
export function scrollBehavior(win) {
  return prefersReducedMotion(win) ? 'auto' : 'smooth'
}

/**
 * Calls `fn` once scrolling has settled: on the `scrollend` event where the
 * browser has it, otherwise (or if no scroll happens) after `fallbackMs`.
 * Returns a function that cancels the call.
 */
export function afterScroll(fn, { win = window, fallbackMs = 600 } = {}) {
  let done = false
  const run = () => {
    if (done) return
    done = true
    cancel()
    fn()
  }
  const timer = win.setTimeout(run, fallbackMs)
  const cancel = () => {
    win.clearTimeout(timer)
    win.removeEventListener('scrollend', run)
  }
  if ('onscrollend' in win) win.addEventListener('scrollend', run, { once: true })
  return () => {
    done = true
    cancel()
  }
}
