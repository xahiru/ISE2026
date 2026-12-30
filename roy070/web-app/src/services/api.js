export const SESSION_EXPIRED_EVENT = 'finn:session-expired'

/**
 * A 401 on an authenticated request means the server side FINN session is
 * invalid, expired or revoked. Clear obsolete bearer token remnants and notify
 * AuthContext so protected screens return to the sign in view.
 */
function ensureAuthorized(response) {
  if (response.status !== 401) return
  localStorage.removeItem('token')
  localStorage.removeItem('user')
  window.dispatchEvent(new Event(SESSION_EXPIRED_EVENT))
  throw new Error('Your session has expired — please sign in again.')
}

const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL || '').replace(/\/$/, '').replace(/\/api$/, '')

// FINN uses an HttpOnly cookie. Never copy that session secret into JavaScript
// or localStorage. The sentinel exists only for older components that expect
// a token value; it is deliberately not sent as a Bearer credential.
function authHeaders(token) {
  return token && token !== 'cookie-session' ? { Authorization: `Bearer ${token}` } : {}
}

/**
 * A failed request can report itself in three shapes: FastAPI's `detail`
 * (a string, or an array of validation errors), this backend's
 * `{"error": {"code", "message"}}` envelope, or a bare `message`.
 * Reading only `detail` used to turn every server error — including a plain
 * "Email already registered" — into "Could not connect to the FINN server.",
 * which sent people hunting for a dead server that was actually running.
 */
function apiErrorMessage(data, fallback) {
  if (data && typeof data === 'object') {
    const detail = data.detail
    if (Array.isArray(detail)) {
      const joined = detail.map((item) => item && item.msg).filter(Boolean).join(', ')
      if (joined) return joined
    } else if (typeof detail === 'string' && detail) {
      return detail
    }
    const envelope = (data.error && data.error.message) || data.message
    if (envelope) return envelope
  }
  return fallback
}

/**
 * `fetch` rejects instead of resolving when the backend is unreachable, and the
 * browser's raw "Failed to fetch" tells nobody what to do about it. Surface a
 * message that names the actual cause: local dev needs uvicorn, hosted users
 * only need to wait for the free Render instance to wake up.
 */
function unreachableMessage() {
  const host = typeof window !== 'undefined' ? window.location.hostname : ''
  if (host === 'localhost' || host === '127.0.0.1' || host === '[::1]') {
    return 'Cannot reach the FINN server. Make sure the backend is running (python start_all.py), then try again.'
  }
  return 'Cannot reach the FINN server. The free hosting may be waking up — wait a few seconds and try again.'
}

function canRetryRequest(url, options) {
  const method = String(options.method || 'GET').toUpperCase()
  if (method === 'GET' || method === 'HEAD') return true
  if (method === 'POST' && /\/api\/transfers\/[^/]+\/confirm$/.test(url)) return true
  if (typeof options.body === 'string') {
    try {
      const parsed = JSON.parse(options.body)
      if (parsed && typeof parsed === 'object' && parsed.idempotency_key) return true
    } catch {
      // Not JSON; treat as non-retryable.
    }
  }
  return false
}

async function fetchWithTimeout(url, options = {}, timeoutMs = 60000) {
  const controller = new AbortController()
  const timer = setTimeout(() => controller.abort(), timeoutMs)
  try {
    return await fetch(url, {
      ...options,
      credentials: options.credentials || 'include',
      signal: options.signal || controller.signal,
    })
  } finally {
    clearTimeout(timer)
  }
}

async function safeFetch(url, options = {}) {
  try {
    return await fetchWithTimeout(url, options)
  } catch {
    if (!canRetryRequest(url, options)) throw new Error(unreachableMessage())
    // One retry covers a sleeping Render instance or a dropped mobile link.
    // Repeating is only done for reads, idempotency-keyed writes and confirm.
    await new Promise((resolve) => setTimeout(resolve, 1500))
    try {
      return await fetchWithTimeout(url, options)
    } catch {
      throw new Error(unreachableMessage())
    }
  }
}

async function request(path, body, token) {
  const response = await safeFetch(`${API_BASE_URL}${path}`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      ...authHeaders(token),
    },
    body: JSON.stringify(body),
  })
  const data = await response.json().catch(() => ({}))
  if (!response.ok) {
    // Public endpoints (login, register) can legitimately return 401 for bad
    // credentials; only treat authenticated requests as a stale session.
    if (token) ensureAuthorized(response)
    throw new Error(apiErrorMessage(data, 'The FINN server rejected the request.'))
  }
  return data
}

