import { usePriceHistory } from '../hooks/usePriceHistory'
import { FlightAlert } from '../types'
import { format, fromUnixTime } from 'date-fns'
import {
  LineChart, Line, XAxis, YAxis, CartesianGrid,
  Tooltip, ReferenceLine, ResponsiveContainer, Legend,
} from 'recharts'

interface Props {
  alert: FlightAlert
}

export default function PriceChart({ alert }: Props) {
  const { history, loading } = usePriceHistory(alert.id)

  if (loading) return <div className="h-40 flex items-center justify-center text-gray-400 text-sm">Loading chart…</div>

  if (history.length === 0) {
    return (
      <div className="h-40 flex items-center justify-center text-gray-400 text-sm italic">
        No price history yet — data appears after the first check.
      </div>
    )
  }

  const data = history.map((h) => ({
    date: h.checked_at?.seconds ? format(fromUnixTime(h.checked_at.seconds), 'MM/dd HH:mm') : '',
    price: h.price,
    target: alert.target_price,
  }))

  const minPrice = Math.min(...history.map((h) => h.price))
  const domain = [Math.floor(minPrice * 0.9), Math.ceil(alert.target_price * 1.1)]

  return (
    <div className="mt-2">
      <p className="text-xs text-gray-500 mb-1">Price history ({alert.currency})</p>
      <ResponsiveContainer width="100%" height={160}>
        <LineChart data={data} margin={{ top: 4, right: 8, left: -10, bottom: 0 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" />
          <XAxis dataKey="date" tick={{ fontSize: 10 }} interval="preserveStartEnd" />
          <YAxis domain={domain} tick={{ fontSize: 10 }} />
          <Tooltip
            formatter={(val: number) => [`${alert.currency} ${val.toLocaleString()}`, 'Price']}
            labelStyle={{ fontSize: 11 }}
          />
          <ReferenceLine y={alert.target_price} stroke="#ef4444" strokeDasharray="4 4" label={{ value: 'Target', position: 'right', fontSize: 10, fill: '#ef4444' }} />
          <Line type="monotone" dataKey="price" stroke="#3b82f6" strokeWidth={2} dot={{ r: 3 }} name="Price" />
        </LineChart>
      </ResponsiveContainer>
    </div>
  )
}
