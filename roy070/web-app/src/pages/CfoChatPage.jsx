import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { ArrowLeftRight, Bot, Check, FileSearch, Loader2, Plus, Repeat2, Send, ShieldCheck, Sparkles, X } from 'lucide-react'
import { useAuth } from '../context/AuthContext.jsx'
import { useLanguage } from '../context/LanguageContext.jsx'
import { cancelSmartTransferDraft, chatWithCfoAi, confirmSmartTransferDraft, draftSmartTransfer, getAssistantStatus, getCfoConversation } from '../services/api.js'
import { refreshDemoBankData } from '../services/useDemoBankData.js'

const suggestions = [
  { label: 'Review my balances', prompt: 'Summarize my current account balances. Keep different currencies separate.', icon: Bot },
  { label: 'Review my spending', prompt: 'Summarize my recent outgoing transactions and group them by category and currency.', icon: FileSearch },
  { label: 'Find recurring charges', prompt: 'Review the uploaded statement rows and explain which outgoing payments may be recurring. State that these are estimates.', icon: Repeat2 },
  { label: 'Send money with agent', prompt: 'send ¥50 to Bob', icon: ArrowLeftRight },
]

function formatMessageTime(value, language) {
  const date = value instanceof Date ? value : new Date(value)
  if (Number.isNaN(date.getTime())) return ''
  return new Intl.DateTimeFormat(language === 'zh' ? 'zh-CN' : 'en', {
    hour: 'numeric',
    minute: '2-digit',
  }).format(date)
}

function createMessageId() {
  if (globalThis.crypto?.randomUUID) return globalThis.crypto.randomUUID()
  return `${Date.now()}-${Math.random().toString(16).slice(2)}`
}

function loadConversationId(key) {
  if (!key) return null
  try {
    return localStorage.getItem(key) || null
  } catch {
    return null
  }
}

function saveConversationId(key, id) {
  if (!key) return
  try {
    if (id) localStorage.setItem(key, id)
    else localStorage.removeItem(key)
  } catch {
    // The conversation is still stored on the server when browser storage is unavailable.
  }
}

function messageFromServer(message) {
  return {
    id: message.id || createMessageId(),
    role: message.role,
    text: message.content,
    timestamp: message.created_at || new Date().toISOString(),
  }
}

