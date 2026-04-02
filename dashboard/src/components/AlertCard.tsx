import { useState } from 'react'
import { Pencil, Trash2, PauseCircle, PlayCircle, ChevronDown, ChevronUp } from 'lucide-react'
import { format, fromUnixTime } from 'date-fns'
import type { FlightAlert, AlertFormValues } from '../types'
import PriceChart from './PriceChart'
import AlertForm from './AlertForm'

interface Props {
  alert: FlightAlert
  onToggle: (id: string, active: boolean) => void
  onDelete: (id: string) => void
  onUpdate: (id: string, values: Partial<AlertFormValues>) => Promise<void>
}

const DATE_MODE_LABEL: Record<string, string> = {
  specific: '📅 Specific',
  whole_month: '🗓 Whole month',
  weekends: '🏖 Weekends',
  flexible: '🔀 ±3 days',
}

function dateLabel(alert: FlightAlert): string {
  switch (alert.date_mode) {
    case 'specific': return alert.outbound_date ?? '?'
    case 'whole_month': return alert.flex_month ?? '?'
    case 'weekends': return `${alert.flex_range_start} – ${alert.flex_range_end}`
    case 'flexible': return `±3d ${alert.flex_center_date}`
    default: return '?'
  }
}

export default function AlertCard({ alert, onToggle, onDelete, onUpdate }: Props) {
  const [expanded, setExpanded] = useState(false)
  const [editing, setEditing] = useState(false)
  const [confirmDelete, setConfirmDelete] = useState(false)

  const cabinLabel = alert.cabin_class.replace('_', ' ').replace(/\b\w/g, (c) => c.toUpperCase())
  const stopsLabel = ['Non-stop', '≤1 stop', 'Any stops'][alert.max_stops] ?? 'Any'
  const lastChecked = alert.last_checked?.seconds
    ? format(fromUnixTime(alert.last_checked.seconds), 'MMM d, HH:mm')
    : 'Never'

  return (
    <>
      <div className={`bg-white rounded-xl border shadow-sm transition-all ${alert.active ? 'border-gray-200' : 'border-gray-100 opacity-60'}`}>
        {/* Header */}
        <div className="p-4">
          <div className="flex items-start justify-between gap-2">
            <div>
              <div className="flex items-center gap-2">
                <span className="text-lg font-bold text-gray-900">
                  {alert.origin} {alert.trip_type === 'return' ? '↔' : '→'} {alert.destination}
                </span>
                <span className={`text-xs px-2 py-0.5 rounded-full font-medium ${alert.active ? 'bg-green-100 text-green-700' : 'bg-gray-100 text-gray-500'}`}>
                  {alert.active ? 'Active' : 'Paused'}
                </span>
              </div>
              <div className="mt-1 text-sm text-gray-500 flex flex-wrap gap-x-3 gap-y-0.5">
                <span>{DATE_MODE_LABEL[alert.date_mode]}: {dateLabel(alert)}</span>
                {alert.return_date && <span>↩ {alert.return_date}</span>}
              </div>
            </div>
            <div className="text-right shrink-0">
              <div className="text-xl font-bold text-blue-600">
                {alert.currency} {alert.target_price.toLocaleString()}
              </div>
              <div className="text-xs text-gray-400">target</div>
            </div>
          </div>

          {/* Meta row */}
          <div className="mt-3 flex flex-wrap gap-2 text-xs text-gray-500">
            <span className="badge">{cabinLabel}</span>
            <span className="badge">{stopsLabel}</span>
            <span className="badge">{alert.adults} adult{alert.adults > 1 ? 's' : ''}</span>
            <span className="badge">{alert.notification_frequency.replace('_', ' ')}</span>
          </div>

          {/* Lowest seen */}
          {alert.lowest_seen_price && (
            <div className="mt-2 text-xs text-gray-500">
              📉 Lowest seen: <span className="font-semibold text-gray-700">{alert.currency} {alert.lowest_seen_price.toLocaleString()}</span>
              {alert.best_outbound_date && <span className="ml-1">on {alert.best_outbound_date}</span>}
              {alert.lowest_seen_price <= alert.target_price
                ? <span className="ml-1 text-green-600 font-medium">✓ Below target!</span>
                : null}
            </div>
          )}

          <div className="mt-2 text-xs text-gray-400">Last checked: {lastChecked}</div>
        </div>

        {/* Expandable chart */}
        {expanded && (
          <div className="px-4 pb-4 border-t pt-3">
            <PriceChart alert={alert} />
          </div>
        )}

        {/* Actions */}
        <div className="flex items-center justify-between px-4 py-2 border-t bg-gray-50 rounded-b-xl">
          <button
            onClick={() => setExpanded((e) => !e)}
            className="text-xs text-gray-500 hover:text-gray-800 flex items-center gap-1"
          >
            {expanded ? <ChevronUp size={14} /> : <ChevronDown size={14} />}
            {expanded ? 'Hide chart' : 'Price history'}
          </button>
          <div className="flex items-center gap-2">
            <button onClick={() => onToggle(alert.id, !alert.active)} title={alert.active ? 'Pause' : 'Resume'}
              className="icon-btn text-amber-500 hover:text-amber-700">
              {alert.active ? <PauseCircle size={18} /> : <PlayCircle size={18} />}
            </button>
            <button onClick={() => setEditing(true)} title="Edit" className="icon-btn text-blue-500 hover:text-blue-700">
              <Pencil size={17} />
            </button>
            {confirmDelete ? (
              <div className="flex items-center gap-1 text-xs">
                <span className="text-red-500">Delete?</span>
                <button onClick={() => onDelete(alert.id)} className="text-red-600 font-semibold hover:underline">Yes</button>
                <button onClick={() => setConfirmDelete(false)} className="text-gray-500 hover:underline">No</button>
              </div>
            ) : (
              <button onClick={() => setConfirmDelete(true)} title="Delete" className="icon-btn text-red-400 hover:text-red-600">
                <Trash2 size={17} />
              </button>
            )}
          </div>
        </div>
      </div>

      {editing && (
        <AlertForm
          initial={alert}
          onSubmit={async (values) => { await onUpdate(alert.id, values); setEditing(false) }}
          onClose={() => setEditing(false)}
        />
      )}
    </>
  )
}
