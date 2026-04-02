import { useAuth } from './hooks/useAuth'
import Login from './components/Login'
import Dashboard from './components/Dashboard'

export default function App() {
  const { user, telegramUser, loading, error, loginWithTelegram, signOut } = useAuth()

  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <div className="text-4xl animate-pulse">✈️</div>
      </div>
    )
  }

  if (!user || !telegramUser) {
    return <Login onLogin={loginWithTelegram} error={error} />
  }

  return (
    <Dashboard
      telegramUser={telegramUser}
      firebaseUid={user.uid}
      onSignOut={signOut}
    />
  )
}
