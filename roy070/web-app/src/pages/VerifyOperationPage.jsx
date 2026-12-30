import { useEffect, useState } from 'react'
import { ArrowLeft, ShieldCheck } from 'lucide-react'
import { useLanguage } from '../context/LanguageContext.jsx'
import { clearFirebaseSession, finishEmailLink, isEmailSignInLink, sendEmailLink } from '../firebase.js'
import { completeOperationVerification } from '../services/api.js'

function sameOriginUrl(value, fallback) {
  try {
    const requested = new URL(value)
    const allowed = new URL(fallback)
    return requested.origin === allowed.origin ? requested.href : fallback
  } catch {
    return fallback
  }
}

export default function VerifyOperationPage({ onDone }) {
  const { t } = useLanguage()
  const params = new URLSearchParams(window.location.search)
  const type = params.get('type')
  const transferId = params.get('transfer_id')
  const challengeId = params.get('challenge_id')
  const targetId = params.get('target_id')
  const challengeToken = params.get('challenge_token')
  const destinationNumber = params.get('destination_account_number')
  const nickname = params.get('nickname')
  const origin = window.location.origin
  const returnUrl = sameOriginUrl(params.get('return_url') || origin, origin)

  const [email, setEmail] = useState(params.get('email') || sessionStorage.getItem('finn_email_for_link') || '')
  const [message, setMessage] = useState(t('Send a secure email link to confirm this banking operation.'))
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const [needsEmail, setNeedsEmail] = useState(false)
  const [linkSent, setLinkSent] = useState(false)
  const emailLink = isEmailSignInLink()
  const operationFlow = Boolean(type && challengeId && challengeToken && email)

  useEffect(() => {
    if (!operationFlow || emailLink) return
    if (sessionStorage.getItem(`finn_operation_link_${challengeId}`) === 'sent') {
      setLinkSent(true)
      setMessage(t('A confirmation link was already sent. Open that email, or resend the link below.'))
    }
  }, [operationFlow, emailLink, challengeId, t])

  async function sendLink() {
    if (!email.trim()) {
      setNeedsEmail(true)
      setError(t('Enter the email address registered with FINN.'))
      return
    }
    if (!operationFlow) {
      setError(t('The operation verification details are incomplete. Restart the operation in FINN.'))
      return
    }
    setBusy(true)
    setError('')
    try {
      await sendEmailLink(email.trim(), window.location.href)
      sessionStorage.setItem(`finn_operation_link_${challengeId}`, 'sent')
      sessionStorage.setItem('finn_email_for_link', email.trim())
      setLinkSent(true)
      setMessage(t('A secure confirmation link was sent. Open it, then return to this page.'))
    } catch (err) {
      setError(err.message || t('Could not send the Firebase email link.'))
    } finally {
      setBusy(false)
    }
  }

  async function complete(event) {
    event.preventDefault()
    setBusy(true)
    setError('')
    try {
      if (!emailLink) throw new Error(t('Invalid or expired Firebase email link.'))
      if (!challengeId || !challengeToken) throw new Error(t('The operation challenge is missing. Restart the operation in FINN.'))
      const credential = await finishEmailLink(email.trim(), window.location.href)
      const firebaseIdToken = await credential.user.getIdToken(true)
      const body = { challenge_id: challengeId, challenge_token: challengeToken, firebase_id_token: firebaseIdToken }
      let result
      if (type === 'transfer' && transferId) {
        result = await completeOperationVerification({
          ...body, operation_type: 'transfer', target_id: transferId,
        })
        setMessage(
          t('Transfer {{reference}} completed. Amount: {{amount}} {{currency}}.')
            .replace('{{reference}}', result.reference)
            .replace('{{amount}}', result.amount)
            .replace('{{currency}}', result.currency),
        )
      } else if (type === 'beneficiary' && destinationNumber && nickname && targetId) {
        result = await completeOperationVerification({
          ...body,
          operation_type: 'beneficiary_add',
          target_id: targetId,
          destination_account_number: destinationNumber,
          nickname,
        })
        setMessage(t('Beneficiary {{nickname}} verified and added.').replace('{{nickname}}', result.nickname || nickname))
      } else {
        throw new Error(t('The operation type or details are invalid.'))
      }
      await clearFirebaseSession()
      sessionStorage.removeItem('finn_email_for_link')
      sessionStorage.removeItem(`finn_operation_link_${challengeId}`)
      setLinkSent(false)
    } catch (err) {
      setError(err.message || t('Operation verification failed.'))
    } finally {
      setBusy(false)
    }
  }

  return (
    <main className="auth-screen">
      <a className="auth-brand" href={returnUrl}><span className="brand-mark">F</span><span>FINN</span></a>
      <section className="auth-content">
        <button className="auth-back" type="button" onClick={onDone}><ArrowLeft size={16}/><span>{t('Back')}</span></button>
        <p className="auth-eyebrow">{t('SECURE CONFIRMATION')}</p>
        <h1>{t('Confirm banking operation')}</h1>
        <p className="auth-subtitle">{t('Firebase verifies your email ownership. FINN then checks the single-use operation challenge on the server.')}</p>
        {message && <p className="auth-success" role="status">{message}</p>}
        {error && <p className="auth-error" role="alert">{error}</p>}
        {emailLink ? (
          <form className="auth-form" onSubmit={complete}>
            <label>{t('Email address')}
              <input type="email" value={email} onChange={(event) => setEmail(event.target.value)} required autoComplete="email" />
            </label>
            {needsEmail && <p className="auth-hint">{t('Enter the email address that received this link.')}</p>}
            <button className="auth-submit" type="submit" disabled={busy}>{busy ? t('Confirming…') : t('Verify and confirm')}</button>
          </form>
        ) : operationFlow ? (
          <div className="verify-operation-actions">
            <label className="verify-operation-email">{t('Email address')}
              <input type="email" value={email} onChange={(event) => setEmail(event.target.value)} required autoComplete="email" />
            </label>
            <button className="auth-submit" type="button" disabled={busy} onClick={sendLink}>
              <ShieldCheck size={16}/><span>{busy ? t('Sending…') : linkSent ? t('Resend email link') : t('Send email link')}</span>
            </button>
          </div>
        ) : (
          <p className="auth-error">{t('This verification link is incomplete. Return to FINN and restart the operation.')}</p>
        )}
        <p className="auth-switch"><button type="button" onClick={onDone}>{t('Return to FINN')}</button></p>
      </section>
      <p className="auth-footer">{t('FINN · FINANCIAL CLARITY, WITH YOU IN CONTROL')}</p>
    </main>
  )
}
