const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL || '').replace(/\/$/, '').replace(/\/api$/, '')

function apiErrorMessage(data, fallback) {
  if (data && typeof data === 'object') {
    const detail = data.detail
    if (Array.isArray(detail)) {
      const joined = detail.map((item) => item && item.msg).filter(Boolean).join(', ')
      if (joined) return joined
    } else if (typeof detail === 'string' && detail) {
      return detail
    }
    if (data.message) return data.message
  }
  return fallback
}

async function proxyRequest(path, body) {
  let response
  try {
    response = await fetch(`${API_BASE_URL}/api/firebase${path}`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', Accept: 'application/json' },
      credentials: 'include',
      body: JSON.stringify(body),
    })
  } catch {
    throw new Error('Cannot reach the FINN server. Check your connection and try again.')
  }
  const data = await response.json().catch(() => ({}))
  if (!response.ok) {
    throw new Error(apiErrorMessage(data, 'Firebase email-link request failed.'))
  }
  return data
}

function readEmailLink(url) {
  const parsed = new URL(url, window.location.origin)
  return {
    oobCode: parsed.searchParams.get('oobCode') || parsed.searchParams.get('oob_code') || '',
    mode: parsed.searchParams.get('mode') || '',
  }
}

export async function sendEmailLink(email, continueUrl) {
  return proxyRequest('/email-link/send', {
    email,
    continue_url: continueUrl,
  })
}

export function isEmailSignInLink(url = window.location.href) {
  const { oobCode, mode } = readEmailLink(url)
  return Boolean(oobCode) && mode === 'signIn'
}

export async function finishEmailLink(email, url = window.location.href) {
  const { oobCode } = readEmailLink(url)
  if (!oobCode) {
    throw new Error('This is not a valid FINN email sign-in link. Request a new link.')
  }
  const data = await proxyRequest('/email-link/exchange', {
    email,
    oob_code: oobCode,
  })
  const idToken = data.firebase_id_token
  if (!idToken) throw new Error('Firebase did not return an identity token.')
  return { user: { getIdToken: async () => idToken } }
}

export async function currentFirebaseIdToken() {
  throw new Error('Complete the Firebase email link before continuing.')
}

export async function clearFirebaseSession() {
  // Firebase sessions now live only on the server-side exchange path.
}