export const login = (email, password) => request('/api/auth/login', { email, password })
// Adapt the original PWA name field to the current FINN user schema.
export const register = ({ name, full_name, ...userData }) => request('/api/auth/register', { ...userData, full_name: full_name || name })
export const requestPasswordRecovery = (email) =>
  request('/api/auth/password-recovery/request', { email })
export const completePasswordRecovery = ({ challenge_id, challenge_token, firebase_id_token, new_password }) =>
  request('/api/auth/password-recovery/complete', {
    challenge_id,
    challenge_token,
    firebase_id_token,
    new_password,
  })
export const verifyEmail = (firebaseIdToken) =>
  request('/api/auth/verify-email', { firebase_id_token: firebaseIdToken })
// Read only assistant API. The request contains no transfer, approval or tool action fields.
export const getAssistantStatus = (token) =>
  bankingRequest('/api/assistant/status', {}, token)

export const chatWithCfoAi = (message, token, options = {}) =>
  bankingRequest('/api/assistant/chat', {
    method: 'POST',
    body: {
      message,
      ...(options.conversation_id ? { conversation_id: options.conversation_id } : {}),
    },
  }, token)

// Smart Transfer agent: the model only drafts; the customer confirms here.
export const draftSmartTransfer = (message, token) =>
  bankingRequest('/api/assistant/transfer/draft', { method: 'POST', body: { message } }, token)
export const confirmSmartTransferDraft = (draftId, token) =>
  bankingRequest(`/api/assistant/transfer/drafts/${encodeURIComponent(draftId)}/confirm`, { method: 'POST', body: {} }, token)
export const cancelSmartTransferDraft = (draftId, token) =>
  bankingRequest(`/api/assistant/transfer/drafts/${encodeURIComponent(draftId)}/cancel`, { method: 'POST', body: {} }, token)

export async function getCfoConversation(token, conversationId) {
  if (!conversationId) return null
  return bankingRequest(
    `/api/assistant/conversations/${encodeURIComponent(conversationId)}`,
    {},
    token,
  )
}

async function billflowRequest(path, token, options = {}) {
  const response = await safeFetch(`${API_BASE_URL}/api/billflow${path}`, {
    ...options,
    headers: {
      ...(options.body instanceof FormData ? {} : { 'Content-Type': 'application/json' }),
      ...authHeaders(token),
      ...options.headers,
    },
  })
  const data = await response.json().catch(() => ({}))
  if (!response.ok) {
    if (token) ensureAuthorized(response)
    throw new Error(apiErrorMessage(data, 'Could not load your bills.'))
  }
  return data
}

export const getBillflowOverview = (token) => billflowRequest('/overview', token)
export const getBillflowTransactions = (token, limit = 100) =>
  billflowRequest(`/transactions?limit=${encodeURIComponent(limit)}`, token)
export const getBillflowAnomalies = (token, types = ['all']) =>
  billflowRequest('/anomalies', token, {
    method: 'POST',
    body: JSON.stringify({ types }),
  })
export const categorizeBillflowTransactions = (token) =>
  billflowRequest('/categorize', token, { method: 'POST', body: JSON.stringify({}) })
export const importBillflowStatement = (file, token) => {
  const body = new FormData()
  body.append('file', file)
  return billflowRequest('/import', token, { method: 'POST', body })
}

/**
 * Uploaded bills: every bill gets a short id (BILL-XXXX) that the user can
 * paste into the CFO chat. Only bills uploaded here exist server-side, which
 * is what keeps chat analysis limited to in-app files.
 */
export const getBills = (token) => billflowRequest('/bills', token)
//: Monthly operating dashboard. Scoped to one bill when `billCode` is given,
//: whole ledger otherwise — the same rows the audit read, aggregated live.
export const getBusinessDashboard = (token, billCode = '', asOf = '') => {
  const params = new URLSearchParams()
  if (billCode) params.set('bill_code', billCode)
  if (asOf) params.set('as_of', asOf)
  const query = params.toString()
  return billflowRequest(`/business-dashboard${query ? `?${query}` : ''}`, token)
}
export const getBillDetail = (token, billCode, language = 'en') =>
  billflowRequest(`/bills/${encodeURIComponent(billCode)}?language=${encodeURIComponent(language)}`, token)
export const getBillReport = (token, billCode, period = 'monthly') =>
  billflowRequest(
    `/bills/${encodeURIComponent(billCode)}/report?period=${encodeURIComponent(period)}&format=json`,
    token,
  )

