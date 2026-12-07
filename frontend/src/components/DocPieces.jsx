import { splitDocText } from '../lib/clauseNumbers.js'

const CLASS = { num: 'clause-num', gap: 'clause-gap', soft: 'soft-break' }

/**
 * A slice of contract text, rendered character for character, with
 *   - clause numbers ("1.", "2.1") wrapped so CSS can hang them in the left
 *     margin of a .doc-text--numbered block, and
 *   - hard-wrap newlines (`soft`: absolute indexes from findSoftBreaks) wrapped
 *     so CSS shows them as spaces.
 * `offset` is where the slice starts in the full text; `atLineStart` whether
 * that position starts a line.
 */
export default function DocPieces({ text, atLineStart, offset = 0, soft = null }) {
  return splitDocText(text, { atLineStart, offset, soft }).map((piece, i) =>
    piece.kind === 'text' ? (
      piece.text
    ) : (
      <span key={i} className={CLASS[piece.kind]}>
        {piece.text}
      </span>
    ),
  )
}
