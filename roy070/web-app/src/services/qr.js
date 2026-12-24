import QRCode from 'qrcode'
import jsQR from 'jsqr'

const ACCOUNT_NUMBER = /^\d{6,24}$/

export function buildPaymentPayload(accountNumber) {
  return `finn://pay?account=${encodeURIComponent(String(accountNumber).trim())}`
}

/**
 * Parse a scanned QR payload into a FINN account number. The QR is untrusted
 * input: it only prefills the destination field, and the backend still
 * validates the account on transfer preparation.
 */
export function parsePaymentPayload(raw) {
  const text = String(raw || '').trim()
  if (!text) return null

  if (ACCOUNT_NUMBER.test(text)) return { accountNumber: text }

  if (text.startsWith('{')) {
    try {
      const data = JSON.parse(text)
      const candidate = data.account_number || data.accountNumber || data.account
      if (ACCOUNT_NUMBER.test(String(candidate || '').trim())) {
        return { accountNumber: String(candidate).trim() }
      }
    } catch {
      return null
    }
  }

  try {
    const url = new URL(text)
    const candidate = url.searchParams.get('account') || url.searchParams.get('account_number')
    if (ACCOUNT_NUMBER.test(String(candidate || '').trim())) {
      return { accountNumber: String(candidate).trim() }
    }
  } catch {
    // Fall through to pattern matching.
  }

  const match = text.match(/(?:account|acct)[=:]\s*(\d{6,24})/i)
  if (match) return { accountNumber: match[1] }

  return null
}

export function generateQrDataUrl(text, options = {}) {
  return QRCode.toDataURL(text, {
    errorCorrectionLevel: 'M',
    margin: 1,
    width: 260,
    color: { dark: '#0b0b0b', light: '#ffffff' },
    ...options,
  })
}

export function decodeQrFromImageData(imageData) {
  const result = jsQR(imageData.data, imageData.width, imageData.height)
  return result?.data || ''
}

export function decodeQrFromCanvas(canvas) {
  const context = canvas.getContext('2d', { willReadFrequently: true })
  if (!context) return ''
  const imageData = context.getImageData(0, 0, canvas.width, canvas.height)
  return decodeQrFromImageData(imageData)
}