export async function downloadBillReport(token, billCode, period, format) {
  const response = await safeFetch(
    `${API_BASE_URL}/api/billflow/bills/${encodeURIComponent(billCode)}/report` +
      `?period=${encodeURIComponent(period)}&format=${encodeURIComponent(format)}`,
    { headers: authHeaders(token) },
  )
  if (!response.ok) {
    if (token) ensureAuthorized(response)
    const data = await response.json().catch(() => ({}))
    throw new Error(apiErrorMessage(data, 'Could not download the report.'))
  }
  const blob = await response.blob()
  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.download = `${billCode}-${period}-report.${format}`
  document.body.appendChild(link)
  link.click()
  link.remove()
  URL.revokeObjectURL(url)
}

export async function getBankSubscriptions(token) {
  const response = await safeFetch(`${API_BASE_URL}/api/banking/subscriptions`, {
    headers: authHeaders(token),
  })
  const data = await response.json().catch(() => ({}))
  if (!response.ok) {
    if (token) ensureAuthorized(response)
    throw new Error(apiErrorMessage(data, 'Could not load your subscriptions.'))
  }
  return data
}

export async function cancelBankSubscription(subscriptionId, token, reason = '') {
  const response = await safeFetch(
    `${API_BASE_URL}/api/banking/subscriptions/${encodeURIComponent(subscriptionId)}/cancel`,
    {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        ...authHeaders(token),
      },
      body: JSON.stringify(reason ? { reason } : {}),
    },
  )
  const data = await response.json().catch(() => ({}))
  if (!response.ok) {
    if (token) ensureAuthorized(response)
    throw new Error(apiErrorMessage(data, 'Could not cancel this subscription.'))
  }
  return data
}

async function contactsRequest(path, token, options = {}) {
  const response = await safeFetch(`${API_BASE_URL}/api/contacts${path}`, {
    ...options,
    headers: {
      ...(options.body ? { 'Content-Type': 'application/json' } : {}),
      ...authHeaders(token),
      ...options.headers,
    },
  })
  if (response.status === 204) return null
  const data = await response.json().catch(() => ({}))
  if (!response.ok) {
    if (token) ensureAuthorized(response)
    const message = apiErrorMessage(data, '')
    if (response.status === 404 && message === 'Not Found') {
      throw new Error('Contacts service not available. Restart the backend, then refresh this page.')
    }
    throw new Error(message || 'Could not load your contacts.')
  }
  return data
}

export const getContacts = (token) => contactsRequest('', token)
export const searchContactCustomers = (name, token) =>
  contactsRequest(`/search?name=${encodeURIComponent(name)}`, token)
export const addContact = (customerId, token) =>
  contactsRequest('', token, {
    method: 'POST',
    body: JSON.stringify({ customer_id: customerId }),
  })
export const addContactByUserId = (userId, token) =>
  contactsRequest('/by-user-id', token, {
    method: 'POST',
    body: JSON.stringify({ user_id: userId }),
  })
export const previewContactByUserId = (userId, token) =>
  contactsRequest('/by-user-id/preview', token, {
    method: 'POST',
    body: JSON.stringify({ user_id: userId }),
  })
export const removeContact = (customerId, token) =>
  contactsRequest(`/${encodeURIComponent(customerId)}`, token, { method: 'DELETE' })


async function bankingRequest(path, options = {}, token = null) {
  const response = await safeFetch(`${API_BASE_URL}${path}`, {
    ...options,
    headers: {
      ...(options.body && !(options.body instanceof FormData) ? { 'Content-Type': 'application/json' } : {}),
      ...authHeaders(token),
      ...options.headers,
    },
    body: options.body && typeof options.body !== 'string' && !(options.body instanceof FormData)
      ? JSON.stringify(options.body) : options.body,
  })
  if (response.status === 204) return null
  const data = await response.json().catch(() => ({}))
  if (!response.ok) {
    if (token) ensureAuthorized(response)
    throw new Error(apiErrorMessage(data, 'The FINN banking service rejected the request.'))
  }
  return data
}

export const completeOperationVerification = (payload) =>
  request('/api/verification/complete', payload)

export const adminRequest = (path, token, options = {}) =>
  bankingRequest(`/api/admin${path}`, options, token)

