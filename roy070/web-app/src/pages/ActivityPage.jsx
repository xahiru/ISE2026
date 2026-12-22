import { useState } from 'react'
import { Activity as ActivityIcon, Download, Loader2 } from 'lucide-react'
import { useAuth } from '../context/AuthContext.jsx'
import { accountRows, formatMoney, transactionDate, transactionRows, useDemoBankData } from '../services/useDemoBankData.js'
import { downloadAccountStatement } from '../services/api.js'
import { useLanguage } from '../context/LanguageContext.jsx'

export default function ActivityPage({ onNotice }) {
  const { t, language } = useLanguage()
  const { token } = useAuth()
  const { data, loading, error } = useDemoBankData()
  const [selectedAccount, setSelectedAccount] = useState('')
  const [downloading, setDownloading] = useState(false)
  const [downloadError, setDownloadError] = useState('')
  const accounts = accountRows(data)
  const transactions = transactionRows(data)
  const currency = accounts[0]?.currency || 'CNY'
  const accountId = selectedAccount || accounts[0]?.id || ''

  async function downloadStatement() {
    if (!accountId) return
    setDownloading(true)
    setDownloadError('')
    try {
      await downloadAccountStatement(accountId, token)
      if (onNotice) onNotice(t('CSV statement downloaded.'))
    } catch (err) {
      setDownloadError(err.message || t('Could not download the statement.'))
    } finally {
      setDownloading(false)
    }
  }

  return <section className="activity-page">
    <header className="welcome activity-welcome">
      <div><h1>{t('Activity')}<span className="orange">.</span></h1><p className="subhead">{t('Your latest transactions across FINN accounts.')}</p></div>
    </header>
    {!loading && accounts.length > 0 && <div className="activity-tools">
      <label>{t('Statement account')}
        <select value={accountId} onChange={(event) => setSelectedAccount(event.target.value)}>
          {accounts.map((account) => <option value={account.id} key={account.id}>{account.accountType} · {account.accountNumber}</option>)}
        </select>
      </label>
      <button type="button" className="activity-download" onClick={downloadStatement} disabled={downloading || !accountId}>
        {downloading ? <Loader2 className="spin" size={16}/> : <Download size={16}/>}
        <span>{downloading ? t('Preparing…') : t('Download CSV')}</span>
      </button>
    </div>}
    {downloadError && <p className="contacts-feedback contacts-error" role="alert">{downloadError}</p>}
    {loading ? <section className="contacts-empty-state activity-empty-state"><div className="empty-illustration"><span className="empty-avatar"><ActivityIcon size={25}/></span></div><h2>{t('Loading activity')}</h2></section> : transactions.length ? <section className="demo-transaction-list activity-demo-list">{transactions.map((transaction) => <div className="demo-transaction" key={transaction.id}><span className={`transaction-icon ${Number(transaction.amount) >= 0 ? 'incoming' : ''}`}><ActivityIcon size={17}/></span><span className="transaction-copy"><b>{transaction.description || transaction.counterparty?.name || t('Transaction')}</b><small>{transactionDate(transaction, language)}</small></span><b className={`demo-amount ${Number(transaction.amount) >= 0 ? 'positive' : ''}`}>{formatMoney(transaction.amount, transaction.currency || currency, language)}</b></div>)}</section> : <section className="contacts-empty-state activity-empty-state"><div className="empty-illustration"><span className="empty-orbit orbit-one"/><span className="empty-orbit orbit-two"/><span className="empty-avatar"><ActivityIcon size={25}/></span></div><h2>{error || t('No activity yet')}</h2><p className="empty-description">{t('No account transactions are available yet.')}</p></section>}
  </section>
}
