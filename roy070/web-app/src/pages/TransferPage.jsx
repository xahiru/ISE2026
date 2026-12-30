import { useMemo, useState } from 'react'
import { ArrowLeft, ArrowLeftRight, CheckCircle2, Loader2, QrCode, ScanLine, ShieldCheck } from 'lucide-react'
import { useAuth } from '../context/AuthContext.jsx'
import { useLanguage } from '../context/LanguageContext.jsx'
import { accountRows, formatMoney, useDemoBankData } from '../services/useDemoBankData.js'
import { confirmTransfer, prepareTransfer } from '../services/api.js'
import { refreshDemoBankData } from '../services/useDemoBankData.js'
import { parsePaymentPayload } from '../services/qr.js'
import QrScannerModal from '../components/QrScannerModal.jsx'
import MyQrModal from '../components/MyQrModal.jsx'

function createIdempotencyKey() {
  if (globalThis.crypto?.randomUUID) return globalThis.crypto.randomUUID()
  const bytes = new Uint8Array(16)
  if (globalThis.crypto?.getRandomValues) globalThis.crypto.getRandomValues(bytes)
  else for (let i = 0; i < bytes.length; i += 1) bytes[i] = Math.floor(Math.random() * 256)
  return Array.from(bytes, (value) => value.toString(16).padStart(2, '0')).join('')
}

