import { useEffect, useRef } from 'react'
import { BOT_NAME } from '../firebase'

interface Props {
  onLogin: (data: Record<string, string>) => void
  error: string | null
}

declare global {
  interface Window {
    onTelegramAuth: (user: Record<string, string>) => void
  }
}

export default function Login({ onLogin, error }: Props) {
  const containerRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    if (!containerRef.current || !BOT_NAME) return

    window.onTelegramAuth = onLogin

    const script = document.createElement('script')
    script.src = 'https://telegram.org/js/telegram-widget.js?22'
    script.setAttribute('data-telegram-login', BOT_NAME)
    script.setAttribute('data-size', 'large')
    script.setAttribute('data-onauth', 'onTelegramAuth(user)')
    script.setAttribute('data-request-access', 'write')
    script.async = true

    containerRef.current.innerHTML = ''
    containerRef.current.appendChild(script)

    return () => { delete (window as any).onTelegramAuth }
  }, [onLogin])

  return (
    <div className="min-h-screen flex flex-col items-center justify-center bg-gradient-to-br from-blue-50 to-indigo-100 px-4">
      <div className="bg-white rounded-2xl shadow-xl p-10 max-w-md w-full text-center space-y-6">
        <div className="text-6xl">✈️</div>
        <h1 className="text-3xl font-bold text-gray-900">Flight Alert Dashboard</h1>
        <p className="text-gray-500">
          Monitor flight prices, manage alerts, and track price history — all in one place.
        </p>

        <div className="border-t pt-6 space-y-4">
          <p className="text-sm text-gray-600 font-medium">Sign in with your Telegram account</p>
          {BOT_NAME ? (
            <div ref={containerRef} className="flex justify-center" />
          ) : (
            <div className="text-sm text-amber-600 bg-amber-50 border border-amber-200 rounded-lg p-3">
              ⚠️ <code>VITE_TELEGRAM_BOT_NAME</code> is not set in <code>.env</code>
            </div>
          )}
          {error && (
            <div className="text-sm text-red-600 bg-red-50 border border-red-200 rounded-lg p-3">
              {error}
            </div>
          )}
        </div>

        <p className="text-xs text-gray-400">
          Login is handled securely via Telegram's official widget.
        </p>
      </div>
    </div>
  )
}
