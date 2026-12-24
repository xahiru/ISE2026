import { useEffect, useState } from 'react'
import { useAuth } from '../context/AuthContext.jsx'
import { getDemoBankData } from './api.js'

const bankDataByToken = new Map()
const bankRequestsByToken = new Map()
const bankRefreshRequestsByToken = new Map()
const bankDataVersionsByToken = new Map()

export function refreshDemoBankData() {
  window.dispatchEvent(new Event('finn:bank-data-refresh'))
}

function loadBankData(token, cacheKey = token, force = false) {
  if (!force && bankDataByToken.has(cacheKey)) return Promise.resolve(bankDataByToken.get(cacheKey))
  if (!force && bankRequestsByToken.has(cacheKey)) return bankRequestsByToken.get(cacheKey)
  if (force && bankRefreshRequestsByToken.has(cacheKey)) return bankRefreshRequestsByToken.get(cacheKey)

  const version = (bankDataVersionsByToken.get(cacheKey) || 0) + 1
  bankDataVersionsByToken.set(cacheKey, version)
  const request = getDemoBankData(token, 500)
    .then((result) => {
      if (bankDataVersionsByToken.get(cacheKey) === version) bankDataByToken.set(cacheKey, result)
      return result
    })
    .finally(() => {
      if (bankRequestsByToken.get(cacheKey) === request) bankRequestsByToken.delete(cacheKey)
      if (bankRefreshRequestsByToken.get(cacheKey) === request) bankRefreshRequestsByToken.delete(cacheKey)
    })
  if (force) bankRefreshRequestsByToken.set(cacheKey, request)
  else bankRequestsByToken.set(cacheKey, request)
  return request
}

export function useDemoBankData() {
  const { token, user } = useAuth()
  // The cookie session marker is shared by every logged in customer. Cache
  // banking data by the authenticated FINN user ID as well, never by the
  // cookie sentinel alone.
  const cacheKey = token && user?.id ? `${user.id}:${token}` : token
  const [state, setState] = useState(() => ({
    token: cacheKey,
    data: cacheKey ? bankDataByToken.get(cacheKey) || null : null,
    loading: cacheKey ? !bankDataByToken.has(cacheKey) : false,
    error: '',
  }))

  useEffect(() => {
    let active = true
    if (!token) {
      setState({ token: cacheKey, data: null, loading: false, error: '' })
      return () => { active = false }
    }

    let lastRefresh = 0
    const load = (force = false, showLoading = false) => {
      if (showLoading) {
        setState((current) => current.token === cacheKey
          ? { ...current, loading: true, error: '' }
          : current)
      } else if (!bankDataByToken.has(cacheKey)) {
        setState({ token: cacheKey, data: null, loading: true, error: '' })
      }
      loadBankData(token, cacheKey, force)
        .then((data) => {
          if (active) setState({ token: cacheKey, data, loading: false, error: '' })
        })
        .catch((err) => {
          if (active) setState((current) => ({
            ...current,
            token: cacheKey,
            loading: false,
            error: err.message || 'Could not load demo bank data.',
          }))
        })
    }
    const refresh = () => {
      if (document.visibilityState !== 'visible') return
      const now = Date.now()
      if (now - lastRefresh < 1000) return
      lastRefresh = now
      load(true, false)
    }
    const onVisibilityChange = () => {
      if (document.visibilityState === 'visible') refresh()
    }

    load(true, true)
    window.addEventListener('finn:bank-data-refresh', refresh)
    window.addEventListener('focus', refresh)
    document.addEventListener('visibilitychange', onVisibilityChange)
    const refreshInterval = window.setInterval(refresh, 15000)
    return () => {
      active = false
      window.clearInterval(refreshInterval)
      window.removeEventListener('finn:bank-data-refresh', refresh)
      window.removeEventListener('focus', refresh)
      document.removeEventListener('visibilitychange', onVisibilityChange)
    }
  }, [token, cacheKey])

  return state.token === cacheKey
    ? state
    : { token: cacheKey, data: null, loading: Boolean(token), error: '' }
}

export function accountRows(data) {
  const accounts = data?.accounts
  return Array.isArray(accounts) ? accounts : Array.isArray(accounts?.items) ? accounts.items : []
}

export function transactionRows(data) {
  const transactions = data?.transactions
  return Array.isArray(transactions) ? transactions : Array.isArray(transactions?.items) ? transactions.items : []
}

export function formatMoney(amount, currency = 'CNY', language = 'en') {
  const value = Number(amount)
  if (!Number.isFinite(value)) return '—'
  if (currency === 'CNY') {
    return `¥${new Intl.NumberFormat(language === 'zh' ? 'zh-CN' : 'en', { minimumFractionDigits: 2, maximumFractionDigits: 2 }).format(value)}`
  }
  // The local Postman preview uses COSMIC_COINS. For the UI preview only,
  // present that seed unit as yuan while preserving the API's raw amount.
  if (currency === 'COS' || currency === 'COSMIC_COINS') {
    return `¥${new Intl.NumberFormat(language === 'zh' ? 'zh-CN' : 'en', { maximumFractionDigits: 0 }).format(value)}`
  }
  const demoCurrencies = { COS: 'COSMIC_COINS', GAL: 'GALAXY_GOLD', MOO: 'MOON_BUCKS' }
  const label = demoCurrencies[currency] || currency
  const digits = demoCurrencies[currency] ? 0 : 2
  return `${new Intl.NumberFormat(language === 'zh' ? 'zh-CN' : 'en', { minimumFractionDigits: digits, maximumFractionDigits: digits }).format(value)} ${label}`
}

export function currencyLabel(currency = 'CNY') {
  if (currency === 'COS' || currency === 'COSMIC_COINS') return 'CNY'
  return { GAL: 'GALAXY_GOLD', MOO: 'MOON_BUCKS' }[currency] || currency
}

export function transactionDate(transaction, language = 'en') {
  const raw = transaction.date || transaction.bookingDate || transaction.valueDate || transaction.createdAt
  if (!raw) return ''
  const date = new Date(raw)
  return Number.isNaN(date.getTime()) ? String(raw) : date.toLocaleDateString(language === 'zh' ? 'zh-CN' : 'en')
}