export default function TransferPage({ onBack, onNotice }) {
  const { token, user } = useAuth()
  const { t } = useLanguage()
  const { data, loading, error } = useDemoBankData()
  const accounts = useMemo(() => accountRows(data).filter((account) => account.status === 'active'), [data])
  const [sourceId, setSourceId] = useState('')
  const [destinationNumber, setDestinationNumber] = useState('')
  const [amount, setAmount] = useState('')
  const [description, setDescription] = useState('')
  const [busy, setBusy] = useState(false)
  const [formError, setFormError] = useState('')
  const [receipt, setReceipt] = useState(null)
  const [scannerOpen, setScannerOpen] = useState(false)
  const [myQrOpen, setMyQrOpen] = useState(false)
  const [scanHint, setScanHint] = useState('')
  const [idempotencyKey, setIdempotencyKey] = useState(createIdempotencyKey)

  const source = accounts.find((account) => account.id === sourceId) || accounts[0]

  function handleScanResult(rawValue) {
    setScannerOpen(false)
    const parsed = parsePaymentPayload(rawValue)
    if (!parsed) {
      setFormError(t('This QR code is not a valid FINN payment code.'))
      return
    }
    setDestinationNumber(parsed.accountNumber)
    setScanHint(`${t('Scanned FINN account')} ••••${parsed.accountNumber.slice(-4)}`)
    setFormError('')
    if (onNotice) onNotice(t('QR code scanned — review the destination and amount before transferring.'))
  }

  async function submit(event) {
    event.preventDefault()
    setBusy(true)
    setFormError('')
    setReceipt(null)
    try {
      if (!source) throw new Error(t('No active source account is available.'))
      const normalizedAmount = Number(amount)
      if (!Number.isFinite(normalizedAmount) || normalizedAmount <= 0) {
        throw new Error(t('Enter a valid transfer amount.'))
      }
      if (!destinationNumber.trim()) throw new Error(t('Enter the destination FINN account number.'))
      const prepared = await prepareTransfer({
        source_account_id: source.id,
        destination_account_number: destinationNumber.trim(),
        amount: normalizedAmount.toFixed(2),
        description: description.trim(),
        idempotency_key: idempotencyKey,
      }, token)

      if (prepared.status === 'completed') {
        setReceipt({ reference: prepared.reference, amount: normalizedAmount, currency: source.currency })
        refreshDemoBankData()
        return
      }

      if (prepared.verification_required) {
        if (!prepared.challenge_id || !prepared.challenge_token) {
          throw new Error(t('The server requested verification but did not return a valid challenge.'))
        }
        const url = new URL('/verify-operation', window.location.origin)
        url.searchParams.set('type', 'transfer')
        url.searchParams.set('transfer_id', prepared.transfer_id)
        url.searchParams.set('challenge_id', prepared.challenge_id)
        url.searchParams.set('target_id', prepared.transfer_id)
        url.searchParams.set('challenge_token', prepared.challenge_token)
        url.searchParams.set('email', user?.email || '')
        url.searchParams.set('return_url', window.location.origin)
        window.location.assign(url.toString())
        return
      }

      const completed = await confirmTransfer(prepared.transfer_id, {}, token)
      setReceipt(completed)
      setAmount('')
      setDestinationNumber('')
      setScanHint('')
      setDescription('')
      setIdempotencyKey(createIdempotencyKey())
      refreshDemoBankData()
      if (onNotice) onNotice(t('Transfer completed in the FINN internal banking ledger.'))
    } catch (err) {
      setFormError(err.message || t('The transfer could not be completed.'))
    } finally {
      setBusy(false)
    }
  }

  return <section className="banking-feature">
    <header className="welcome banking-welcome">
      <button className="parameters-back" type="button" onClick={onBack}><ArrowLeft size={15}/><span>{t('Back')}</span></button>
      <div><h1>{t('Internal transfer')}<span className="orange">.</span></h1>
        <p className="subhead">{t('Move funds between synthetic FINN accounts.')}</p></div>
    </header>

    <section className="banking-card">
      <div className="banking-card-heading">
        <span className="banking-icon"><ArrowLeftRight size={18}/></span>
        <div><b>{t('New transfer')}</b><small>{t('Transfers are recorded in the PostgreSQL FINN ledger.')}</small></div>
      </div>
      {error && <p className="banking-feedback banking-error" role="alert">{error}</p>}
      {formError && <p className="banking-feedback banking-error" role="alert">{formError}</p>}
      {receipt && <div className="banking-feedback banking-success" role="status">
        <CheckCircle2 size={18}/>
        <span><b>{t('Transfer completed')}</b><small>{t('Reference')}: {receipt.reference || 'FINN'}. {t('Amount')}: {formatMoney(receipt.amount, receipt.currency || source?.currency || 'CNY')}.</small></span>
      </div>}
      {loading ? <div className="contacts-empty-inline"><Loader2 className="spin" size={18}/><span>{t('Loading your accounts…')}</span></div> : accounts.length ? <form className="banking-form" onSubmit={submit}>
        <label>{t('From account')}
          <select value={sourceId || source?.id || ''} onChange={(event) => setSourceId(event.target.value)} required>
            {accounts.map((account) => <option value={account.id} key={account.id}>
              {account.accountType || t('Account')} · {account.accountNumber || '••••'} · {formatMoney(account.balance, account.currency)}
            </option>)}
          </select>
        </label>
        <div className="banking-field">
          <label htmlFor="transfer-destination">{t('Destination account number')}</label>
          <div className="banking-input-row">
            <input id="transfer-destination" value={destinationNumber}
              onChange={(event) => { setDestinationNumber(event.target.value); setScanHint('') }}
              required minLength={6} maxLength={24} autoComplete="off" inputMode="numeric"
              placeholder={t('Enter another FINN account number')}/>
            <button type="button" className="qr-inline-button" onClick={() => setScannerOpen(true)}>
              <ScanLine size={16}/><span>{t('Scan QR')}</span>
            </button>
          </div>
          {scanHint && <small className="banking-field-hint">{scanHint}</small>}
        </div>
        <div className="transfer-qr-row">
          <button type="button" className="qr-secondary-button" onClick={() => setMyQrOpen(true)}>
            <QrCode size={15}/><span>{t('My QR code')}</span>
          </button>
        </div>
        <label>{t('Amount')} ({source?.currency || 'CNY'})
          <input type="number" inputMode="decimal" min="0.01" step="0.01" max={source?.balance ?? undefined} value={amount} onChange={(event) => setAmount(event.target.value)} required placeholder="0.00"/>
        </label>
        <label>{t('Description')} <span className="banking-optional">{t('Optional')}</span>
          <input value={description} onChange={(event) => setDescription(event.target.value)} maxLength={140} placeholder={t('What is this transfer for?')}/>
        </label>
        <div className="banking-policy"><ShieldCheck size={17}/><span>{t('Higher risk transfers require a fresh Firebase email link. FINN applies amount limits and records both sides of the ledger entry.')}</span></div>
        <button className="banking-submit" type="submit" disabled={busy || !accounts.length}>
          {busy ? <Loader2 className="spin" size={17}/> : <ArrowLeftRight size={17}/>}
          <span>{busy ? t('Processing…') : t('Review and transfer')}</span>
        </button>
      </form> : <div className="contacts-empty-inline">{t('No active account is available for transfers.')}</div>}
    </section>
    <p className="banking-disclaimer">{t('FINN is an academic prototype. This function transfers synthetic balances between FINN accounts and does not move real money through a bank.')}</p>
    {scannerOpen && <QrScannerModal onClose={() => setScannerOpen(false)} onResult={handleScanResult} />}
    {myQrOpen && <MyQrModal accounts={accounts} token={token} initialAccountId={source?.id} onClose={() => setMyQrOpen(false)} />}
  </section>
}
