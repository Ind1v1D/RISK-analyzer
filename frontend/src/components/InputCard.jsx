import { useRef, useState } from 'react'
import { ArrowRight, ClipboardPaste, Paperclip, Upload, X } from 'lucide-react'
import { useI18n } from '../i18n/I18nContext.jsx'
import Icon from './Icon.jsx'

const ACCEPTED = ['.pdf', '.docx', '.txt', '.md']
const MAX_BYTES = 10 * 1024 * 1024 // matches the backend limit

/**
 * The bordered input field — the primary call to action on the landing page.
 * Two modes toggled by the buttons underneath:
 *   paste  -> textarea with placeholder text
 *   upload -> drag-and-drop zone + file picker
 * The accent submit button sits at the field's bottom-right corner.
 */
export default function InputCard({ input, onInputChange, onSubmit }) {
  const { t } = useI18n()
  // mode / text / file are owned by App so they survive loading and errors.
  const { mode, text, file } = input
  const update = (patch) => onInputChange({ ...input, ...patch })
  const setMode = (m) => update({ mode: m })
  const setText = (v) => update({ text: v })
  const setFile = (f) => update({ file: f })
  const [dragOver, setDragOver] = useState(false)
  const [localError, setLocalError] = useState('')
  const fileInput = useRef(null)

  const canSubmit =
    (mode === 'paste' && text.trim().length > 0) || (mode === 'upload' && file)

  function pickFile(candidate) {
    setLocalError('')
    if (!candidate) return
    const ext = `.${candidate.name.split('.').pop()}`.toLowerCase()
    if (!ACCEPTED.includes(ext)) {
      setLocalError(t('input.errUnsupported'))
      return
    }
    if (candidate.size > MAX_BYTES) {
      setLocalError(t('input.errTooLarge'))
      return
    }
    setFile(candidate)
  }

  function submit() {
    if (!canSubmit) return
    onSubmit(mode === 'upload' ? { file } : { text })
  }

  return (
    <div className="input-card">
      {mode === 'paste' ? (
        <textarea
          value={text}
          onChange={(e) => setText(e.target.value)}
          placeholder={t('input.placeholder')}
          spellCheck={false}
        />
      ) : (
        <div
          className={`dropzone${dragOver ? ' dropzone--over' : ''}`}
          onClick={() => fileInput.current?.click()}
          onDragOver={(e) => {
            e.preventDefault()
            setDragOver(true)
          }}
          onDragLeave={() => setDragOver(false)}
          onDrop={(e) => {
            e.preventDefault()
            setDragOver(false)
            pickFile(e.dataTransfer.files?.[0])
          }}
        >
          <input
            ref={fileInput}
            type="file"
            accept=".pdf,.docx,.txt,.md"
            hidden
            onChange={(e) => pickFile(e.target.files?.[0])}
          />
          {file ? (
            <span className="file-chip">
              <Icon as={Paperclip} />
              <span className="file-chip__name">{file.name}</span>
              <button
                className="file-chip__x"
                title={t('input.removeFile')}
                aria-label={t('input.removeFile')}
                onClick={(e) => {
                  e.stopPropagation()
                  setFile(null)
                }}
              >
                <Icon as={X} />
              </button>
            </span>
          ) : (
            <>
              <Icon as={Upload} size={20} />
              <strong>{t('input.dropTitle')}</strong>
              <span>{t('input.dropSub')}</span>
            </>
          )}
        </div>
      )}

      <div className="input-card__footer">
        <div className="input-card__chips">
          <button
            className={`chip${mode === 'upload' ? ' chip--active' : ''}`}
            onClick={() => setMode('upload')}
            aria-pressed={mode === 'upload'}
          >
            <Icon as={Paperclip} />
            {t('input.upload')}
          </button>
          <button
            className={`chip${mode === 'paste' ? ' chip--active' : ''}`}
            onClick={() => setMode('paste')}
            aria-pressed={mode === 'paste'}
          >
            <Icon as={ClipboardPaste} />
            {t('input.paste')}
          </button>
        </div>

        <button
          className="submit-btn"
          onClick={submit}
          disabled={!canSubmit}
          title={t('input.submit')}
          aria-label={t('input.submit')}
        >
          <Icon as={ArrowRight} size={20} />
        </button>
      </div>

      {localError && <p className="input-card__error">{localError}</p>}
    </div>
  )
}
