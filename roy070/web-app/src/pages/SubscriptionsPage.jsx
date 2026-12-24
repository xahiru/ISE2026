import { useCallback, useEffect, useMemo, useState } from 'react'
import { BellRing, ChevronLeft, RefreshCw, Repeat2 } from 'lucide-react'
import { useAuth } from '../context/AuthContext.jsx'
import { useLanguage } from '../context/LanguageContext.jsx'
import { getBillflowTransactions } from '../services/api.js'
import { estimateMonthlyFromCharges, normaliseMerchant } from '../services/subscriptions.js'

function money(value, language, currency = 'CNY') {
  return new Intl.NumberFormat(language === 'zh' ? 'zh-CN' : 'en', {
    style: 'currency',
    currency: currency || 'CNY',
    maximumFractionDigits: 2,
  }).format(Number(value) || 0)
}

function groupRecurringTransactions(transactions) {
  const groups = new Map()
  for (const transaction of transactions || []) {
    if (!transaction.is_recurring || Number(transaction.amount) >= 0) continue
    const name = String(transaction.description || 'Recurring charge').trim()
    const currency = String(transaction.currency || 'CNY').toUpperCase()
    const key = `${normaliseMerchant(name)}:${currency}`
    if (!normaliseMerchant(name)) continue
    const group = groups.get(key) || { name, currency, rows: [], total: 0 }
    group.rows.push({ date: transaction.date, amount: Math.abs(Number(transaction.amount) || 0) })
    group.total += Math.abs(Number(transaction.amount) || 0)
    groups.set(key, group)
  }
  return [...groups.values()].map((group) => {
    const average = group.total / group.rows.length
    const rows = [...group.rows].sort((a, b) => String(a.date).localeCompare(String(b.date)))
    return {
      ...group,
      average,
      count: rows.length,
      lastDate: rows.at(-1)?.date || '',
      monthlyEstimate: estimateMonthlyFromCharges({ average, rows }),
    }
  }).sort((a, b) => b.monthlyEstimate - a.monthlyEstimate)
}

export default function SubscriptionsPage({ onBack, backLabel = 'Me' }) {
  const { token } = useAuth()
  const { t, language } = useLanguage()
  const [transactions, setTransactions] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  const loadSubscriptions = useCallback(async () => {
    setLoading(true)
    setError('')
    try {
      const result = await getBillflowTransactions(token, 500)
      setTransactions(result.transactions || [])
    } catch (loadError) {
      setError(loadError.message || t('Could not load recurring charges.'))
    } finally {
      setLoading(false)
    }
  }, [token, t])

  useEffect(() => { loadSubscriptions() }, [loadSubscriptions])

  const subscriptions = useMemo(() => groupRecurringTransactions(transactions), [transactions])
  const totalsByCurrency = subscriptions.reduce((totals, item) => {
    totals[item.currency] = (totals[item.currency] || 0) + item.monthlyEstimate
    return totals
  }, {})

  return <section className="billflow-page">
    <header className="welcome billflow-welcome">
      <button className="parameters-back" onClick={onBack} aria-label={t(`Back to ${backLabel}`)}><ChevronLeft size={20}/><span>{t(backLabel)}</span></button>
      <div><h1>{t('Subscriptions')}<span className="orange">.</span></h1><p className="subhead">{t('Find recurring charges in statements you have uploaded.')}</p></div>
    </header>

    <div className="billflow-actions">
      <button className="billflow-secondary-action" disabled={loading} onClick={loadSubscriptions}>
        <RefreshCw size={16}/>{t('Refresh detection')}
      </button>
    </div>
    {error && <p className="billflow-feedback billflow-error" role="alert">{error}</p>}

    {loading ? <div className="billflow-empty"><RefreshCw size={18}/><span>{t('Checking recurring charges…')}</span></div> : <>
      <div className="billflow-metrics">
        <article className="billflow-metric">
          <span>{t('Possible recurring payments')}</span>
          <strong>{subscriptions.length}</strong>
          <small>{t('Detected from repeated statement charges')}</small>
        </article>
        {Object.entries(totalsByCurrency).map(([currency, total]) => <article className="billflow-metric" key={currency}>
          <span>{t('Estimated monthly total')} · {currency}</span>
          <strong>{money(total, language, currency)}</strong>
          <small>{t('Estimated from observed payment intervals')}</small>
        </article>)}
      </div>

      <section className="billflow-card">
        <div className="section-heading">
          <div><p className="eyebrow">{t('STATEMENT DETECTION')}</p><h2>{t('Recurring charges')}</h2></div>
          <span className="billflow-count">{subscriptions.length}</span>
        </div>
        {subscriptions.length ? <div className="billflow-transactions">{subscriptions.map((item) => <article className="billflow-transaction subscription-transaction" key={`${normaliseMerchant(item.name)}:${item.currency}`}>
          <span className="billflow-transaction-icon"><Repeat2 size={16}/></span>
          <div>
            <b>{item.name}</b>
            <small>{t('{count} observed charges').replace('{count}', String(item.count))} · {t('Last seen')} {item.lastDate}</small>
            <small>{t('Estimated monthly')}: {money(item.monthlyEstimate, language, item.currency)}</small>
          </div>
          <strong>{money(item.average, language, item.currency)}<small>{t('per charge')}</small></strong>
        </article>)}</div> : <div className="billflow-empty">
          <BellRing size={18}/><span>{t('No recurring charges found. Upload a statement containing repeated payments to detect them.')}</span>
        </div>}
      </section>

      <p className="billflow-disclaimer">
        {t('These are estimates based on repeated transactions in uploaded statements. FINN cannot confirm a live subscription contract or cancel a merchant payment from a statement alone.')}
      </p>
    </>}
  </section>
}
