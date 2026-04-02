import { useState, useEffect } from 'react'
import { signInWithCustomToken, signOut as fbSignOut, onAuthStateChanged, User } from 'firebase/auth'
import { auth, API_BASE } from '../firebase'
import type { TelegramUser } from '../types'

export function useAuth() {
  const [user, setUser] = useState<User | null>(null)
  const [telegramUser, setTelegramUser] = useState<TelegramUser | null>(
    () => {
      const s = sessionStorage.getItem('tg_user')
      return s ? JSON.parse(s) : null
    }
  )
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    const unsub = onAuthStateChanged(auth, (u) => {
      setUser(u)
      setLoading(false)
    })
    return unsub
  }, [])

  async function loginWithTelegram(tgData: Record<string, string>) {
    setError(null)
    try {
      const res = await fetch(`${API_BASE}/api/auth/telegram`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(tgData),
      })
      if (!res.ok) {
        const text = await res.text()
        throw new Error(text || 'Auth failed')
      }
      const { firebase_token, user: tgUser } = await res.json()
      await signInWithCustomToken(auth, firebase_token)
      setTelegramUser(tgUser)
      sessionStorage.setItem('tg_user', JSON.stringify(tgUser))
    } catch (e: any) {
      setError(e.message ?? 'Login failed')
    }
  }

  async function signOut() {
    await fbSignOut(auth)
    setTelegramUser(null)
    sessionStorage.removeItem('tg_user')
  }

  return { user, telegramUser, loading, error, loginWithTelegram, signOut }
}
