import { useCallback, useEffect, useState } from 'react'
import { ArrowLeft, Loader2, RefreshCw, ShieldCheck } from 'lucide-react'
import { useAuth } from '../context/AuthContext.jsx'
import { useLanguage } from '../context/LanguageContext.jsx'
import { adminRequest } from '../services/api.js'

const emptyLimits = {
  per_transaction_limit: '20000.00',
  daily_limit: '50000.00',
  email_verification_threshold: '1000.00',
}

export default function AdminPage({ onBack, onNotice }) {
  const { token } = useAuth()
  const { t } = useLanguage()
  const [registrations, setRegistrations] = useState([])
  const [customers, setCustomers] = useState([])
  const [accounts, setAccounts] = useState([])
  const [audit, setAudit] = useState([])
  const [reconciliation, setReconciliation] = useState(null)
  const [chain, setChain] = useState(null)
  const [limits, setLimits] = useState(emptyLimits)
  const [loading, setLoading] = useState(true)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  const load = useCallback(async () => {
    setError('')
    setLoading(true)
    try {
      const [r, c, a, x, v, ac, l] = await Promise.all([
        adminRequest('/registrations', token),
        adminRequest('/customers', token),
        adminRequest('/audit?limit=30', token),
        adminRequest('/reconciliation', token),
        adminRequest('/audit/verify', token),
        adminRequest('/accounts', token),
        adminRequest('/limits', token),
      ])
      setRegistrations(r.items || [])
      setCustomers(c.items || [])
      setAudit(a.items || [])
      setReconciliation(x)
      setChain(v)
      setAccounts(ac.items || [])
      setLimits({
        per_transaction_limit: String(l.per_transaction_limit ?? emptyLimits.per_transaction_limit),
        daily_limit: String(l.daily_limit ?? emptyLimits.daily_limit),
        email_verification_threshold: String(l.email_verification_threshold ?? emptyLimits.email_verification_threshold),
      })
    } catch (err) {
      setError(err.message || t('Could not load administration data.'))
    } finally {
      setLoading(false)
    }
  }, [token, t])

  useEffect(() => { load() }, [load])

  async function decide(id, decision) {
    setBusy(true)
    setError('')
    try {
      const result = await adminRequest(`/registrations/${encodeURIComponent(id)}/${decision}`, token, { method: 'POST' })
      if (decision === 'approve') {
        const masked = result.masked_account_number || ''
        onNotice(t('Registration approved. New account {{account}} created.').replace('{{account}}', masked))
      } else {
        onNotice(t('Registration rejected.'))
      }
      await load()
    } catch (err) {
      setError(err.message || t('Could not update the registration.'))
    } finally {
      setBusy(false)
    }
  }

  async function toggleFreeze(account) {
    setBusy(true)
    setError('')
    try {
      const action = account.status === 'frozen' ? 'unfreeze' : 'freeze'
      const result = await adminRequest(`/accounts/${encodeURIComponent(account.id)}/${action}`, token, { method: 'POST' })
      onNotice(t('Account status changed to {{status}}.').replace('{{status}}', result.status))
      await load()
    } catch (err) {
      setError(err.message || t('Could not change the account status.'))
    } finally {
      setBusy(false)
    }
  }

  async function saveLimits(event) {
    event.preventDefault()
    setBusy(true)
    setError('')
    try {
      await adminRequest('/limits', token, { method: 'PUT', body: limits })
      onNotice(t('Banking limits updated.'))
      await load()
    } catch (err) {
      setError(err.message || t('Could not save banking limits.'))
    } finally {
      setBusy(false)
    }
  }

  return (
    <section className="admin-screen">
      <header className="welcome admin-welcome">
        <button className="parameters-back" type="button" onClick={onBack}><ArrowLeft size={15}/><span>{t('Back')}</span></button>
        <div><h1>{t('Administration')}<span className="orange">.</span></h1>
          <p className="subhead">{t('Review registrations, accounts, limits, audit events and reconciliation.')}</p></div>
        <button className="parameters-back" type="button" onClick={load} disabled={busy || loading}><RefreshCw size={15}/><span>{t('Refresh')}</span></button>
      </header>

      {error && <p className="banking-feedback banking-error" role="alert">{error}</p>}
      {loading ? (
        <div className="contacts-empty-inline"><Loader2 className="spin" size={18}/><span>{t('Loading administration data…')}</span></div>
      ) : (
        <>
          <div className="admin-stat-grid">
            <section className="contacts-card admin-stat"><p className="eyebrow">{t('PENDING REGISTRATIONS')}</p><b>{registrations.length}</b></section>
            <section className="contacts-card admin-stat"><p className="eyebrow">{t('ACCOUNTS')}</p><b>{accounts.length}</b></section>
            <section className="contacts-card admin-stat"><p className="eyebrow">{t('AUDIT CHAIN')}</p><b>{chain ? (chain.valid ? t('Valid') : t('Broken')) : t('Checking')}</b><small>{chain?.checked ?? 0} {t('entries checked')}</small></section>
          </div>

          <section className="contacts-card admin-section">
            <div className="section-heading"><div><p className="eyebrow">{t('REGISTRATION QUEUE')}</p><h2>{t('Approve customers')}</h2></div></div>
            <div className="admin-table-wrap">
              <table className="admin-table">
                <thead><tr><th>{t('Customer')}</th><th>{t('Email')}</th><th>{t('Verified')}</th><th>{t('Requested')}</th><th>{t('Decision')}</th></tr></thead>
                <tbody>
                  {registrations.map((user) => (
                    <tr key={user.id}>
                      <td>{user.full_name}</td><td>{user.email}</td>
                      <td>{user.email_verified ? t('Yes') : t('No')}</td>
                      <td>{new Date(user.created_at).toLocaleDateString()}</td>
                      <td><div className="admin-actions">
                        <button className="admin-button" type="button" disabled={busy || !user.email_verified} onClick={() => decide(user.id, 'approve')}>{t('Approve')}</button>
                        <button className="admin-button admin-button-danger" type="button" disabled={busy} onClick={() => decide(user.id, 'reject')}>{t('Reject')}</button>
                      </div></td>
                    </tr>
                  ))}
                  {!registrations.length && <tr><td colSpan="5">{t('No pending registrations.')}</td></tr>}
                </tbody>
              </table>
            </div>
          </section>

          <section className="contacts-card admin-section">
            <div className="section-heading"><div><p className="eyebrow">{t('ACCOUNT CONTROLS')}</p><h2>{t('Accounts')}</h2></div></div>
            <div className="admin-table-wrap">
              <table className="admin-table">
                <thead><tr><th>{t('Account')}</th><th>{t('Type')}</th><th>{t('Owner')}</th><th>{t('Balance')}</th><th>{t('Status')}</th><th>{t('Action')}</th></tr></thead>
                <tbody>
                  {accounts.map((account) => (
                    <tr key={account.id}>
                      <td>{account.account_number}</td><td>{account.account_type}</td>
                      <td>{customers.find((customer) => customer.id === account.owner_id)?.full_name || t('Customer')}</td>
                      <td>{Number(account.balance).toFixed(2)} {account.currency}</td>
                      <td>{account.status}</td>
                      <td><button className="admin-button" type="button" disabled={busy || account.status === 'closed'} onClick={() => toggleFreeze(account)}>
                        {account.status === 'frozen' ? t('Unfreeze') : t('Freeze')}
                      </button></td>
                    </tr>
                  ))}
                  {!accounts.length && <tr><td colSpan="6">{t('No accounts found.')}</td></tr>}
                </tbody>
              </table>
            </div>
          </section>

          <div className="admin-split">
            <section className="contacts-card admin-section">
              <div className="section-heading"><div><p className="eyebrow">{t('BANKING LIMITS')}</p><h2>{t('Risk policy')}</h2></div></div>
              <form className="recipient-modal-form" onSubmit={saveLimits}>
                <label className="recipient-id-label" htmlFor="admin-per-tx">{t('Per transaction limit (CNY)')}</label>
                <input id="admin-per-tx" className="recipient-id-input" type="number" min="0.01" step="0.01" required value={limits.per_transaction_limit}
                  onChange={(event) => setLimits((current) => ({ ...current, per_transaction_limit: event.target.value }))} />
                <label className="recipient-id-label" htmlFor="admin-daily">{t('Daily account limit (CNY)')}</label>
                <input id="admin-daily" className="recipient-id-input" type="number" min="0.01" step="0.01" required value={limits.daily_limit}
                  onChange={(event) => setLimits((current) => ({ ...current, daily_limit: event.target.value }))} />
                <label className="recipient-id-label" htmlFor="admin-threshold">{t('Email verification threshold (CNY)')}</label>
                <input id="admin-threshold" className="recipient-id-input" type="number" min="0.01" step="0.01" required value={limits.email_verification_threshold}
                  onChange={(event) => setLimits((current) => ({ ...current, email_verification_threshold: event.target.value }))} />
                <button className="recipient-modal-primary" type="submit" disabled={busy}><ShieldCheck size={16}/><span>{t('Save limits')}</span></button>
              </form>
            </section>

            <section className="contacts-card admin-section">
              <div className="section-heading"><div><p className="eyebrow">{t('RECONCILIATION')}</p><h2>{t('Ledger check')}</h2></div></div>
              <p className={reconciliation?.balanced ? 'auth-success' : 'auth-error'}>
                {reconciliation ? (reconciliation.balanced ? t('Every account balance matches the ledger total.') : t('A mismatch was detected. Review the account details.')) : t('Checking…')}
              </p>
              <p className="subhead">{reconciliation?.accounts_checked ?? 0} {t('accounts checked')}</p>
              {(reconciliation?.items || []).filter((item) => Number(item.pending_deposits || 0) > 0).map((item) => (
                <p key={`pending-${item.account_id}`} className="subhead">{t('Pending deposits')} · {item.masked_account}: {Number(item.pending_deposits).toFixed(2)}</p>
              ))}
              {(reconciliation?.items || []).filter((item) => !item.balanced).map((item) => (
                <p key={item.account_id} className="auth-error">{t('Account')} {item.masked_account}: {t('balance')} {item.balance}, {t('ledger')} {item.ledger_total}</p>
              ))}
            </section>
          </div>

          <section className="contacts-card admin-section">
            <div className="section-heading"><div><p className="eyebrow">{t('CUSTOMER DIRECTORY')}</p><h2>{t('Customers')}</h2></div></div>
            <div className="admin-table-wrap">
              <table className="admin-table">
                <thead><tr><th>{t('Customer')}</th><th>{t('Email')}</th><th>{t('Status')}</th><th>{t('Accounts')}</th></tr></thead>
                <tbody>
                  {customers.map((customer) => (
                    <tr key={customer.id}><td>{customer.full_name}</td><td>{customer.email}</td><td>{customer.status}</td><td>{customer.account_count}</td></tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>

          <section className="contacts-card admin-section">
            <div className="section-heading"><div><p className="eyebrow">{t('AUDIT TRAIL')}</p><h2>{t('Recent events')}</h2></div></div>
            <div className="admin-table-wrap">
              <table className="admin-table">
                <thead><tr><th>{t('Time')}</th><th>{t('Actor')}</th><th>{t('Event')}</th><th>{t('Entity')}</th></tr></thead>
                <tbody>
                  {audit.map((event) => (
                    <tr key={event.id}><td>{new Date(event.created_at).toLocaleString()}</td><td>{event.actor_id || t('System')}</td><td>{event.event_type}</td><td>{event.entity_type}</td></tr>
                  ))}
                  {!audit.length && <tr><td colSpan="4">{t('No audit events found.')}</td></tr>}
                </tbody>
              </table>
            </div>
          </section>
        </>
      )}
    </section>
  )
}
