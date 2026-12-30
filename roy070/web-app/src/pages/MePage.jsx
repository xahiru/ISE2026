import { useEffect, useState } from 'react'
import { ChevronRight, Copy, FileText, KeyRound, Repeat2, Wallet, ShieldCheck, SlidersHorizontal, LogOut, X } from 'lucide-react'
import { useLanguage } from '../context/LanguageContext.jsx'
import { useAuth } from '../context/AuthContext.jsx'
import { changePassword } from '../services/api.js'

const menuSections = [
  [
    { id: 'bills-analysis', label: 'Bills', icon: FileText },
    { id: 'subscriptions', label: 'Subscriptions', icon: Repeat2 },
  ],
  [
    { id: 'currency', label: 'Display currency', icon: Wallet, value: 'CNY' },
  ],
  [
    { id: 'password', label: 'Change password', icon: KeyRound },
    { id: 'parameters', label: 'Parameters', icon: SlidersHorizontal },
  ],
]

export default function MePage({ onNotice, onNavigate, user, onSignOut }) {
  const { t } = useLanguage()
  const { updateProfile } = useAuth()
  const [editingProfile, setEditingProfile] = useState(false)
  const [fullName, setFullName] = useState(user?.full_name || user?.company_name || '')
  const [phone, setPhone] = useState(user?.phone || '')
  const [savingProfile, setSavingProfile] = useState(false)
  const [profileError, setProfileError] = useState('')
  const [changingPassword, setChangingPassword] = useState(false)
  const [currentPassword, setCurrentPassword] = useState('')
  const [newPassword, setNewPassword] = useState('')
  const [savingPassword, setSavingPassword] = useState(false)
  const [passwordError, setPasswordError] = useState('')

  useEffect(() => {
    setFullName(user?.full_name || user?.company_name || '')
    setPhone(user?.phone || '')
  }, [user])

  function copyUserIdWithFallback() {
    const field = document.createElement('textarea')
    field.value = user.user_id
    field.setAttribute('readonly', '')
    field.setAttribute('aria-hidden', 'true')
    field.style.position = 'fixed'
    field.style.top = '0'
    field.style.left = '0'
    field.style.width = '1px'
    field.style.height = '1px'
    field.style.padding = '0'
    field.style.border = '0'
    field.style.opacity = '0'
    field.style.fontSize = '16px'
    document.body.appendChild(field)
    field.focus()
    field.select()
    field.setSelectionRange(0, field.value.length)

    try {
      return document.execCommand('copy')
    } finally {
      field.remove()
    }
  }

  async function copyUserId() {
    if (!user?.user_id) return

    try {
      if (navigator.clipboard?.writeText) {
        try {
          await navigator.clipboard.writeText(user.user_id)
          onNotice(t('FINN ID copied.'))
          return
        } catch {
          // Mobile browsers may expose the Clipboard API but reject it outside a secure context.
        }
      }
      if (!copyUserIdWithFallback()) throw new Error('Clipboard copy was rejected.')
      onNotice(t('FINN ID copied.'))
    } catch {
      onNotice(t('Could not copy your FINN ID.'))
    }
  }

  async function saveProfile(event) {
    event.preventDefault()
    setSavingProfile(true)
    setProfileError('')
    try {
      await updateProfile({
        full_name: fullName.trim(),
        phone: phone.trim() || null,
      })
      setEditingProfile(false)
      onNotice(t('Profile updated.'))
    } catch (err) {
      setProfileError(err.message || t('Could not update your profile.'))
    } finally {
      setSavingProfile(false)
    }
  }

  async function submitPasswordChange(event) {
    event.preventDefault()
    setSavingPassword(true)
    setPasswordError('')
    try {
      await changePassword({ current_password: currentPassword, new_password: newPassword })
      setCurrentPassword('')
      setNewPassword('')
      setChangingPassword(false)
      onNotice(t('Password changed.'))
    } catch (err) {
      setPasswordError(err.message || t('Could not change your password.'))
    } finally {
      setSavingPassword(false)
    }
  }

  function handleMenu(id, label) {
    if (id === 'admin') {
      onNavigate('admin')
      return
    }
    if (id === 'password') {
      setChangingPassword(true)
      setPasswordError('')
      return
    }
    if (['parameters', 'bills-analysis', 'subscriptions'].includes(id)) onNavigate(id)
    else onNotice(t(id === 'currency' ? 'Chinese Yuan (CNY) is selected.' : `${label} is ready to connect.`))
  }

  const menuGroups = user?.role === 'admin'
    ? [...menuSections, [{ id: 'admin', label: 'Administration', icon: ShieldCheck }]]
    : menuSections

  return <section className="me-screen">
    <button className="me-profile" type="button" onClick={() => { setEditingProfile((open) => !open); setProfileError('') }}>
      <span className="me-profile-avatar">{(user?.full_name || user?.company_name || user?.email || 'F').slice(0, 1).toUpperCase()}</span>
      <span className="me-profile-copy"><b>{user?.full_name || user?.company_name || t('Your profile')}</b><small>{user?.email || user?.user_id}</small></span>
      <ChevronRight size={17}/>
    </button>
    {editingProfile && <section className="contacts-card me-profile-editor">
      <div className="section-heading"><div><p className="eyebrow">{t('ACCOUNT DETAILS')}</p><h2>{t('Edit profile')}</h2></div><button className="notification-close" type="button" onClick={() => setEditingProfile(false)} aria-label={t('Close')}><X size={17}/></button></div>
      <form className="banking-form" onSubmit={saveProfile}>
        <label>{t('Full name')}<input value={fullName} onChange={(event) => setFullName(event.target.value)} minLength={2} maxLength={120} required autoComplete="name"/></label>
        <label>{t('Phone number')} <span className="banking-optional">{t('Optional')}</span><input value={phone} onChange={(event) => setPhone(event.target.value)} maxLength={32} autoComplete="tel"/></label>
        {profileError && <p className="contacts-feedback contacts-error" role="alert">{profileError}</p>}
        <button className="banking-submit" type="submit" disabled={savingProfile}>{savingProfile ? t('Saving…') : t('Save profile')}</button>
      </form>
    </section>}
    {changingPassword && <section className="contacts-card me-profile-editor">
      <div className="section-heading"><div><p className="eyebrow">{t('SECURITY')}</p><h2>{t('Change password')}</h2></div><button className="notification-close" type="button" onClick={() => setChangingPassword(false)} aria-label={t('Close')}><X size={17}/></button></div>
      <form className="banking-form" onSubmit={submitPasswordChange}>
        <label>{t('Current password')}<input type="password" value={currentPassword} onChange={(event) => setCurrentPassword(event.target.value)} required autoComplete="current-password"/></label>
        <label>{t('New password')}<input type="password" value={newPassword} onChange={(event) => setNewPassword(event.target.value)} required minLength={10} maxLength={72} autoComplete="new-password"/><small>{t('Use at least 10 characters, including a letter and a number.')}</small></label>
        {passwordError && <p className="contacts-feedback contacts-error" role="alert">{passwordError}</p>}
        <button className="banking-submit" type="submit" disabled={savingPassword}>{savingPassword ? t('Changing…') : t('Change password')}</button>
      </form>
    </section>}
    {user?.user_id && <div className="me-user-id">
      <div className="me-user-id-copy"><span>{t('Your FINN ID')}</span><code>{user.user_id}</code></div>
      <button className="me-user-id-copy-button" type="button" onClick={copyUserId} aria-label={t('Copy FINN ID')} title={t('Copy FINN ID')}>
        <Copy size={16}/>
      </button>
    </div>}
    <div className="me-menu-groups">{menuGroups.map((section,index)=><div className="me-menu-group" key={index}>{section.map(({id,label,icon:Icon,value})=><button className="me-menu-row" key={id} onClick={()=>handleMenu(id,label)}><Icon className="me-menu-icon" size={18}/><span className="me-menu-label">{t(label)}</span>{value&&<span className="me-menu-value">{value}</span>}<ChevronRight className="me-menu-chevron" size={16}/></button>)}</div>)}<div className="me-menu-group"><button className="me-menu-row" onClick={onSignOut}><LogOut className="me-menu-icon" size={18}/><span className="me-menu-label">{t('Sign out')}</span></button></div></div>
  </section>
}
