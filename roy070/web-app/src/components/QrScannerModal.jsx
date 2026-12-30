import { useEffect, useRef, useState } from 'react'
import { Camera, Image as ImageIcon, Loader2 } from 'lucide-react'
import { useLanguage } from '../context/LanguageContext.jsx'
import { decodeQrFromCanvas } from '../services/qr.js'

function cameraErrorMessage(err, t) {
  const name = err?.name || ''
  if (name === 'NotAllowedError' || name === 'SecurityError') {
    return t('Camera permission was denied. Allow camera access or upload a QR image instead.')
  }
  if (name === 'NotFoundError' || name === 'OverconstrainedError') {
    return t('No camera was found on this device. Upload a QR image instead.')
  }
  if (name === 'NotReadableError') {
    return t('The camera is in use by another app. Close it and try again.')
  }
  return t('Could not start the camera. Upload a QR image instead.')
}

export default function QrScannerModal({ onClose, onResult }) {
  const { t } = useLanguage()
  const videoRef = useRef(null)
  const canvasRef = useRef(null)
  const streamRef = useRef(null)
  const timerRef = useRef(null)
  const handledRef = useRef(false)
  const onResultRef = useRef(onResult)
  const onCloseRef = useRef(onClose)
  const tRef = useRef(t)
  const [ready, setReady] = useState(false)
  const [error, setError] = useState('')
  const [uploadError, setUploadError] = useState('')
  onResultRef.current = onResult
  onCloseRef.current = onClose
  tRef.current = t

  useEffect(() => {
    let cancelled = false
    let detector = null

    function stopCamera() {
      if (timerRef.current) {
        window.clearTimeout(timerRef.current)
        timerRef.current = null
      }
      if (streamRef.current) {
        streamRef.current.getTracks().forEach((track) => track.stop())
        streamRef.current = null
      }
      if (videoRef.current) videoRef.current.srcObject = null
    }

    function finish(rawValue) {
      if (handledRef.current) return
      handledRef.current = true
      stopCamera()
      onResultRef.current?.(rawValue)
    }

    async function tick() {
      if (cancelled || handledRef.current) return
      const video = videoRef.current
      const canvas = canvasRef.current
      if (!video || !canvas) return
      if (video.readyState >= 2 && video.videoWidth > 0) {
        if (detector) {
          try {
            const codes = await detector.detect(video)
            const value = codes?.[0]?.rawValue
            if (value) {
              finish(value)
              return
            }
          } catch {
            // Fall through to jsQR on the next tick.
          }
        } else {
          const maxWidth = 640
          const scale = Math.min(1, maxWidth / video.videoWidth)
          canvas.width = Math.max(1, Math.round(video.videoWidth * scale))
          canvas.height = Math.max(1, Math.round(video.videoHeight * scale))
          const context = canvas.getContext('2d', { willReadFrequently: true })
          if (context) {
            context.drawImage(video, 0, 0, canvas.width, canvas.height)
            const value = decodeQrFromCanvas(canvas)
            if (value) {
              finish(value)
              return
            }
          }
        }
      }
      timerRef.current = window.setTimeout(tick, detector ? 220 : 260)
    }

    async function start() {
      if (!navigator.mediaDevices?.getUserMedia) {
        if (!cancelled) setError(tRef.current('Camera access is not supported in this browser. Upload a QR image instead.'))
        return
      }
      if (window.isSecureContext === false) {
        if (!cancelled) setError(tRef.current('Camera access requires HTTPS. Open the hosted site or upload a QR image.'))
        return
      }
      try {
        const stream = await navigator.mediaDevices.getUserMedia({
          video: { facingMode: { ideal: 'environment' } },
          audio: false,
        })
        if (cancelled || handledRef.current) {
          stream.getTracks().forEach((track) => track.stop())
          return
        }
        streamRef.current = stream
        const video = videoRef.current
        if (video) {
          video.srcObject = stream
          await video.play().catch(() => {})
        }
        try {
          if ('BarcodeDetector' in window) {
            const formats = await window.BarcodeDetector.getSupportedFormats?.()
            if (!formats || formats.includes('qr_code')) {
              detector = new window.BarcodeDetector({ formats: ['qr_code'] })
            }
          }
        } catch {
          detector = null
        }
        if (!cancelled) setReady(true)
        tick()
      } catch (err) {
        if (!cancelled) setError(cameraErrorMessage(err, tRef.current))
      }
    }

    start()
    return () => {
      cancelled = true
      stopCamera()
    }
  }, [])

  async function handleFile(event) {
    const file = event.target.files?.[0]
    event.target.value = ''
    if (!file) return
    setUploadError('')
    try {
      const bitmapUrl = URL.createObjectURL(file)
      try {
        const image = new Image()
        await new Promise((resolve, reject) => {
          image.onload = resolve
          image.onerror = reject
          image.src = bitmapUrl
        })
        const canvas = canvasRef.current
        if (!canvas) throw new Error('no canvas')
        const maxSide = 900
        const scale = Math.min(1, maxSide / Math.max(image.naturalWidth, image.naturalHeight))
        canvas.width = Math.max(1, Math.round(image.naturalWidth * scale))
        canvas.height = Math.max(1, Math.round(image.naturalHeight * scale))
        const context = canvas.getContext('2d', { willReadFrequently: true })
        context.drawImage(image, 0, 0, canvas.width, canvas.height)
        const value = decodeQrFromCanvas(canvas)
        if (value) {
          if (streamRef.current) {
            streamRef.current.getTracks().forEach((track) => track.stop())
            streamRef.current = null
          }
          if (timerRef.current) window.clearTimeout(timerRef.current)
          handledRef.current = true
          onResultRef.current?.(value)
          return
        }
      } finally {
        URL.revokeObjectURL(bitmapUrl)
      }
      setUploadError(t('No QR code was found in that image.'))
    } catch {
      setUploadError(t('Could not read that image.'))
    }
  }

  return <div className="recipient-modal-backdrop" onMouseDown={(event) => {
    if (event.target === event.currentTarget) onClose()
  }}>
    <section className="recipient-modal qr-modal" role="dialog" aria-modal="true" aria-labelledby="qr-scan-title">
      <div className="recipient-modal-heading">
        <h2 id="qr-scan-title">{t('Scan QR code')}</h2>
        <button type="button" className="recipient-modal-close" onClick={onClose} aria-label={t('Close')}>×</button>
      </div>
      <div className="qr-scanner-stage">
        <video ref={videoRef} className="qr-scanner-video" playsInline muted autoPlay />
        {!ready && !error && <div className="qr-scanner-overlay"><Loader2 className="spin" size={20}/><span>{t('Starting camera…')}</span></div>}
        {error && <div className="qr-scanner-overlay qr-scanner-error" role="alert"><Camera size={20}/><span>{error}</span></div>}
        {ready && !error && <div className="qr-scanner-frame" aria-hidden="true" />}
      </div>
      <canvas ref={canvasRef} className="qr-scanner-canvas" aria-hidden="true" />
      <p className="recipient-modal-hint">{t('Point the camera at a FINN payment QR code. The destination account number fills in automatically; you still review and confirm the transfer.')}</p>
      {uploadError && <p className="contacts-feedback contacts-error" role="alert">{uploadError}</p>}
      <label className="recipient-modal-secondary qr-upload-button">
        <ImageIcon size={16}/><span>{t('Upload QR image')}</span>
        <input type="file" accept="image/*" onChange={handleFile} hidden/>
      </label>
    </section>
  </div>
}
