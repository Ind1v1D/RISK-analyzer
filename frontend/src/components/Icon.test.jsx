import { describe, expect, it } from 'vitest'
import { renderToStaticMarkup } from 'react-dom/server'
import { Paperclip } from 'lucide-react'
import Icon, { ICON_STROKE } from './Icon.jsx'

describe('Icon', () => {
  it('is decorative by default with the shared stroke width', () => {
    const html = renderToStaticMarkup(<Icon as={Paperclip} />)
    expect(html).toContain(`stroke-width="${ICON_STROKE}"`)
    expect(html).toContain('aria-hidden="true"')
    expect(html).toContain('width="16"')
    expect(html).toContain('class="lucide lucide-paperclip icon"')
  })

  it('only allows the 16 / 18 / 20 sizes', () => {
    expect(renderToStaticMarkup(<Icon as={Paperclip} size={20} />)).toContain('width="20"')
    expect(renderToStaticMarkup(<Icon as={Paperclip} size={32} />)).toContain('width="16"')
  })

  it('gets an accessible name when it stands alone', () => {
    const html = renderToStaticMarkup(<Icon as={Paperclip} label="Attach" />)
    expect(html).toContain('role="img"')
    expect(html).toContain('aria-label="Attach"')
    expect(html).not.toContain('aria-hidden')
  })
})
