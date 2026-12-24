import { useEffect, useState } from 'react'
import { Check, Copy, Loader2, QrCode } from 'lucide-react'
import { useLanguage } from '../context/LanguageContext.jsx'
import { getAccountPaymentQr } from '../services/api.js'
import { generateQrDataUrl } from '../services/qr.js'

export default function MyQrModal({ accounts, token, initialAccountId, onClose }) {
  const { t } = useLanguage()
  const [selectedId, setSelectedId] = useState(initialAccountId || accounts[0]?.id || '')
  const [payload, setPayload] = useState(null)
  const [qrDataUrl, setQrDataUrl] = useState('')
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [copied, setCopied] = useState(false)

  useEffect(() => {
    let cancelled = false
    if (!selectedId) {
      setLoading(false)
      return undefined
    }
    setLoading(true)
    setError('')
    setQrDataUrl('')
    getAccountPaymentQr(selectedId, token)
      .then(async (result) => {
        const url = await generateQrDataUrl(result.payload)
        if (cancelled) return
        setPayload(result)
        setQrDataUrl(url)
      })
      .catch((err) => {
        if (!cancelled) setError(err.message || t('Could not generate the payment QR code.'))
      })
      .finally(() => {
        if (!cancelled) setLoading(false)
      })
    return () => { cancelled = true }
  }, [selectedId, token])

  async function copyAccountNumber() {
    if (!payload?.account_number) return
    try {
      await navigator.clipboard.writeText(payload.account_number)
      setCopied(true)
      window.setTimeout(() => setCopied(false), 1600)
    } catch {
      setError(t('Could not copy automatically. Select the number and copy it manually.'))
    }
  }

  return <div className="recipient-modal-backdrop" onMouseDown={(event) => {
    if (event.target === event.currentTarget) onClose()
  }}>
    <section className="recipient-modal qr-modal" role="dialog" aria-modal="true" aria-labelledby="my-qr-title">
      <div className="recipient-modal-heading">
        <h2 id="my-qr-title">{t('My QR code')}</h2>
        <button type="button" className="recipient-modal-close" onClick={onClose} aria-label={t('Close')}>×</button>
      </div>
      <label className="recipient-id-label" htmlFor="my-qr-account">{t('Account to receive money')}</label>
      <select id="my-qr-account" className="recipient-id-input qr-account-select" value={selectedId}
        onChange={(event) => setSelectedId(event.target.value)} disabled={loading || accounts.length < 2}>
        {accounts.map((account) => <option key={account.id} value={account.id}>
          {account.accountType || t('Account')} · {account.accountNumber}
        </option>)}
      </select>
      <div className="qr-pay-card">
        {loading ? <div className="qr-pay-placeholder"><Loader2 className="spin" size={22}/><span>{t('Generating QR code…')}</span></div>
          : error ? <div className="qr-pay-placeholder qr-pay-error" role="alert"><span>{error}</span></div>
          : qrDataUrl ? <img className="qr-pay-image" src={qrDataUrl} alt={t('Payment QR code')}/> 
          : <div className="qr-pay-placeholder"><QrCode size={22}/><span>{t('No QR code available.')}</span></div>}
      </div>
      {payload?.account_number && !loading && !error && <>
        <div className="qr-account-box">
          <code>{payload.account_number}</code>
          <button type="button" className="qr-copy-button" onClick={copyAccountNumber}
            aria-label={t('Copy account number')} title={t('Copy account number')}>
            {copied ? <Check size={15}/> : <Copy size={15}/>}
          </button>
        </div>
        <p className="recipient-modal-hint">{t('Share this QR code so another FINN customer can scan it to fill your account number. Only share it with people you intend to receive money from.')}</p>
      </>}
    </section>
  </div>
}