export const getCurrentUser = () => bankingRequest('/api/auth/me')
export const logout = () => bankingRequest('/api/auth/logout', { method: 'POST' })
export const getAccounts = (token) => bankingRequest('/api/accounts', {}, token)
export const getAccountTransactions = (accountId, token, page = 1, pageSize = 50) =>
  bankingRequest(`/api/accounts/${encodeURIComponent(accountId)}/transactions?page=${page}&page_size=${pageSize}`, {}, token)
export const getAccountPaymentQr = (accountId, token) =>
  bankingRequest(`/api/accounts/${encodeURIComponent(accountId)}/payment-qr`, {}, token)
export const prepareTransfer = (payload, token) =>
  bankingRequest('/api/transfers/prepare', { method: 'POST', body: payload }, token)
export const confirmTransfer = (transferId, payload = {}, token) =>
  bankingRequest(`/api/transfers/${encodeURIComponent(transferId)}/confirm`, { method: 'POST', body: payload }, token)
export const getDeposits = (token) => bankingRequest('/api/deposits', {}, token)
export const getDeposit = (depositId, token) =>
  bankingRequest(`/api/deposits/${encodeURIComponent(depositId)}`, {}, token)
export const createDeposit = (payload, token) =>
  bankingRequest('/api/deposits', { method: 'POST', body: payload }, token)
export const getBeneficiaries = (token) => bankingRequest('/api/beneficiaries', {}, token)
export const prepareBeneficiary = (payload, token) =>
  bankingRequest('/api/beneficiaries/prepare', { method: 'POST', body: payload }, token)
export const deleteBeneficiary = (beneficiaryId, token) =>
  bankingRequest(`/api/beneficiaries/${encodeURIComponent(beneficiaryId)}`, { method: 'DELETE' }, token)
export const updateBeneficiary = (beneficiaryId, payload, token) =>
  bankingRequest(`/api/beneficiaries/${encodeURIComponent(beneficiaryId)}`, { method: 'PUT', body: payload }, token)
export const updateProfile = (payload, token) =>
  bankingRequest('/api/auth/me', { method: 'PUT', body: payload }, token)
export const changePassword = (payload, token) =>
  bankingRequest('/api/auth/change-password', { method: 'POST', body: payload }, token)
export const getNotifications = (token) => bankingRequest('/api/notifications', {}, token)
export const markNotificationRead = (notificationId, token) =>
  bankingRequest(`/api/notifications/${encodeURIComponent(notificationId)}/read`, { method: 'POST', body: {} }, token)

export async function downloadAccountStatement(accountId, token) {
  const response = await safeFetch(`${API_BASE_URL}/api/accounts/${encodeURIComponent(accountId)}/statement.csv`, {
    headers: authHeaders(token),
  })
  if (!response.ok) {
    const data = await response.json().catch(() => ({}))
    if (token) ensureAuthorized(response)
    throw new Error(apiErrorMessage(data, 'Could not download the account statement.'))
  }
  const blob = await response.blob()
  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.download = 'finn-account-statement.csv'
  document.body.appendChild(link)
  link.click()
  link.remove()
  URL.revokeObjectURL(url)
}

export async function getDemoBankData(token, count = 10) {
  // Preserve the original PWA view model while sourcing all account and
  // transaction values from the current PostgreSQL banking API.
  const accountResult = await getAccounts(token)
  const accounts = (accountResult.items || []).map((account) => ({
    id: account.id,
    accountNumber: account.account_number,
    accountType: account.account_type,
    balance: account.balance,
    availableBalance: account.available_balance ?? account.balance,
    pendingDeposits: account.pending_deposits ?? 0,
    currency: account.currency,
    status: account.status,
    dailyLimit: account.daily_limit,
  }))
  const histories = await Promise.all(accounts.map((account) =>
    getAccountTransactions(account.id, token, 1, Math.min(Math.max(count, 1), 100))
  ))
  const transactions = histories.flatMap((history) => history.items || [])
    .map((transaction) => ({
      id: transaction.id,
      amount: transaction.direction === 'debit'
        ? -Math.abs(Number(transaction.amount))
        : Math.abs(Number(transaction.amount)),
      currency: transaction.currency,
      description: transaction.description,
      date: transaction.created_at,
      reference: transaction.reference,
      accountId: transaction.account_id,
    }))
    .sort((a, b) => new Date(b.date).getTime() - new Date(a.date).getTime())
  return {
    accounts: { items: accounts },
    transactions: { items: transactions },
    cards: { items: [] },
  }
}

export const getKycStatus = (token) => bankingRequest('/api/kyc/status', {}, token)
export const startKyc = (token) => bankingRequest('/api/kyc/start', { method: 'POST', body: {} }, token)
