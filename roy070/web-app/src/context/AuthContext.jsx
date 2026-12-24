import { createContext, useContext, useEffect, useMemo, useState } from 'react'
import * as api from '../services/api.js'

const AuthContext = createContext(null)
const COOKIE_SESSION = 'cookie-session'

function normalizeUser(user) {
  if (!user) return null
  return {
    ...user,
    user_id: user.id || user.user_id,
    company_name: user.full_name || user.company_name || user.email,
  }
}

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    let active = true
    // Remove credentials from the previous bearer-token PWA implementation.
    // FINN now keeps its session in an HttpOnly cookie that JavaScript cannot read.
    localStorage.removeItem('token')
    localStorage.removeItem('user')

    api.getCurrentUser()
      .then((currentUser) => {
        if (active) setUser(normalizeUser(currentUser))
      })
      .catch(() => {
        if (active) setUser(null)
      })
      .finally(() => {
        if (active) setLoading(false)
      })

    return () => { active = false }
  }, [])

  useEffect(() => {
    const onExpired = () => {
      setUser(null)
      setLoading(false)
    }
    window.addEventListener(api.SESSION_EXPIRED_EVENT, onExpired)
    return () => window.removeEventListener(api.SESSION_EXPIRED_EVENT, onExpired)
  }, [])

  async function signIn(email, password) {
    const result = await api.login(email, password)
    const signedInUser = normalizeUser(result.user)
    setUser(signedInUser)
    return signedInUser
  }

  async function refreshUser() {
    try {
      const currentUser = await api.getCurrentUser()
      setUser(normalizeUser(currentUser))
      return normalizeUser(currentUser)
    } catch {
      return null
    }
  }

  async function signUp(data) {
    return api.register(data)
  }

  async function updateProfile(payload) {
    const updated = await api.updateProfile(payload, COOKIE_SESSION)
    const normalized = normalizeUser(updated)
    setUser(normalized)
    return normalized
  }

  async function signOut() {
    try {
      await api.logout()
    } finally {
      setUser(null)
    }
  }

  const value = useMemo(() => ({
    token: user ? COOKIE_SESSION : null,
    user,
    loading,
    isAuthenticated: Boolean(user),
    signIn,
    signUp,
    refreshUser,
    updateProfile,
    signOut,
  }), [user, loading])

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

export function useAuth() {
  const context = useContext(AuthContext)
  if (!context) throw new Error('useAuth must be used within AuthProvider')
  return context
}