export default function CfoChatPage({ isActive = true, onNotice }) {
  const { token, user } = useAuth()
  const { t, language } = useLanguage()
  const userKey = user?.id || user?.user_id || user?.email || 'customer'
  const conversationKey = useMemo(
    () => `finn-read-only-assistant:${encodeURIComponent(userKey)}`,
    [userKey],
  )
  const [conversationId, setConversationId] = useState(() => loadConversationId(conversationKey))
  const [conversationOwner, setConversationOwner] = useState(conversationKey)
  const [messages, setMessages] = useState([])
  const [draft, setDraft] = useState('')
  const [sending, setSending] = useState(false)
  const [loadingHistory, setLoadingHistory] = useState(false)
  const [assistantStatus, setAssistantStatus] = useState({
    loading: true,
    configured: false,
    available: false,
    message: 'Checking the AI model connection…',
    read_only: true,
  })
  const [statusError, setStatusError] = useState('')
  const [draftCard, setDraftCard] = useState(null)
  const [agentBusy, setAgentBusy] = useState(false)
  const [agentError, setAgentError] = useState('')
  const threadRef = useRef(null)
  const welcomeTime = useMemo(() => new Date(), [])

  const refreshStatus = useCallback(async () => {
    setStatusError('')
    setAssistantStatus((current) => ({ ...current, loading: true }))
    try {
      const status = await getAssistantStatus(token)
      setAssistantStatus({ loading: false, ...status })
    } catch (error) {
      setAssistantStatus({
        loading: false,
        configured: false,
        available: false,
        read_only: true,
        message: error.message || 'Could not check the AI model.',
      })
      setStatusError(error.message || 'Could not check the AI model.')
    }
  }, [token])

  useEffect(() => {
    if (!isActive || !token) return undefined
    let active = true
    getAssistantStatus(token)
      .then((status) => {
        if (active) {
          setStatusError('')
          setAssistantStatus({ loading: false, ...status })
        }
      })
      .catch((error) => {
        if (active) {
          setAssistantStatus({
            loading: false,
            configured: false,
            available: false,
            read_only: true,
            message: error.message || 'Could not check the AI model.',
          })
          setStatusError(error.message || 'Could not check the AI model.')
        }
      })
    return () => { active = false }
  }, [isActive, token])

  useEffect(() => {
    if (conversationOwner === conversationKey) return
    setConversationOwner(conversationKey)
    setConversationId(loadConversationId(conversationKey))
    setMessages([])
  }, [conversationKey, conversationOwner])

  useEffect(() => {
    if (!isActive || !token || !conversationId) {
      setMessages([])
      return undefined
    }
    let active = true
    setLoadingHistory(true)
    getCfoConversation(token, conversationId)
      .then((result) => {
        if (!active || !result) return
        setMessages((result.messages || []).map(messageFromServer))
      })
      .catch((error) => {
        if (!active) return
        if (error.message?.includes('Conversation not found')) {
          setConversationId(null)
          saveConversationId(conversationKey, null)
          setMessages([])
        } else {
          setStatusError(error.message || 'Could not load the conversation.')
        }
      })
      .finally(() => {
        if (active) setLoadingHistory(false)
      })
    return () => { active = false }
  }, [isActive, token, conversationId, conversationKey])

  useEffect(() => {
    if (isActive && threadRef.current) {
      threadRef.current.scrollTo({ top: threadRef.current.scrollHeight, behavior: 'smooth' })
    }
  }, [messages, isActive, sending])

  function updateDraft(event) {
    const value = event.target.value
    setDraft(value)
    event.target.style.height = 'auto'
    event.target.style.height = `${Math.min(event.target.scrollHeight, 112)}px`
  }

  function startPrompt(prompt) {
    setDraft(t(prompt))
    const input = document.querySelector('.chat-composer textarea')
    if (input) {
      input.style.height = 'auto'
      input.style.height = `${Math.min(input.scrollHeight, 112)}px`
      input.focus()
    }
  }

  function newConversation() {
    setConversationId(null)
    saveConversationId(conversationKey, null)
    setMessages([])
    setDraft('')
    setStatusError('')
  }


  function looksLikeTransfer(text) {
    return /(?:transfer|send|pay|转账|转给|打款|付给|支付给|向.{0,20}转)/i.test(text)
  }

  function appendAssistantText(text) {
    setMessages((current) => [...current, {
      id: createMessageId(), role: 'assistant', text, timestamp: new Date().toISOString(),
    }])
  }

  async function confirmDraft() {
    if (!draftCard) return
    setAgentBusy(true)
    setAgentError('')
    try {
      const result = await confirmSmartTransferDraft(draftCard.draft_id, token)
      if (result.status === 'verification_required') {
        const url = new URL('/verify-operation', window.location.origin)
        url.searchParams.set('type', 'transfer')
        url.searchParams.set('transfer_id', result.transfer_id)
        url.searchParams.set('target_id', result.transfer_id)
        url.searchParams.set('challenge_id', result.challenge_id)
        url.searchParams.set('challenge_token', result.challenge_token)
        url.searchParams.set('email', result.email || user?.email || '')
        url.searchParams.set('return_url', window.location.origin)
        setDraftCard(null)
        window.location.assign(url.toString())
        return
      }
      appendAssistantText(result.message || t('Smart Transfer completed.'))
      setDraftCard(null)
      refreshDemoBankData()
      if (onNotice) onNotice(t('Smart Transfer completed.'))
    } catch (error) {
      setAgentError(error.message || t('Could not confirm this transfer draft.'))
    } finally {
      setAgentBusy(false)
    }
  }

  async function cancelDraft() {
    if (!draftCard) return
    setAgentBusy(true)
    setAgentError('')
    try {
      const result = await cancelSmartTransferDraft(draftCard.draft_id, token)
      appendAssistantText(result.message || t('Transfer draft cancelled.'))
      setDraftCard(null)
    } catch (error) {
      setAgentError(error.message || t('Could not cancel this transfer draft.'))
    } finally {
      setAgentBusy(false)
    }
  }

  async function submitMessage(event) {
    event.preventDefault()
    const text = draft.trim()
    if (!text || sending) return
    if (!assistantStatus.available) {
      setStatusError(t('The AI model is not available. Wait a moment, then refresh the status. If it persists, configure AI_BASE_URL, AI_MODEL and AI_API_KEY.'))
      return
    }

    const userMessage = {
      id: createMessageId(),
      role: 'user',
      text,
      timestamp: new Date().toISOString(),
    }
    setMessages((current) => [...current, userMessage])
    setDraft('')
    const input = event.currentTarget.querySelector('textarea')
    if (input) input.style.height = '38px'
    setSending(true)
    setStatusError('')
    if (looksLikeTransfer(text) && !draftCard) {
      try {
        const result = await draftSmartTransfer(text, token)
        appendAssistantText(result.message || t('FINN drafted a transfer for your confirmation.'))
        setDraftCard(result)
        setAgentError('')
      } catch (error) {
        appendAssistantText(error.message || t('FINN could not draft that transfer.'))
      } finally {
        setSending(false)
      }
      return
    }
    try {
      const result = await chatWithCfoAi(text, token, {
        ...(conversationId ? { conversation_id: conversationId } : {}),
      })
      if (result.conversation_id) {
        setConversationId(result.conversation_id)
        saveConversationId(conversationKey, result.conversation_id)
      }
      setMessages((current) => [...current, {
        id: createMessageId(),
        role: 'assistant',
        text: result.message || t('The AI model returned an empty answer.'),
        timestamp: result.created_at || new Date().toISOString(),
      }])
    } catch (error) {
      setMessages((current) => [...current, {
        id: createMessageId(),
        role: 'assistant',
        text: error.message || t('I could not reach the FINN AI service.'),
        timestamp: new Date().toISOString(),
      }])
    } finally {
      setSending(false)
    }
  }

  const unavailableMessage = assistantStatus.message || statusError

  return <section className="chat-page">
    <div className="chat-thread" ref={threadRef}>
      <div className="chat-thread-content">
        <div className="suggestion-intro"><Sparkles size={14}/><span>{t('ASK FINN ABOUT YOUR OWN ACCOUNT DATA')}</span></div>
        <div className="chat-suggestions">
          {suggestions.map(({ label, prompt, icon: Icon }) => <button
            className="suggestion-card"
            key={label}
            type="button"
            onClick={() => startPrompt(prompt)}
            disabled={!assistantStatus.available || sending}
          >
            <span><Icon size={17}/></span><b>{t(label)}</b><i>↗</i>
          </button>)}
        </div>

        <div className="chat-welcome">
          <time className="message-time">{t('FINN AI')} · {formatMessageTime(welcomeTime, language)}</time>
          <div className="welcome-bubble">
            <p>{t('I can explain your FINN balances, recent transactions and uploaded statement records. I only read your own account data. I cannot move money, approve payments or cancel subscriptions.')}</p>
            <p className="chat-read-only-note">{t('Read only assistant · Hosted AI model · Synthetic account data')}</p>
          </div>
        </div>

        {assistantStatus.loading && <div className="chat-welcome assistant-message" role="status">
          <span className="message-time">{t('FINN AI')}</span>
          <div className="welcome-bubble"><p>{t('Checking AI model availability…')}</p></div>
        </div>}

        {!assistantStatus.loading && !assistantStatus.available && <div className="chat-welcome assistant-message">
          <span className="message-time">{t('AI MODEL STATUS')}</span>
          <div className="welcome-bubble">
            <p>{unavailableMessage || t('FINN AI is not configured.')}</p>
            <p>{t('To enable this feature, set AI_BASE_URL, AI_MODEL and AI_API_KEY for an OpenAI-compatible provider (for example NVIDIA NIM), then restart the backend.')}</p>
            <button type="button" className="chat-status-refresh" onClick={refreshStatus}>{t('Check again')}</button>
          </div>
        </div>}

        {loadingHistory && <div className="chat-welcome assistant-message" role="status">
          <span className="message-time">{t('FINN AI')}</span>
          <div className="welcome-bubble"><p>{t('Loading your conversation…')}</p></div>
        </div>}

        {messages.map((message) => message.role === 'user'
          ? <div className="user-message" key={message.id}>
              <time className="message-time user-message-time">{formatMessageTime(message.timestamp, language)}</time>
              <span>{message.text}</span>
            </div>
          : <div className="chat-welcome assistant-message" key={message.id}>
              <time className="message-time">{t('FINN AI')} · {formatMessageTime(message.timestamp, language)}</time>
              <div className="welcome-bubble"><p>{message.text}</p></div>
            </div>
        )}

        {draftCard && <div className="agent-transfer-card" role="group" aria-label={t('Smart Transfer draft')}>
          <div className="agent-transfer-head"><ShieldCheck size={16}/><b>{t('SMART TRANSFER DRAFT')}</b><span>{t('NOT SENT')}</span></div>
          <p className="agent-transfer-message">{draftCard.message}</p>
          <dl className="agent-transfer-details">
            <div><dt>{t('From')}</dt><dd>{draftCard.source?.account_type} · {draftCard.source?.masked_account}</dd></div>
            <div><dt>{t('To')}</dt><dd>{draftCard.destination?.recipient} · {draftCard.destination?.masked_account}</dd></div>
            <div><dt>{t('Amount')}</dt><dd>{draftCard.amount} {draftCard.currency}</dd></div>
            {draftCard.requires_verification && <div><dt>{t('Verification')}</dt><dd>{t('Email link required on confirmation')}</dd></div>}
          </dl>
          {agentError && <p className="agent-transfer-error" role="alert">{agentError}</p>}
          <div className="agent-transfer-actions">
            <button type="button" className="agent-transfer-confirm" onClick={confirmDraft} disabled={agentBusy}>
              {agentBusy ? <Loader2 className="spin" size={15}/> : <Check size={15}/>}<span>{t('Confirm transfer')}</span>
            </button>
            <button type="button" className="agent-transfer-cancel" onClick={cancelDraft} disabled={agentBusy}>
              <X size={15}/><span>{t('Cancel')}</span>
            </button>
          </div>
          <small>{t('FINN AI only drafted this transfer. Nothing moves until you confirm here.')}</small>
        </div>}

        {sending && <div className="chat-welcome assistant-message" role="status">
          <span className="message-time">{t('FINN AI')} · {t('THINKING')}</span>
          <div className="welcome-bubble"><p>{t('Checking your account data…')}</p></div>
        </div>}
      </div>
    </div>

    <div className="chat-session-tools">
      <button type="button" className="chat-new-session" onClick={newConversation} disabled={sending || loadingHistory}>
        <Plus size={14}/><span>{t('New chat')}</span>
      </button>
      <span>{t('Your messages are stored in your FINN account. Only you can view this conversation.')}</span>
    </div>

    <form className="chat-composer" onSubmit={submitMessage}>
      <textarea
        rows="1"
        value={draft}
        onChange={updateDraft}
        placeholder={t('Ask FINN about your accounts…')}
        aria-label={t('Message FINN AI')}
        disabled={sending || !assistantStatus.available}
      />
      <button type="submit" disabled={!draft.trim() || sending || !assistantStatus.available} aria-label={t('Send message')}>
        <Send size={17}/>
      </button>
    </form>
  </section>
}
