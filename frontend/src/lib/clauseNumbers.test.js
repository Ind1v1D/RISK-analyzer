import { describe, expect, it } from 'vitest'
import { clauseNumberAt, findSoftBreaks, isLineStart, splitClauseNumbers, splitDocText } from './clauseNumbers.js'

const join = (pieces) => pieces.map((p) => p.text).join('')
const nums = (pieces) => pieces.filter((p) => p.kind === 'num').map((p) => p.text)

describe('splitClauseNumbers', () => {
  const doc = 'AGREEMENT\n\n1. SERVICES. Design work.\n2.1 Payment is due\nwithin 30 days.\n3) Term.\n  4.2. Indented.'

  it('finds numbers at the start of lines', () => {
    expect(nums(splitClauseNumbers(doc))).toEqual(['1.', '2.1', '3)', '4.2.'])
  })

  it('never changes the text', () => {
    for (const text of [doc, '', 'no numbers', '1. a\n\n\n2. b\n', '😀 1. x\n1. 😀', 'Ünïcode\r\n1. İ']) {
      expect(join(splitClauseNumbers(text))).toBe(text)
      expect(join(splitClauseNumbers(text, false))).toBe(text)
    }
  })

  it('keeps the surrounding whitespace as gap pieces', () => {
    expect(splitClauseNumbers('  7. Fees')).toEqual([
      { kind: 'gap', text: '  ' },
      { kind: 'num', text: '7.' },
      { kind: 'gap', text: ' ' },
      { kind: 'text', text: 'Fees' },
    ])
  })

  it('ignores numbers that are not clause numbers', () => {
    expect(nums(splitClauseNumbers('within ninety (90) days 1. x'))).toEqual([])
    expect(nums(splitClauseNumbers('2024 was a year\n1.5 million dollars\n30 days'))).toEqual([])
    expect(nums(splitClauseNumbers('1.\n'))).toEqual([]) // nothing after the number
  })

  it('handles Cyrillic clause headings', () => {
    expect(nums(splitClauseNumbers('1.1. Предмет договора\n2.3 Оплата'))).toEqual(['1.1.', '2.3'])
  })

  it('only looks at the first line when the slice starts mid-line', () => {
    expect(nums(splitClauseNumbers('1. not a start\n2. start', false))).toEqual(['2.'])
  })
})

describe('isLineStart', () => {
  it('is true at 0 and after a newline only', () => {
    expect(isLineStart('ab\ncd', 0)).toBe(true)
    expect(isLineStart('ab\ncd', 3)).toBe(true)
    expect(isLineStart('ab\ncd', 1)).toBe(false)
  })
})

describe('findSoftBreaks', () => {
  const wrapped = [
    'AGREEMENT',
    '',
    '1. SERVICES. Contractor will design and develop the Client website, including',
    'up to eight pages, source files, and basic search-engine optimization setup,',
    'in accordance with the schedule agreed by the parties.',
    '',
    '2. TERM. This Agreement begins on the effective date and continues until the',
    'services are completed. Client may end it at any time, for any reason at all.',
    '- first bullet that is quite long, long enough to reach the wrap width here',
    '- second bullet',
    'Signed:',
    'Client',
  ].join('\n')
  const softLines = (text) => [...findSoftBreaks(text)].map((i) => text.slice(text.lastIndexOf('\n', i - 1) + 1, i))

  it('softens wrap points inside paragraphs only', () => {
    expect(softLines(wrapped)).toEqual([
      '1. SERVICES. Contractor will design and develop the Client website, including',
      'up to eight pages, source files, and basic search-engine optimization setup,',
      '2. TERM. This Agreement begins on the effective date and continues until the',
    ])
  })

  it('leaves text that is not hard-wrapped alone', () => {
    const paragraphs = ['A'.repeat(300), 'B'.repeat(280), 'C'.repeat(310), 'D'.repeat(200)].join('\n')
    expect(findSoftBreaks(paragraphs).size).toBe(0)
    expect(findSoftBreaks('one\ntwo').size).toBe(0)
  })
})

describe('splitDocText', () => {
  it('marks soft breaks and still never changes the text', () => {
    const text = '1. Long line of the clause that wraps\nhere and continues.\n\n2. Next'
    const soft = new Set([text.indexOf('\n')])
    const pieces = splitDocText(text, { soft })
    expect(pieces.map((p) => p.text).join('')).toBe(text)
    expect(pieces.filter((p) => p.kind === 'soft')).toHaveLength(1)
    expect(pieces.filter((p) => p.kind === 'num').map((p) => p.text)).toEqual(['1.', '2.'])
  })

  it('uses offsets relative to the full text', () => {
    const full = 'abc\ndef\nghi'
    const soft = new Set([7])
    const slice = full.slice(4) // 'def\nghi', starts at 4
    const pieces = splitDocText(slice, { atLineStart: true, offset: 4, soft })
    expect(pieces).toEqual([
      { kind: 'text', text: 'def' },
      { kind: 'soft', text: '\n' },
      { kind: 'text', text: 'ghi' },
    ])
  })
})

describe('clauseNumberAt', () => {
  const text = 'TITLE\n\n7. FEES. Client pays\nwithin ninety days.\n\nUnnumbered paragraph here.\n\n2.1 The Term starts'
  it('finds the number of the paragraph that holds the position', () => {
    expect(clauseNumberAt(text, text.indexOf('ninety'))).toBe('7')
    expect(clauseNumberAt(text, text.indexOf('Client'))).toBe('7')
    expect(clauseNumberAt(text, text.indexOf('Term'))).toBe('2.1')
  })
  it('does not cross a blank line', () => {
    expect(clauseNumberAt(text, text.indexOf('Unnumbered'))).toBeNull()
    expect(clauseNumberAt(text, 0)).toBeNull()
  })
})
