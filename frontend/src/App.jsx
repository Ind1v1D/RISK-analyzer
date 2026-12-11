import { useEffect, useRef, useState } from 'react'
import Navbar from './components/Navbar.jsx'
import Hero from './components/Hero.jsx'
import Results from './components/Results.jsx'
import Disclaimer from './components/Disclaimer.jsx'
import Compare from './components/Compare.jsx'
import HowItWorksModal from './components/HowItWorksModal.jsx'
import SettingsModal from './components/SettingsModal.jsx'
import PrintReport from './components/PrintReport.jsx'
import AuthModal from './components/AuthModal.jsx'
import PricingModal from './components/PricingModal.jsx'
import AiConsentModal from './components/AiConsentModal.jsx'
import { analyzeContract, fetchAccount, fetchSample, signOut } from './api.js'
import { useI18n } from './i18n/I18nContext.jsx'
import { readAiConsent, saveAiConsent } from './lib/consent.js'
import { applyUsage, canUse, isQuotaError } from './lib/usage.js'

const EMPTY_INPUT = { mode: 'paste', text: '', file: null }

/**
 * App shell + screen flow:  landing (upload)  ->  loading  ->  results
 * Errors bounce back to the landing screen and display inside the hero card.
 */
export default function App() {
  const { t, lang } = useI18n()
  const [screen, setScreen] = useState(() => window.location.pathname === '/compare' ? 'compare' : 'landing') // 'landing' | 'loading' | 'results' | 'compare'
  const [result, setResult] = useState(null)
  const [docName, setDocName] = useState(null) // uploaded file name, null for pasted text / example
  // Input state lives here (not in InputCard) so it survives loading + errors.
  const [input, setInput] = useState(EMPTY_INPUT)
  // Stored as an object (not a string) so the message is translated at render
  // time and follows the language if it is changed while the error is visible.
  const [error, setError] = useState(null)
  const [showHowTo, setShowHowTo] = useState(false)
  const [showSettings, setShowSettings] = useState(false)
  // Account + plan state from GET /api/account (guests included); null until loaded.
  const [account, setAccount] = useState(null)
  const [authMode, setAuthMode] = useState(null) // null | 'signin' | 'signup'
  const [showPlans, setShowPlans] = useState(false)
  const [aiConsent, setAiConsent] = useState(() => readAiConsent())

  function handleAiConsent(choice) {
    setAiConsent(saveAiConsent(choice))
  }

  // Identifies the latest request; responses from older/cancelled ones are ignored.
  const pending = useRef({ id: 0, controller: null })

  const loading = screen === 'loading'

  // The popstate handler is registered once, so it reads the latest result via a ref.
  const resultRef = useRef(null)
  resultRef.current = result

  function refreshAccount(signal = null) {
    return fetchAccount(signal)
      .then(setAccount)
      .catch(() => {}) // not fatal: the app works without the account panel
  }

  useEffect(() => {
    const controller = new AbortController()
    refreshAccount(controller.signal)
    return () => controller.abort()
  }, [])

  useEffect(() => {
    const onPopState = () => {
      cancelPending()
      if (window.location.pathname === '/compare') setScreen('compare')
      else setScreen(resultRef.current ? 'results' : 'landing')
    }
    window.addEventListener('popstate', onPopState)
    return () => window.removeEventListener('popstate', onPopState)
  }, [])

  function openCompare() {
    cancelPending()
    window.history.pushState({}, '', '/compare')
    setScreen('compare')
    window.scrollTo({ top: 0 })
  }

  let errorText = ''
  if (error) {
    if (error.code === 'network') errorText = t('errors.network')
    else if (error.code === 'timeout') errorText = t('errors.timeout')
    else {
      errorText = error.message || t('errors.generic')
      if ((error.status === 429 || error.status === 503) && error.retryAfter) {
        errorText += ` ${t('errors.retryAfter', { count: error.retryAfter })}`
      }
    }
  }

  function cancelPending() {
    pending.current.controller?.abort()
    pending.current = { id: pending.current.id + 1, controller: null }
  }

  /** Runs `job(signal)`; shows the result unless this request was superseded or cancelled. */
  async function run(job, name) {
    cancelPending()
    const controller = new AbortController()
    const id = pending.current.id
    pending.current.controller = controller
    setError(null)
    setScreen('loading')
    try {
      const data = await job(controller.signal)
      if (pending.current.id !== id) return
      if (data?.usage) setAccount((a) => applyUsage(a, data.usage))
      setResult(data)
      setDocName(name)
      setScreen('results')
      window.scrollTo({ top: 0 })
    } catch (err) {
      if (pending.current.id !== id || err.code === 'aborted') return
      const quota = isQuotaError(err)
      if (quota && err.usage) setAccount((a) => applyUsage(a, err.usage))
      setError({ code: err.code, message: err.message, status: err.status, retryAfter: err.retryAfter, quota })
      setScreen('landing')
    }
  }

  function runAnalysis({ file = null, text = '' }) {
    return run((signal) => analyzeContract({ file, text, lang, signal }), file ? file.name : null)
  }

  function runExample() {
    if (loading) return
    return run(async (signal) => {
      const { text } = await fetchSample(lang, signal)
      return analyzeContract({ text, lang, signal })
    }, null)
  }

  /** Back to the landing screen; cancels any in-flight request. Input is kept. */
  function goHome() {
    cancelPending()
    if (window.location.pathname !== '/') window.history.pushState({}, '', '/')
    setResult(null)
    setError(null)
    setScreen('landing')
    window.scrollTo({ top: 0 })
  }

  // --- Accounts and plans (S4-05) ---
  function openSignIn() {
    setShowPlans(false)
    setAuthMode('signin')
  }

  /** New account state after sign-in/up or a plan change; a stale quota error no longer applies. */
  function updateAccount(next) {
    setAccount(next)
    setError((e) => (e?.quota ? null : e))
  }

  function handleSignOut() {
    signOut(lang)
      .then(setAccount)
      .catch(() => refreshAccount())
  }

  /** "Analyze another contract": same, but start with an empty input. */
  function startOver() {
    setInput(EMPTY_INPUT)
    goHome()
  }

  return (
    <>
      <div className="app">
        <Navbar
          loading={loading}
          onHome={goHome}
          onExample={runExample}
          onCompare={openCompare}
          onHowItWorks={() => setShowHowTo(true)}
          onSettings={() => setShowSettings(true)}
          account={account}
          onSignIn={openSignIn}
          onPlans={() => setShowPlans(true)}
          onSignOut={handleSignOut}
        />

        <main className="app__main">
          {screen === 'compare' ? (
            <Compare onHome={goHome} />
          ) : screen === 'results' && result ? (
            <Results result={result} onReset={startOver} account={account} onSeePlans={() => setShowPlans(true)} />
          ) : (
            <Hero
              loading={loading}
              error={errorText}
              quotaError={Boolean(error?.quota)}
              account={account}
              onSeePlans={() => setShowPlans(true)}
              onSignIn={openSignIn}
              input={input}
              onInputChange={setInput}
              onRun={runAnalysis}
              onExample={runExample}
              onCompare={openCompare}
              onHowItWorks={() => setShowHowTo(true)}
            />
          )}
        </main>

        <Disclaimer compare={screen === 'compare'} />

        {showHowTo && <HowItWorksModal onClose={() => setShowHowTo(false)} />}
        {showSettings && (
          <SettingsModal
            onClose={() => setShowSettings(false)}
            aiConsent={aiConsent}
            onAiConsentChange={handleAiConsent}
          />
        )}
        {aiConsent === null && <AiConsentModal onChoose={handleAiConsent} />}
        {authMode && (
          <AuthModal
            initialMode={authMode}
            onClose={() => setAuthMode(null)}
            onSuccess={(next) => {
              updateAccount(next)
              setAuthMode(null)
            }}
          />
        )}
        {showPlans && (
          <PricingModal
            account={account}
            onClose={() => setShowPlans(false)}
            onAccount={updateAccount}
            onSignIn={openSignIn}
          />
        )}
      </div>

      {/* Hidden on screen; the only thing visible when printing / saving as PDF. */}
      {/* Only when this analysis's plan includes the PDF report (Business). */}
      {screen === 'results' && result && canUse('pdf_report', result) && (
        <PrintReport result={result} docName={docName} />
      )}
    </>
  )
}
