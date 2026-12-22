import { useCallback, useEffect, useState } from 'react'
import { ArrowLeft, CheckCircle2, ExternalLink, Loader2, RefreshCw, ShieldCheck } from 'lucide-react'
import { useAuth } from '../context/AuthContext.jsx'
import { useLanguage } from '../context/LanguageContext.jsx'
import { getKycStatus, startKyc } from '../services/api.js'

export default function KycPage({ onBack }) {
  const { t, language } = useLanguage()
  const { user, signOut, refreshUser } = useAuth()
  const [status, setStatus] = useState(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [verificationUrl, setVerificationUrl] = useState('')

  const loadStatus = useCallback(async () => {
    try {
      const result = await getKycStatus('cookie-session')
      setStatus(result)
      if (result.verification_url) setVerificationUrl(result.verification_url)
      if (result.activated) await refreshUser()
      return result
    } catch (err) {
      setError(err.message || t('Could not load identity verification status.'))
      return null
    }
  }, [refreshUser, t])

  useEffect(() => {
    loadStatus()
    const timer = window.setInterval(loadStatus, 5000)
    return () => window.clearInterval(timer)
  }, [loadStatus])

  async function start() {
    setBusy(true)
    setError('')
    try {
      const result = await startKyc('cookie-session')
      setVerificationUrl(result.verification_url)
      setStatus({ configured: true, status: 'pending', activated: false, message: result.message, inquiry_id: result.inquiry_id })
      window.open(result.verification_url, '_blank', 'noopener,noreferrer')
    } catch (err) {
      setError(err.message || t('Could not start identity verification.'))
    } finally {
      setBusy(false)
    }
  }

  const displayStatus = status?.status || 'loading'
  const openUrl = status?.verification_url || verificationUrl
  const stateLabel = {
    loading: t('Checking…'),
    not_started: t('Not started'),
    pending: t('In progress'),
    approved: t('Approved'),
    declined: t('Declined'),
    failed: t('Failed'),
    expired: t('Expired'),
    manual_review: t('Manual review'),
  }[displayStatus] || displayStatus

  return <main className="auth-screen">
    <a className="auth-brand" href={window.location.origin}><span className="brand-mark">F</span><span>FINN</span></a>
    <section className="auth-content">
      <p className="auth-eyebrow">{t('IDENTITY VERIFICATION')}</p>
      <h1>{t('Verify your identity')}</h1>
      <p className="auth-subtitle">{t('FINN uses Persona to verify your identity. Persona holds your document and selfie data; FINN only stores the verification decision.')}</p>
      <div className="kyc-status-card">
        <ShieldCheck size={20}/>
        <div><span>{t('Status')}</span><b>{stateLabel}</b></div>
        {status?.configured === false && <small>{t('KYC provider is not configured yet.')}</small>}
      </div>
      {status?.message && <p className="auth-success" role="status">{status.message}</p>}
      {error && <p className="auth-error" role="alert">{error}</p>}

      {displayStatus === 'not_started' && <button className="auth-submit" type="button" onClick={start} disabled={busy || status?.configured === false}>
        {busy ? <Loader2 className="spin" size={16}/> : <ShieldCheck size={16}/>}
        <span>{busy ? t('Starting…') : t('Start identity verification')}</span>
      </button>}

      {displayStatus === 'pending' && <div className="verify-operation-actions">
        <a className="auth-submit verify-operation-link" href={openUrl || '#'} target="_blank" rel="noreferrer"
          aria-disabled={!openUrl}>
          <ExternalLink size={16}/><span>{t('Open verification')}</span>
        </a>
        <button className="auth-submit" type="button" onClick={loadStatus}><RefreshCw size={16}/><span>{t('Check status')}</span></button>
      </div>}

      {['declined', 'failed', 'expired', 'manual_review'].includes(displayStatus) && <button className="auth-submit" type="button" onClick={start} disabled={busy || status?.configured === false}>
        {busy ? <Loader2 className="spin" size={16}/> : <RefreshCw size={16}/>}
        <span>{t('Try again')}</span>
      </button>}

      {displayStatus === 'approved' && <div className="banking-feedback banking-success" role="status">
        <CheckCircle2 size={18}/><span><b>{t('Identity verified')}</b><small>{t('Refreshing FINN…')}</small></span>
      </div>}

      {onBack && <button className="auth-back" type="button" onClick={onBack}><ArrowLeft size={16}/><span>{t('Back')}</span></button>}
      <button className="auth-back" type="button" onClick={signOut}><ArrowLeft size={16}/><span>{t('Sign out')}</span></button>
    </section>
    <p className="auth-footer">{t('FINN · FINANCIAL CLARITY, WITH YOU IN CONTROL')}</p>
  </main>
}
