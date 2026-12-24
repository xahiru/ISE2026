import { useCallback, useEffect, useMemo, useState } from 'react'
import {
  ArrowDownToLine, ArrowLeft, Building2, CheckCircle2, Clock3, Loader2, XCircle,
} from 'lucide-react'
import { useAuth } from '../context/AuthContext.jsx'
import { useLanguage } from '../context/LanguageContext.jsx'
import { createDeposit, getDeposits } from '../services/api.js'
import { accountRows, formatMoney, refreshDemoBankData, useDemoBankData } from '../services/useDemoBankData.js'

function createIdempotencyKey() {
  if (globalThis.crypto?.randomUUID) return globalThis.crypto.randomUUID()
  return `deposit-${Date.now()}-${Math.random().toString(16).slice(2)}`
}

function StatusIcon({ status }) {
  if (status === 'completed') return <CheckCircle2 size={16}/>
  if (status === 'failed') return <XCircle size={16}/>
  return <Clock3 size={16}/>
}

export default function DepositsPage({ onBack, onNotice }) {
  const { token } = useAuth()
  const { t, language } = useLanguage()
  const { data, loading, error } = useDemoBankData()
  const accounts = useMemo(
    () => accountRows(data).filter((account) => account.status === 'active'),
    [data],
  )
  const [deposits, setDeposits] = useState([])
  const [depositsLoading, setDepositsLoading] = useState(true)
  const [accountId, setAccountId] = useState('')
  const [amount, setAmount] = useState('')
  const [externalBank, setExternalBank] = useState('Demo External Bank')
  const [busy, setBusy] = useState(false)
  const [formError, setFormError] = useState('')
  const [idempotencyKey, setIdempotencyKey] = useState(createIdempotencyKey)

  const selected = accounts.find((account) => account.id === accountId) || accounts[0]
  const pendingFromList = useMemo(
    () => deposits
      .filter((deposit) => deposit.account_id === selected?.id && deposit.status === 'pending')
      .reduce((sum, deposit) => sum + Number(deposit.amount || 0), 0),
    [deposits, selected?.id],
  )
  const pendingTotal = pendingFromList || Number(selected?.pendingDeposits || 0)
  const available = Number(selected?.availableBalance ?? selected?.balance ?? 0)
  const pendingSignature = deposits
    .filter((deposit) => deposit.status === 'pending')
    .map((deposit) => deposit.id)
    .join(',')

  const loadDeposits = useCallback(async () => {
    if (!token) return
    try {
      const result = await getDeposits(token)
      setDeposits(result.items || [])
    } catch (loadError) {
      if (!formError) setFormError(loadError.message || t('Could not load deposits.'))
    } finally {
      setDepositsLoading(false)
    }
  }, [token, t, formError])

  useEffect(() => { loadDeposits() }, [token])

  useEffect(() => {
    if (!pendingSignature) {
      refreshDemoBankData()
      return undefined
    }
    const timer = window.setInterval(loadDeposits, 1500)
    return () => window.clearInterval(timer)
  }, [pendingSignature, loadDeposits])

  async function submit(event) {
    event.preventDefault()
    setFormError('')
    if (!selected) {
      setFormError(t('No active account is available.'))
      return
    }
    const numericAmount = Number(amount)
    if (!Number.isFinite(numericAmount) || numericAmount <= 0) {
      setFormError(t('Enter a valid deposit amount.'))
      return
    }
    if (!externalBank.trim()) {
      setFormError(t('Enter the external bank name.'))
      return
    }
    setBusy(true)
    try {
      const created = await createDeposit({
        account_id: selected.id,
        amount: numericAmount.toFixed(2),
        external_bank: externalBank.trim(),
        idempotency_key: idempotencyKey,
      }, token)
      setDeposits((current) => [created, ...current.filter((item) => item.id !== created.id)])
      setAmount('')
      setIdempotencyKey(createIdempotencyKey())
      setDepositsLoading(false)
      refreshDemoBankData()
      if (onNotice) onNotice(t('Deposit initiated. Waiting for external bank settlement.'))
      await loadDeposits()
    } catch (submitError) {
      setFormError(submitError.message || t('Could not initiate the deposit.'))
    } finally {
      setBusy(false)
    }
  }

  return (
    <section className="banking-feature deposits-page">
      <header className="welcome banking-welcome">
        <button className="parameters-back" type="button" onClick={onBack}><ArrowLeft size={15}/><span>{t('Back')}</span></button>
        <div><h1>{t('Add money')}<span className="orange">.</span></h1>
          <p className="subhead">{t('Simulated external bank transfers settle into your available balance.')}</p></div>
      </header>

      <div className="deposit-summary-grid">
        <section className="contacts-card deposit-stat">
          <p className="eyebrow">{t('AVAILABLE BALANCE')}</p>
          <b>{selected ? formatMoney(available, selected.currency, language) : '—'}</b>
          <small>{selected ? `${selected.accountType || t('Account')} · ••••${String(selected.accountNumber || '').slice(-4)}` : t('No active account')}</small>
        </section>
        <section className="contacts-card deposit-stat deposit-stat-pending">
          <p className="eyebrow">{t('PENDING DEPOSITS')}</p>
          <b>{formatMoney(pendingTotal, selected?.currency || 'CNY', language)}</b>
          <small>{t('Not available until settlement completes')}</small>
        </section>
      </div>

      <section className="banking-card">
        <div className="banking-card-heading">
          <span className="banking-icon"><ArrowDownToLine size={18}/></span>
          <div><b>{t('External bank deposit')}</b><small>{t('Pending deposits post to the ledger only after simulated settlement.')}</small></div>
        </div>
        {error && <p className="banking-feedback banking-error" role="alert">{error}</p>}
        {formError && <p className="banking-feedback banking-error" role="alert">{formError}</p>}
        {loading ? <div className="contacts-empty-inline"><Loader2 className="spin" size={18}/><span>{t('Loading your accounts…')}</span></div>
          : accounts.length ? (
            <form className="banking-form" onSubmit={submit}>
              <label>{t('Destination account')}
                <select value={selected?.id || ''} onChange={(event) => setAccountId(event.target.value)} required>
                  {accounts.map((account) => (
                    <option key={account.id} value={account.id}>
                      {account.accountType || t('Account')} · ••••{String(account.accountNumber || '').slice(-4)} · {formatMoney(account.availableBalance ?? account.balance, account.currency, language)}
                    </option>
                  ))}
                </select>
              </label>
              <label>{t('Amount')} ({selected?.currency || 'CNY'})
                <input type="number" inputMode="decimal" min="0.01" step="0.01" value={amount}
                  onChange={(event) => setAmount(event.target.value)} required placeholder="0.00"/>
              </label>
              <label>{t('External bank')}
                <span className="deposit-bank-input"><Building2 size={16}/>
                  <input value={externalBank} onChange={(event) => setExternalBank(event.target.value)} maxLength={120} required placeholder={t('Demo External Bank')}/>
                </span>
              </label>
              <div className="banking-policy"><Clock3 size={17}/><span>{t('This is a simulation. The deposit stays pending for a few seconds, then a settlement job credits the ledger and updates the available balance.')}</span></div>
              <button className="banking-submit" type="submit" disabled={busy || !accounts.length}>
                {busy ? <Loader2 className="spin" size={17}/> : <ArrowDownToLine size={17}/>}
                <span>{busy ? t('Initiating deposit…') : t('Add money')}</span>
              </button>
            </form>
          ) : <div className="contacts-empty-inline">{t('No active account is available for deposits.')}</div>}
      </section>

      <section className="contacts-card deposit-history-card">
        <div className="section-heading">
          <div><p className="eyebrow">{t('DEPOSIT HISTORY')}</p><h2>{t('External deposits')}</h2></div>
          <span className="billflow-count">{deposits.length}</span>
        </div>
        {depositsLoading ? <div className="contacts-empty-inline"><Loader2 className="spin" size={18}/><span>{t('Loading deposits…')}</span></div>
          : deposits.length ? <div className="deposit-list">
            {deposits.map((deposit) => (
              <article className="deposit-row" key={deposit.id}>
                <span className={`deposit-status-icon deposit-${deposit.status}`}><StatusIcon status={deposit.status}/></span>
                <div className="deposit-copy">
                  <b>{deposit.external_bank}</b>
                  <small>{deposit.reference} {deposit.masked_account ? `· ${deposit.masked_account}` : ''} · {new Date(deposit.created_at).toLocaleString(language === 'zh' ? 'zh-CN' : 'en')}</small>
                  {deposit.failure_reason && <small className="deposit-failure">{deposit.failure_reason}</small>}
                </div>
                <div className="deposit-right">
                  <b>{formatMoney(deposit.amount, deposit.currency, language)}</b>
                  <span className={`deposit-status deposit-${deposit.status}`}>{t(deposit.status === 'completed' ? 'Completed' : deposit.status === 'failed' ? 'Failed' : 'Pending')}</span>
                </div>
              </article>
            ))}
          </div> : <div className="contacts-empty-inline"><ArrowDownToLine size={18}/><span>{t('No external deposits yet.')}</span></div>}
      </section>
      <p className="banking-disclaimer">{t('Simulated external funding only. No real bank, card, or payment rail is contacted.')}</p>
    </section>
  )
}
