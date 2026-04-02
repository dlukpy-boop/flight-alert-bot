import { useState } from 'react'
import { Bell, LogOut, Plus, RefreshCw } from 'lucide-react'
import type { TelegramUser, AlertFormValues } from '../types'
import { useAlerts } from '../hooks/useAlerts'
import AlertCard from './AlertCard'
import AlertForm from './AlertForm'

interface Props {
  telegramUser: TelegramUser
  firebaseUid: string
  onSignOut: () => void
}

export default function Dashboard({ telegramUser, firebaseUid, onSignOut }: Props) {
  const userId = telegramUser.id
  const { alerts, loading, createAlert, updateAlert, toggleAlert, deleteAlert } = useAlerts(userId)
  const [showForm, setShowForm] = useState(false)
  const [filter, setFilter] = useState<'all' | 'active' | 'paused'>('all')

  const filtered = alerts.filter((a) => {
    if (filter === 'active') return a.active
    if (filter === 'paused') return !a.active
    return true
  })

  async function handleCreate(values: AlertFormValues) {
    await createAlert(values, userId, userId) // use userId as chatId for web-created alerts
    setShowForm(false)
  }

  const activeCount = alerts.filter((a) => a.active).length

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Navbar */}
      <header className="bg-white border-b shadow-sm sticky top-0 z-20">
        <div className="max-w-5xl mx-auto px-4 h-14 flex items-center justify-between">
          <div className="flex items-center gap-2 font-bold text-gray-900">
            <span className="text-xl">✈️</span>
            <span>Flight Alerts</span>
          </div>
          <div className="flex items-center gap-3">
            {telegramUser.photo_url && (
              <img src={telegramUser.photo_url} alt="" className="w-8 h-8 rounded-full" />
            )}
            <span className="text-sm font-medium text-gray-700 hidden sm:block">
              {telegramUser.first_name}
            </span>
            <button onClick={onSignOut} title="Sign out" className="icon-btn text-gray-400 hover:text-gray-700">
              <LogOut size={18} />
            </button>
          </div>
        </div>
      </header>

      <main className="max-w-5xl mx-auto px-4 py-6 space-y-5">
        {/* Stats bar */}
        <div className="grid grid-cols-3 gap-3">
          {[
            { label: 'Total alerts', value: alerts.length, icon: '🔔' },
            { label: 'Active', value: activeCount, icon: '🟢' },
            { label: 'Paused', value: alerts.length - activeCount, icon: '⏸' },
          ].map((s) => (
            <div key={s.label} className="bg-white rounded-xl border p-4 text-center shadow-sm">
              <div className="text-2xl font-bold text-gray-900">{s.value}</div>
              <div className="text-xs text-gray-500 mt-0.5">{s.icon} {s.label}</div>
            </div>
          ))}
        </div>

        {/* Toolbar */}
        <div className="flex items-center justify-between flex-wrap gap-3">
          <div className="flex gap-1.5">
            {(['all', 'active', 'paused'] as const).map((f) => (
              <button key={f} onClick={() => setFilter(f)}
                className={`px-3 py-1.5 rounded-lg text-sm font-medium transition-colors capitalize ${filter === f ? 'bg-blue-600 text-white' : 'bg-white border text-gray-600 hover:border-blue-300'}`}>
                {f}
              </button>
            ))}
          </div>
          <button onClick={() => setShowForm(true)} className="btn-primary flex items-center gap-2">
            <Plus size={16} /> New alert
          </button>
        </div>

        {/* Alert list */}
        {loading ? (
          <div className="text-center py-16 text-gray-400">
            <RefreshCw className="animate-spin mx-auto mb-3" size={28} />
            Loading alerts…
          </div>
        ) : filtered.length === 0 ? (
          <div className="text-center py-16 bg-white rounded-xl border">
            <Bell size={40} className="mx-auto text-gray-300 mb-3" />
            <p className="text-gray-500 font-medium">
              {filter === 'all' ? 'No alerts yet' : `No ${filter} alerts`}
            </p>
            {filter === 'all' && (
              <button onClick={() => setShowForm(true)} className="mt-3 btn-primary inline-flex items-center gap-2">
                <Plus size={15} /> Create your first alert
              </button>
            )}
          </div>
        ) : (
          <div className="grid gap-4 sm:grid-cols-1 lg:grid-cols-2">
            {filtered.map((alert) => (
              <AlertCard
                key={alert.id}
                alert={alert}
                onToggle={toggleAlert}
                onDelete={deleteAlert}
                onUpdate={(id, values) => updateAlert(id, values)}
              />
            ))}
          </div>
        )}
      </main>

      {showForm && (
        <AlertForm onSubmit={handleCreate} onClose={() => setShowForm(false)} />
      )}
    </div>
  )
}
