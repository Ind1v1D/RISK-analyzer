import { splitDocText } from '../lib/clauseNumbers.js'

const CLASS = { num: 'clause-num', gap: 'clause-gap' }

/**
 * A slice of contract text, rendered character for character, with
 *   - clause numbers ("1.", "2.1") wrapped so CSS can hang them in the left
 *     margin of a .doc-text--numbered block, and
 *   - hard-wrap newlines (`soft`: absolute indexes from findSoftBreaks) rendered
 *     as a plain space. A real space (not a newline hidden by CSS) so screen
 *     readers and copy/paste don't run the two words together. Offsets are
 *     unaffected: highlights are computed from the full text before rendering
 *     and both characters are one UTF-16 unit.
 * `offset` is where the slice starts in the full text; `atLineStart` whether
 * that position starts a line.
 */
export default function DocPieces({ text, atLineStart, offset = 0, soft = null }) {
  return splitDocText(text, { atLineStart, offset, soft }).map((piece, i) =>
    piece.kind === 'text' ? (
      piece.text
    ) : piece.kind === 'soft' ? (
      ' '
    ) : (
      <span key={i} className={CLASS[piece.kind]}>
        {piece.text}
      </span>
    ),
  )
}
