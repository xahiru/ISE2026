import { useEffect, useState } from 'react'
import { showNotice } from './services/notifications.js'
import AppHeader from './components/layout/AppHeader.jsx'
import BottomNavigation from './components/layout/BottomNavigation.jsx'
import Toast from './components/common/Toast.jsx'
import HomePage from './pages/HomePage.jsx'
import ContactsPage from './pages/ContactsPage.jsx'
import MePage from './pages/MePage.jsx'
import ActivityPage from './pages/ActivityPage.jsx'
import TransferPage from './pages/TransferPage.jsx'
import DepositsPage from './pages/DepositsPage.jsx'
import NotificationCenter from './components/NotificationCenter.jsx'
import ParametersPage from './pages/ParametersPage.jsx'
import BillsPage from './pages/BillsPage.jsx'
import SubscriptionsPage from './pages/SubscriptionsPage.jsx'
import CfoChatPage from './pages/CfoChatPage.jsx'
import AuthPage from './pages/AuthPage.jsx'
import VerifyEmailPage from './pages/VerifyEmailPage.jsx'
import VerifyOperationPage from './pages/VerifyOperationPage.jsx'
import ResetPasswordPage from './pages/ResetPasswordPage.jsx'
import AdminPage from './pages/AdminPage.jsx'
import KycPage from './pages/KycPage.jsx'
import { useAuth } from './context/AuthContext.jsx'
import { useLanguage } from './context/LanguageContext.jsx'
import { refreshDemoBankData } from './services/useDemoBankData.js'

export default function App() {
  const { isAuthenticated, user, signOut, loading: authLoading } = useAuth()
  const [active, setActive] = useState(() => {
    const saved = sessionStorage.getItem('finn-active-screen')
    return ['home', 'contacts', 'activity', 'transfer', 'deposit', 'me', 'parameters', 'bills-analysis', 'subscriptions', 'cfo-ai', 'admin'].includes(saved) ? saved : 'home'
  })
  const [notice, setNotice] = useState('')
  const [notificationsOpen, setNotificationsOpen] = useState(false)
  const [theme, setTheme] = useState(() => {
    const saved = localStorage.getItem('finn-theme')
    return saved === 'light' ? 'light' : 'dark'
  })
  const { t } = useLanguage()
  useEffect(() => {
    document.documentElement.dataset.theme = theme
    localStorage.setItem('finn-theme', theme)
  }, [theme])
  useEffect(() => {
    sessionStorage.setItem('finn-active-screen', active)
  }, [active])
  const notify = (message) => showNotice(setNotice, t(message))
  function changeTheme(nextTheme) {
    const next = nextTheme === 'light' ? 'light' : 'dark'
    localStorage.setItem('finn-theme', next)
    setTheme(next)
  }
  function handleSignOut() {
    setActive('home')
    sessionStorage.setItem('finn-active-screen', 'home')
    signOut()
  }
  function openNotifications() {
    setNotificationsOpen(true)
  }
  function navigate(id) {
    if (id === 'admin' && user?.role !== 'admin') return
    setActive(id)
    refreshDemoBankData()
  }
  function returnToApp() {
    if (window.location.pathname !== '/') {
      window.history.replaceState({}, '', window.location.origin + '/')
    }
    setActive('home')
    if (isAuthenticated) refreshDemoBankData()
  }
  useEffect(() => {
    if (user && user.role !== 'admin' && active === 'admin') setActive('home')
  }, [user, active])

  const pathname = window.location.pathname.replace(/\/$/, '') || '/'
  if (pathname === '/verify-email') return <VerifyEmailPage onDone={returnToApp} />
  if (pathname === '/verify-operation') return <VerifyOperationPage onDone={returnToApp} />
  if (pathname === '/reset-password') return <ResetPasswordPage />
  if (authLoading) return <main className="auth-screen"><div className="auth-loading"><span className="brand-mark">F</span><b>FINN</b><p>Checking your secure session…</p></div></main>
  if (!isAuthenticated) return <AuthPage />
  if (user?.status === 'pending') return <KycPage />
  return <main className={`app-shell ${active === 'cfo-ai' ? 'chat-mode' : ''}`}>
    <AppHeader onHome={() => navigate('home')} onNotify={openNotifications} />
    <div className="screen-panel" hidden={active !== 'home'}><HomePage onNavigate={navigate} onNotice={notify} /></div>
    <div className="screen-panel" hidden={active !== 'contacts'}><ContactsPage onNotice={notify} /></div>
    <div className="screen-panel" hidden={active !== 'activity'}><ActivityPage onNotice={notify} /></div>
    <div className="screen-panel" hidden={active !== 'cfo-ai'}><CfoChatPage key={user?.id || user?.email} isActive={active === 'cfo-ai'} onNotice={notify} /></div>
    <div className="screen-panel" hidden={active !== 'transfer'}><TransferPage onBack={() => navigate('home')} onNotice={notify} /></div>
    <div className="screen-panel" hidden={active !== 'deposit'}><DepositsPage onBack={() => navigate('home')} onNotice={notify} /></div>
    <div className="screen-panel" hidden={active !== 'me'}><MePage onNotice={notify} onNavigate={navigate} user={user} onSignOut={handleSignOut} /></div>
    <div className="screen-panel" hidden={active !== 'admin'}><AdminPage onBack={() => navigate('me')} onNotice={notify} /></div>
    <div className="screen-panel" hidden={active !== 'parameters'}><ParametersPage theme={theme} onThemeChange={changeTheme} onBack={()=>setActive('me')} /></div>
    <div className="screen-panel" hidden={active !== 'bills-analysis'}><BillsPage onBack={() => navigate('me')} backLabel="Me" /></div>
    <div className="screen-panel" hidden={active !== 'subscriptions'}><SubscriptionsPage onBack={() => navigate('me')} backLabel="Me" /></div>
    <BottomNavigation active={['parameters', 'bills-analysis', 'subscriptions', 'admin'].includes(active) ? 'me' : active === 'deposit' ? 'home' : active} onSelect={navigate} onNotify={openNotifications} />
    <NotificationCenter open={notificationsOpen} onClose={() => setNotificationsOpen(false)} />
    <Toast message={notice} />
  </main>
}
