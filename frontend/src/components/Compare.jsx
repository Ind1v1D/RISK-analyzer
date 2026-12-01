import { useEffect, useRef, useState } from 'react'
import { ArrowLeft, GitCompare, Paperclip, X } from 'lucide-react'
import { compareContracts } from '../api.js'
import { useI18n } from '../i18n/I18nContext.jsx'
import CompareResult from './CompareResult.jsx'
import Icon from './Icon.jsx'
import '../styles/Compare.css'

function VersionInput({ label, value, onChange, file, onFile, placeholder }) {
  const { t } = useI18n()
  return (
    <section className="compare-input">
      <label className="compare-input__label">{label}</label>
      <textarea
        value={value}
        onChange={(event) => onChange(event.target.value)}
        placeholder={placeholder}
        disabled={Boolean(file)}
      />
      <div className="compare-input__file-row">
        <label className="compare-input__file-button">
          <Icon as={Paperclip} />
          {file ? file.name : t('compare.chooseFile')}
          <input
            type="file"
            accept=".pdf,.docx,.txt,.md"
            onChange={(event) => {
              onFile(event.target.files?.[0] || null)
              event.target.value = '' // allow re-selecting the same file later
            }}
          />
        </label>
        {file && (
          <button className="compare-input__clear" onClick={() => onFile(null)}>
            <Icon as={X} />
            {t('compare.clearFile')}
          </button>
        )}
      </div>
    </section>
  )
}

export default function Compare({ onHome }) {
  const { t, lang } = useI18n()
  const [versions, setVersions] = useState(['', ''])
  const [files, setFiles] = useState([null, null])
  const [result, setResult] = useState(null)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)
  const controllerRef = useRef(null)

  // Cancel any in-flight request when leaving the screen.
  useEffect(() => () => controllerRef.current?.abort(), [])
  const canCompare = (files[0] && files[1]) ||
    (!files[0] && !files[1] && versions[0].trim() && versions[1].trim())

  function updateVersion(index, value) {
    setVersions((current) => current.map((item, i) => i === index ? value : item))
    setFiles((current) => current.map((item, i) => i === index ? null : item))
  }

  function updateFile(index, file) {
    setFiles((current) => current.map((item, i) => i === index ? file : item))
    if (file) setVersions((current) => current.map((item, i) => i === index ? '' : item))
  }

  async function runCompare() {
    if (!canCompare || loading) return
    controllerRef.current?.abort()
    const controller = new AbortController()
    controllerRef.current = controller
    setLoading(true)
    setError('')
    setResult(null)
    try {
      const data = files[0] && files[1]
        ? await compareContracts({ files, lang, signal: controller.signal })
        : await compareContracts({ v1: versions[0], v2: versions[1], lang, signal: controller.signal })
      setResult(data)
      window.scrollTo({ top: 0 })
    } catch (err) {
      if (err.code === 'aborted') return
      let text
      if (err.code === 'network') text = t('errors.network')
      else if (err.code === 'timeout') text = t('errors.timeout')
      else {
        text = err.message || t('compare.failed')
        if ((err.status === 429 || err.status === 503) && err.retryAfter) {
          text += ` ${t('errors.retryAfter', { count: err.retryAfter })}`
        }
      }
      setError(text)
    } finally {
      if (controllerRef.current === controller) setLoading(false)
    }
  }

  function compareAgain() {
    controllerRef.current?.abort()
    setResult(null)
    setError('')
    setVersions(['', ''])
    setFiles([null, null])
    window.scrollTo({ top: 0 })
  }

  if (result) return <CompareResult result={result} onAgain={compareAgain} onBack={onHome} />

  return (
    <section className="compare-page">
      <header className="compare-page__heading">
        <div>
          <h1>{t('compare.title')}</h1>
          <p>{t('compare.subtitle')}</p>
        </div>
        <button className="btn-secondary" onClick={onHome}>
          <Icon as={ArrowLeft} />
          {t('compare.back')}
        </button>
      </header>

      <div className="compare-inputs">
        <VersionInput label={t('compare.version1')} value={versions[0]} file={files[0]}
          onChange={(value) => updateVersion(0, value)} onFile={(file) => updateFile(0, file)}
          placeholder={t('compare.placeholder1')} />
        <VersionInput label={t('compare.version2')} value={versions[1]} file={files[1]}
          onChange={(value) => updateVersion(1, value)} onFile={(file) => updateFile(1, file)}
          placeholder={t('compare.placeholder2')} />
      </div>
      <div className="compare-actions">
        <span className="compare-privacy">{t('compare.privacy')}</span>
        <button className="btn-primary" disabled={!canCompare || loading} onClick={runCompare}>
          <Icon as={GitCompare} />
          {loading ? t('compare.loading') : t('compare.run')}
        </button>
      </div>
      {error && <p className="compare-error" role="alert">{error}</p>}
    </section>
  )
}
