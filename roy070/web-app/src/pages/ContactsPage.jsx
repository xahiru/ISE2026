import { useCallback, useEffect, useState } from 'react'
import { Loader2, Pencil, Plus, ScanLine, Trash2, Users } from 'lucide-react'
import { useAuth } from '../context/AuthContext.jsx'
import { useLanguage } from '../context/LanguageContext.jsx'
import { deleteBeneficiary, getBeneficiaries, prepareBeneficiary, updateBeneficiary } from '../services/api.js'
import { parsePaymentPayload } from '../services/qr.js'
import QrScannerModal from '../components/QrScannerModal.jsx'

export default function ContactsPage({ onNotice }) {
  const { token, user } = useAuth()
  const { t } = useLanguage()
  const [beneficiaries, setBeneficiaries] = useState([])
  const [accountNumber, setAccountNumber] = useState('')
  const [nickname, setNickname] = useState('')
  const [addFormOpen, setAddFormOpen] = useState(false)
  const [loading, setLoading] = useState(true)
  const [preparing, setPreparing] = useState(false)
  const [workingId, setWorkingId] = useState('')
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const [renamingId, setRenamingId] = useState('')
  const [renameValue, setRenameValue] = useState('')
  const [scannerOpen, setScannerOpen] = useState(false)

  function handleScanResult(rawValue) {
    setScannerOpen(false)
    const parsed = parsePaymentPayload(rawValue)
    if (!parsed) {
      setError(t('This QR code is not a valid FINN payment code.'))
      return
    }
    setAccountNumber(parsed.accountNumber)
    setError('')
    setNotice(t('QR code scanned — account number filled.'))
  }

  const loadBeneficiaries = useCallback(async () => {
    setError('')
    try {
      const result = await getBeneficiaries(token)
      setBeneficiaries(result.items || [])
    } catch (loadError) {
      setError(loadError.message || t('Could not load beneficiaries.'))
    } finally {
      setLoading(false)
    }
  }, [token, t])

  useEffect(() => {
    loadBeneficiaries()
    const refresh = () => {
      if (document.visibilityState === 'visible') loadBeneficiaries()
    }
    window.addEventListener('focus', refresh)
    document.addEventListener('visibilitychange', refresh)
    return () => {
      window.removeEventListener('focus', refresh)
      document.removeEventListener('visibilitychange', refresh)
    }
  }, [loadBeneficiaries])

  function openAddForm() {
    setAccountNumber('')
    setNickname('')
    setError('')
    setNotice('')
    setAddFormOpen(true)
  }

  async function submitBeneficiary(event) {
    event.preventDefault()
    setPreparing(true)
    setError('')
    setNotice('')
    try {
      const normalizedNumber = accountNumber.trim().replace(/\s+/g, '')
      const normalizedNickname = nickname.trim()
      if (!normalizedNumber || !normalizedNickname) {
        throw new Error(t('Enter both the account number and a nickname.'))
      }
      const challenge = await prepareBeneficiary({
        destination_account_number: normalizedNumber,
        nickname: normalizedNickname,
      }, token)
      if (!challenge.challenge_id || !challenge.challenge_token || !challenge.target_id) {
        throw new Error(t('The server did not return a valid verification challenge.'))
      }
      const url = new URL('/verify-operation', window.location.origin)
      url.searchParams.set('type', 'beneficiary')
      url.searchParams.set('target_id', challenge.target_id)
      url.searchParams.set('challenge_id', challenge.challenge_id)
      url.searchParams.set('challenge_token', challenge.challenge_token)
      url.searchParams.set('destination_account_number', normalizedNumber)
      url.searchParams.set('nickname', normalizedNickname)
      url.searchParams.set('email', user?.email || '')
      url.searchParams.set('return_url', window.location.origin)
      setAddFormOpen(false)
      setPreparing(false)
      window.location.assign(url.toString())
    } catch (submitError) {
      setError(submitError.message || t('Could not prepare this beneficiary.'))
      setPreparing(false)
    }
  }

  async function removeBeneficiary(beneficiary) {
    if (!window.confirm(t('Remove this beneficiary?'))) return
    setWorkingId(beneficiary.id)
    setError('')
    setNotice('')
    try {
      await deleteBeneficiary(beneficiary.id, token)
      setBeneficiaries((current) => current.filter((item) => item.id !== beneficiary.id))
      setNotice(t('Beneficiary removed.'))
    } catch (removeError) {
      setError(removeError.message || t('Could not remove this beneficiary.'))
    } finally {
      setWorkingId('')
    }
  }

  function startRename(beneficiary) {
    setRenamingId(beneficiary.id)
    setRenameValue(beneficiary.nickname || '')
    setError('')
    setNotice('')
  }

  async function saveRename(beneficiary) {
    const nickname = renameValue.trim()
    if (!nickname) {
      setError(t('Enter a nickname.'))
      return
    }
    setWorkingId(beneficiary.id)
    setError('')
    setNotice('')
    try {
      const updated = await updateBeneficiary(beneficiary.id, { nickname }, token)
      setBeneficiaries((current) => current.map((item) => item.id === beneficiary.id ? { ...item, ...updated } : item))
      setRenamingId('')
      setNotice(t('Beneficiary renamed.'))
      if (onNotice) onNotice(t('Beneficiary renamed.'))
    } catch (renameError) {
      setError(renameError.message || t('Could not rename this beneficiary.'))
    } finally {
      setWorkingId('')
    }
  }

  return <>
    <section className="welcome contacts-welcome">
      <div><h1>{t('Beneficiaries')}<span className="orange">.</span></h1>
        <p className="subhead">{t('Save FINN accounts as verified recipients for internal transfers.')}</p></div>
    </section>
    <section className="contacts-page">
      <button className="contact-search-button add-recipient-toggle" type="button" onClick={openAddForm}>
        <Plus size={16}/><span>{t('Add beneficiary')}</span>
      </button>

      {addFormOpen && <div className="recipient-modal-backdrop" onMouseDown={(event) => {
        if (event.target === event.currentTarget && !preparing) setAddFormOpen(false)
      }}>
        <section className="recipient-modal" role="dialog" aria-modal="true" aria-labelledby="beneficiary-modal-title">
          <div className="recipient-modal-heading">
            <h2 id="beneficiary-modal-title">{t('Add beneficiary')}</h2>
            <button type="button" className="recipient-modal-close" onClick={() => setAddFormOpen(false)}
              aria-label={t('Close')} disabled={preparing}>×</button>
          </div>
          <form className="recipient-modal-form" onSubmit={submitBeneficiary}>
            <label className="recipient-id-label" htmlFor="beneficiary-account-number">{t('Destination FINN account number')}</label>
            <div className="recipient-id-row">
              <input id="beneficiary-account-number" className="recipient-id-input" value={accountNumber}
                onChange={(event) => setAccountNumber(event.target.value)} placeholder={t('Enter full account number')}
                required minLength={6} maxLength={24} autoComplete="off" autoCapitalize="none" autoCorrect="off"
                spellCheck="false" disabled={preparing}/>
              <button type="button" className="qr-inline-button" onClick={() => { setError(''); setScannerOpen(true) }}
                disabled={preparing}>
                <ScanLine size={16}/><span>{t('Scan QR')}</span>
              </button>
            </div>
            <label className="recipient-id-label" htmlFor="beneficiary-nickname">{t('Recipient nickname')}</label>
            <input id="beneficiary-nickname" className="recipient-id-input" value={nickname}
              onChange={(event) => setNickname(event.target.value)} placeholder={t('For example, Family or Rent')}
              required minLength={1} maxLength={80} disabled={preparing}/>
            <p className="recipient-modal-hint">{t('FINN will send a Firebase email link to verify this change. The destination must belong to another active FINN customer.')}</p>
            {error && <p className="contacts-feedback contacts-error" role="alert">{error}</p>}
            <button className="contact-add-button recipient-modal-primary" type="submit" disabled={preparing}>
              {preparing ? <Loader2 className="spin" size={16}/> : <Plus size={16}/>}
              <span>{preparing ? t('Preparing verification…') : t('Continue')}</span>
            </button>
            <button className="recipient-modal-secondary recipient-modal-cancel" type="button"
              onClick={() => setAddFormOpen(false)} disabled={preparing}>{t('Cancel')}</button>
          </form>
        </section>
      </div>}

      {error && !addFormOpen && <p className="contacts-feedback contacts-error" role="alert">{error}</p>}
      {notice && <p className="contacts-feedback" role="status">{notice}</p>}

      <section className="contacts-card">
        <div className="section-heading">
          <div><p className="eyebrow">{t('SAVED RECIPIENTS')}</p><h2>{t('Your beneficiaries')}</h2></div>
          <span className="billflow-count">{beneficiaries.length}</span>
        </div>
        {loading ? <div className="contacts-empty-inline"><Loader2 className="spin" size={18}/><span>{t('Loading beneficiaries…')}</span></div>
          : beneficiaries.length ? <div className="saved-contact-list">{beneficiaries.map((beneficiary) => <article className="saved-contact-row" key={beneficiary.id}>
            <span className="saved-contact-avatar">{(beneficiary.nickname || 'B').slice(0, 1).toUpperCase()}</span>
            <div className="saved-contact-copy">
              {renamingId === beneficiary.id ? (
                <input className="contact-rename-input" value={renameValue} maxLength={80} autoFocus
                  onChange={(event) => setRenameValue(event.target.value)}
                  onKeyDown={(event) => { if (event.key === 'Enter') saveRename(beneficiary); if (event.key === 'Escape') setRenamingId('') }} />
              ) : <b>{beneficiary.nickname}</b>}
              <small>{t('FINN account')} {beneficiary.account_number}</small>
            </div>
            {renamingId === beneficiary.id ? (
              <button className="contact-remove-button" type="button" disabled={workingId === beneficiary.id}
                onClick={() => saveRename(beneficiary)} aria-label={t('Save nickname')} title={t('Save nickname')}>
                {workingId === beneficiary.id ? <Loader2 className="spin" size={16}/> : <Pencil size={16}/>}
              </button>
            ) : (
              <button className="contact-remove-button" type="button" disabled={workingId === beneficiary.id}
                onClick={() => startRename(beneficiary)} aria-label={t('Rename beneficiary')} title={t('Rename beneficiary')}>
                <Pencil size={16}/>
              </button>
            )}
            <button className="contact-remove-button" type="button" disabled={workingId === beneficiary.id || renamingId === beneficiary.id}
              onClick={() => removeBeneficiary(beneficiary)} aria-label={t('Remove beneficiary')}>
              <Trash2 size={16}/>
            </button>
          </article>)}</div>
          : <div className="contacts-empty-inline"><Users size={18}/><span>{t('No beneficiaries yet. Add another active FINN account to get started.')}</span></div>}
      </section>
      <p className="contacts-transfer-note">{t('Adding a beneficiary requires email confirmation. Transfers remain internal to the FINN academic prototype.')}</p>
    </section>
    {scannerOpen && <QrScannerModal onClose={() => setScannerOpen(false)} onResult={handleScanResult} />}
  </>
}
