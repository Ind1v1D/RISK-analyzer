/**
 * The one icon wrapper for the app (lucide-react). It fixes the stroke width
 * and limits sizes to 16 / 18 / 20 px so icons can't drift apart.
 *
 *   <Icon as={Paperclip} />                 decorative, next to text (aria-hidden)
 *   <Icon as={X} size={18} label="Close" />  meaningful on its own (role="img")
 *
 * Icon-only buttons should put the aria-label on the <button> and leave the
 * icon decorative.
 */
export const ICON_STROKE = 1.75
const SIZES = [16, 18, 20]

export default function Icon({ as: Glyph, size = 16, label, className = '' }) {
  const px = SIZES.includes(size) ? size : 16
  const a11y = label ? { role: 'img', 'aria-label': label } : { 'aria-hidden': true }
  return (
    <Glyph
      {...a11y}
      size={px}
      strokeWidth={ICON_STROKE}
      focusable="false"
      className={className ? `icon ${className}` : 'icon'}
    />
  )
}
