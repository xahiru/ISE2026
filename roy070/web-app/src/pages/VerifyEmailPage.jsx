import { useEffect, useState } from 'react'
import { ArrowLeft } from 'lucide-react'
import { useLanguage } from '../context/LanguageContext.jsx'
import { clearFirebaseSession, finishEmailLink, isEmailSignInLink, sendEmailLink } from '../firebase.js'
import { verifyEmail } from '../services/api.js'

export default function VerifyEmailPage({ onDone }) {
  const { t } = useLanguage()
  const [email, setEmail] = useState(
    new URLSearchParams(window.location.search).get('email') ||
      sessionStorage.getItem('finn_email_for_link') ||
      '',
  )
  const [message, setMessage] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const [needsEmail, setNeedsEmail] = useState(false)
  const emailLink = isEmailSignInLink()

  useEffect(() => {
    if (emailLink && !email) setNeedsEmail(true)
  }, [emailLink, email])

  async function requestLink(event) {
    event.preventDefault()
    setBusy(true)
    setError('')
    setMessage('')
    try {
      const normalizedEmail = email.trim().toLowerCase()
      if (!normalizedEmail) throw new Error(t('Enter the email address used for registration.'))
      await sendEmailLink(normalizedEmail, `${window.location.origin}/verify-email`)
      sessionStorage.setItem('finn_email_for_link', normalizedEmail)
      setMessage(t('A Firebase sign-in link has been sent. Open it from your email, then complete verification on this page.'))
    } catch (err) {
      setError(err.message || t('Could not send a verification link.'))
    } finally {
      setBusy(false)
    }
  }

  async function complete(event) {
    event.preventDefault()
    setBusy(true)
    setError('')
    setMessage('')
    try {
      if (!emailLink) throw new Error(t('This is not a valid FINN email sign-in link. Request a new link.'))
      const result = await finishEmailLink(email.trim(), window.location.href)
      const idToken = await result.user.getIdToken(true)
      const user = await verifyEmail(idToken)
      await clearFirebaseSession()
      sessionStorage.removeItem('finn_email_for_link')
      setNeedsEmail(false)
      setMessage(
        t('Email verified for {{email}}. Status: {{status}}. An administrator must approve the account before you can sign in.')
          .replace('{{email}}', user.email)
          .replace('{{status}}', user.status),
      )
    } catch (err) {
      setError(err.message || t('Email verification failed.'))
    } finally {
      setBusy(false)
    }
  }

  return (
    <main className="auth-screen">
      <a className="auth-brand" href={window.location.origin}><span className="brand-mark">F</span><span>FINN</span></a>
      <section className="auth-content">
        <button className="auth-back" type="button" onClick={onDone}><ArrowLeft size={16}/><span>{t('Back')}</span></button>
        <p className="auth-eyebrow">{t('VERIFY OWNERSHIP')}</p>
        <h1>{t('Verify your email')}</h1>
        <p className="auth-subtitle">{t('Complete the Firebase email-link sign-in to prove ownership of your email address.')}</p>
        {message && <p className="auth-success" role="status">{message}</p>}
        {error && <p className="auth-error" role="alert">{error}</p>}
        {!emailLink ? (
          <form className="auth-form" onSubmit={requestLink}>
            <label>{t('Email address used for registration')}
              <input type="email" value={email} onChange={(event) => setEmail(event.target.value)} required autoComplete="email" />
            </label>
            <button className="auth-submit" type="submit" disabled={busy}>{busy ? t('Sending link…') : t('Send or resend email link')}</button>
          </form>
        ) : (
          <form className="auth-form" onSubmit={complete}>
            <label>{t('Email address used for registration')}
              <input type="email" value={email} onChange={(event) => setEmail(event.target.value)} required autoComplete="email" />
            </label>
            {needsEmail && <p className="auth-hint">{t('Enter the email address that received this link.')}</p>}
            <button className="auth-submit" type="submit" disabled={busy}>{busy ? t('Verifying…') : t('Complete verification')}</button>
          </form>
        )}
        <p className="auth-switch"><button type="button" onClick={onDone}>{t('Return to FINN')}</button></p>
      </section>
      <p className="auth-footer">{t('FINN · FINANCIAL CLARITY, WITH YOU IN CONTROL')}</p>
    </main>
  )
}
