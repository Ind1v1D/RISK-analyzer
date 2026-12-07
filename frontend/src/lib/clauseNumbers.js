// Finds clause numbers at the start of lines ("1. ", "2.1 ", "3) ", "4.2.1. ")
// so they can hang in the document's left margin.
//
// Works on plain strings and never adds, drops or reorders characters: joining
// the returned pieces gives back the input exactly. The highlight offsets
// (lib/spans.js, and the code-point -> UTF-16 mapping in lib/compareText.js)
// are computed on the full text before rendering, so they are unaffected;
// this only decides how already-sliced text is wrapped in elements.

// "1." "12)" "1.2." "1.2.3)"  — or a dotted number without the final dot
// ("2.1") but then only before a capital letter, so "1.5 million" at the start
// of a wrapped line is not mistaken for a clause number.
const CLAUSE_NUMBER = /^([ \t]*)(\d{1,3}(?:\.\d{1,3})*[.)]|\d{1,3}(?:\.\d{1,3})+(?=[ \t]+\p{Lu}))([ \t]+)(?=\S)/u

/**
 * @param {string} text        a slice of the document
 * @param {boolean} atLineStart whether the slice begins at the start of a line
 * @returns {{kind: 'text'|'num'|'gap', text: string}[]}
 *   'num' is the clause number, 'gap' the whitespace around it (kept so the
 *   text is unchanged, hidden while the number hangs in the margin).
 */
export function splitClauseNumbers(text, atLineStart = true) {
  const source = String(text ?? '')
  const pieces = []
  let from = 0 // start of plain text not yet emitted
  let pos = 0
  let lineStart = atLineStart
  while (pos < source.length) {
    if (lineStart) {
      const eol = source.indexOf('\n', pos)
      const line = source.slice(pos, eol === -1 ? source.length : eol)
      const match = CLAUSE_NUMBER.exec(line)
      if (match) {
        if (pos > from) pieces.push({ kind: 'text', text: source.slice(from, pos) })
        const [whole, lead, num, trail] = match
        if (lead) pieces.push({ kind: 'gap', text: lead })
        pieces.push({ kind: 'num', text: num })
        pieces.push({ kind: 'gap', text: trail })
        pos += whole.length
        from = pos
      }
    }
    const next = source.indexOf('\n', pos)
    if (next === -1) break
    pos = next + 1
    lineStart = true
  }
  if (from < source.length) pieces.push({ kind: 'text', text: source.slice(from) })
  return pieces
}

/** True when position `index` of `text` is the start of a line. */
export function isLineStart(text, index) {
  return index === 0 || text[index - 1] === '\n'
}

// ---------------------------------------------------------------------------
// Soft line breaks. Text extracted from .txt files and many PDFs is
// hard-wrapped at ~70-100 characters. In a narrower reading column every such
// line would wrap twice, so newlines that are only wrap points are shown as
// spaces (the newline character stays in the DOM, only its CSS white-space
// changes). Paragraph breaks, short lines (headings, signatures) and lines
// before a numbered clause, bullet or list item keep their break.

// Starts a new block: "1." "2.1 " "3)" "- " "• " "(a) " "a) "
const STARTS_BLOCK = /^[ \t]*(?:\d{1,3}(?:\.\d{1,3})*[.)]|\d{1,3}(?:\.\d{1,3})+[ \t]|[-–—•*·▪][ \t]|\(?[\p{L}\d]{1,3}\)[ \t])/u

/**
 * Indexes of '\n' characters in `text` that are wrap points, not real breaks.
 * Only applies when the text looks hard-wrapped: most lines end near one
 * width (90th percentile of line lengths) between 30 and 120 characters.
 */
export function findSoftBreaks(text) {
  const source = String(text ?? '')
  const soft = new Set()
  const lines = source.split('\n')
  const lengths = lines.map((l) => l.trimEnd().length).filter((n) => n > 0).sort((a, b) => a - b)
  if (lengths.length < 3) return soft
  const width = lengths[Math.floor(0.9 * (lengths.length - 1))]
  if (width < 30 || width > 120) return soft
  let pos = 0
  for (let i = 0; i < lines.length - 1; i += 1) {
    const line = lines[i].trimEnd()
    const next = lines[i + 1]
    const newline = pos + lines[i].length
    if (
      line.length >= 0.7 * width &&
      next.trim() !== '' &&
      !line.endsWith(':') &&
      !STARTS_BLOCK.test(next)
    ) {
      soft.add(newline)
    }
    pos = newline + 1
  }
  return soft
}

/**
 * splitClauseNumbers + soft breaks for a slice that starts at `offset` in the
 * full text. Adds pieces of kind 'soft' (a single '\n' shown as a space).
 * Joining the pieces still gives back `text` exactly.
 */
export function splitDocText(text, { atLineStart = true, offset = 0, soft = null } = {}) {
  const pieces = splitClauseNumbers(text, atLineStart)
  if (!soft || soft.size === 0) return pieces
  const out = []
  let at = offset
  for (const piece of pieces) {
    if (piece.kind !== 'text') {
      out.push(piece)
      at += piece.text.length
      continue
    }
    let from = 0
    for (let i = piece.text.indexOf('\n'); i !== -1; i = piece.text.indexOf('\n', i + 1)) {
      if (!soft.has(at + i)) continue
      if (i > from) out.push({ kind: 'text', text: piece.text.slice(from, i) })
      out.push({ kind: 'soft', text: '\n' })
      from = i + 1
    }
    if (from < piece.text.length) out.push({ kind: 'text', text: piece.text.slice(from) })
    at += piece.text.length
  }
  return out
}

/**
 * The clause number ("7", "2.1") of the paragraph that contains `index`: the
 * nearest line at or above it that starts with a clause number, without
 * crossing a blank line. Returns null when the paragraph is unnumbered.
 */
export function clauseNumberAt(text, index) {
  const source = String(text ?? '')
  let lineStart = source.lastIndexOf('\n', Math.max(0, index - 1)) + 1
  if (index === 0) lineStart = 0
  for (;;) {
    const eol = source.indexOf('\n', lineStart)
    const line = source.slice(lineStart, eol === -1 ? source.length : eol)
    if (line.trim() === '') return null
    const match = CLAUSE_NUMBER.exec(line)
    if (match) return match[2].replace(/[.)]$/, '')
    if (lineStart === 0) return null
    lineStart = source.lastIndexOf('\n', lineStart - 2) + 1
  }
}
