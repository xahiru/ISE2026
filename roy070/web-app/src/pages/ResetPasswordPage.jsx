import { useState } from 'react'
import { ArrowLeft, CheckCircle2, Eye, EyeOff, KeyRound } from 'lucide-react'
import { useLanguage } from '../context/LanguageContext.jsx'
import { clearFirebaseSession, finishEmailLink, isEmailSignInLink } from '../firebase.js'
import { completePasswordRecovery } from '../services/api.js'

function readLinkParams() {
  const params = new URLSearchParams(window.location.search)
  const nestedContinue = params.get('continueUrl')
  if (nestedContinue) {
    try {
      const nested = new URL(nestedContinue).searchParams
      for (const [key, value] of nested) {
        if (!params.get(key)) params.set(key, value)
      }
    } catch {
      // Ignore malformed nested continueUrl; top-level params are still parsed.
    }
  }
  return params
}

export default function ResetPasswordPage() {
  const { t } = useLanguage()
  const params = readLinkParams()
  const challengeId = params.get('challenge_id') || ''
  const challengeToken = params.get('challenge_token') || ''
  const [email, setEmail] = useState(params.get('email') || sessionStorage.getItem('finn_recovery_email') || '')
  const [newPassword, setNewPassword] = useState('')
  const [confirmPassword, setConfirmPassword] = useState('')
  const [showPassword, setShowPassword] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [done, setDone] = useState(false)

  async function submit(event) {
    event.preventDefault()
    setError('')
    if (!challengeId || !challengeToken) {
      setError(t('This recovery link is incomplete. Request a new link from the sign-in page.'))
      return
    }
    if (!email.trim()) {
      setError(t('Enter the email address that received the recovery link.'))
      return
    }
    if (newPassword !== confirmPassword) {
      setError(t('The new passwords do not match.'))
      return
    }
    if (newPassword.length < 10 || !/[A-Za-z]/.test(newPassword) || !/[0-9]/.test(newPassword)) {
      setError(t('Use at least 10 characters and include a letter and a number.'))
      return
    }
    setBusy(true)
    try {
      if (!isEmailSignInLink()) {
        throw new Error(t('Open the recovery link from your email to continue.'))
      }
      const credential = await finishEmailLink(email.trim().toLowerCase(), window.location.href)
      const idToken = await credential.user.getIdToken(true)
      await completePasswordRecovery({
        challenge_id: challengeId,
        challenge_token: challengeToken,
        firebase_id_token: idToken,
        new_password: newPassword,
      })
      await clearFirebaseSession()
      sessionStorage.removeItem('finn_recovery_email')
      setNewPassword('')
      setConfirmPassword('')
      setDone(true)
    } catch (err) {
      setError(err.message || t('Could not update your password. Request a new recovery link.'))
    } finally {
      setBusy(false)
    }
  }

  return (
    <main className="auth-screen">
      <a className="auth-brand" href="/"><span className="brand-mark">F</span><span>FINN</span></a>
      <section className="auth-content">
        <a className="auth-back" href="/"><ArrowLeft size={16}/><span>{t('Back')}</span></a>
        <p className="auth-eyebrow">{t('SECURE RECOVERY')}</p>
        <h1>{done ? t('Password updated') : t('Set a new password')}</h1>
        {done ? (
          <>
            <p className="auth-subtitle">{t('Your password has been changed. All existing sessions were signed out.')}</p>
            <p className="auth-success" role="status"><CheckCircle2 size={16}/> {t('You can now sign in with your new password.')}</p>
            <a className="auth-submit" href="/">{t('Return to sign in')}</a>
          </>
        ) : (
          <>
            <p className="auth-subtitle">{t('This recovery link was verified by Firebase. Enter a new password for your FINN account.')}</p>
            {!challengeId || !challengeToken ? (
              <p className="auth-error" role="alert">{t('This recovery link is incomplete. Request a new link from the sign-in page.')}</p>
            ) : (
              <form className="auth-form" onSubmit={submit}>
                <label>{t('Email')}<input type="email" value={email} onChange={(event) => setEmail(event.target.value)} required autoComplete="email" /></label>
                <label>{t('New password')}
                  <span className="password-wrap">
                    <input type={showPassword ? 'text' : 'password'} value={newPassword} onChange={(event) => setNewPassword(event.target.value)} required minLength={10} maxLength={72} autoComplete="new-password" placeholder={t('At least 10 characters')} />
                    <button type="button" aria-label={t(showPassword ? 'Hide password' : 'Show password')} onClick={() => setShowPassword(!showPassword)}>{showPassword ? <EyeOff size={17}/> : <Eye size={17}/>}</button>
                  </span>
                  <small>{t('Use at least 10 characters and include a letter and a number.')}</small>
                </label>
                <label>{t('Confirm new password')}<input type={showPassword ? 'text' : 'password'} value={confirmPassword} onChange={(event) => setConfirmPassword(event.target.value)} required minLength={10} maxLength={72} autoComplete="new-password" /></label>
                {error && <p className="auth-error" role="alert">{error}</p>}
                <button className="auth-submit" type="submit" disabled={busy}><KeyRound size={16}/><span>{busy ? t('Updating password…') : t('Set new password')}</span></button>
              </form>
            )}
            {error && (!challengeId || !challengeToken) && <p className="auth-error" role="alert">{error}</p>}
          </>
        )}
      </section>
      <p className="auth-footer">{t('FINN · FINANCIAL CLARITY, WITH YOU IN CONTROL')}</p>
    </main>
  )
}
