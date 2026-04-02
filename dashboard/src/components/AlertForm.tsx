import { useForm } from 'react-hook-form'
import { X } from 'lucide-react'
import type { FlightAlert, AlertFormValues, DateMode } from '../types'

const CABIN_OPTIONS = [
  { value: 'economy', label: 'Economy' },
  { value: 'premium_economy', label: 'Premium Economy' },
  { value: 'business', label: 'Business' },
  { value: 'first', label: 'First' },
]

const STOPS_OPTIONS = [
  { value: '0', label: 'Non-stop only' },
  { value: '1', label: '1 stop or fewer' },
  { value: '2', label: 'Any' },
]

const CURRENCIES = ['HKD', 'USD', 'EUR', 'GBP', 'JPY']
const FREQ_OPTIONS = [
  { value: 'instant', label: '⚡ Instant' },
  { value: 'daily', label: '📅 Daily' },
  { value: 'lowest_only', label: '📉 Lowest only' },
]

interface Props {
  initial?: FlightAlert
  onSubmit: (values: AlertFormValues) => Promise<void>
  onClose: () => void
}

export default function AlertForm({ initial, onSubmit, onClose }: Props) {
  const { register, handleSubmit, watch, formState: { errors, isSubmitting } } = useForm<AlertFormValues>({
    defaultValues: {
      origin: initial?.origin ?? '',
      destination: initial?.destination ?? '',
      trip_type: initial?.trip_type ?? 'one_way',
      date_mode: initial?.date_mode ?? 'specific',
      outbound_date: initial?.outbound_date ?? '',
      flex_month: initial?.flex_month ?? '',
      flex_range_start: initial?.flex_range_start ?? '',
      flex_range_end: initial?.flex_range_end ?? '',
      flex_center_date: initial?.flex_center_date ?? '',
      return_date: initial?.return_date ?? '',
      cabin_class: initial?.cabin_class ?? 'economy',
      max_stops: String(initial?.max_stops ?? 2),
      adults: initial?.adults ?? 1,
      currency: initial?.currency ?? 'HKD',
      target_price: initial?.target_price ?? 0,
      notification_frequency: initial?.notification_frequency ?? 'instant',
    },
  })

  const dateMode = watch('date_mode') as DateMode
  const tripType = watch('trip_type')

  return (
    <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50 p-4">
      <div className="bg-white rounded-2xl shadow-2xl w-full max-w-lg max-h-[90vh] overflow-y-auto">
        <div className="flex items-center justify-between px-6 py-4 border-b sticky top-0 bg-white z-10">
          <h2 className="text-lg font-semibold">{initial ? 'Edit Alert' : 'New Alert'}</h2>
          <button onClick={onClose} className="text-gray-400 hover:text-gray-700"><X size={20} /></button>
        </div>

        <form onSubmit={handleSubmit(onSubmit)} className="px-6 py-4 space-y-4">
          {/* Route */}
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="label">Origin</label>
              <input className="input uppercase" placeholder="HKG" maxLength={3}
                {...register('origin', { required: true, pattern: /^[A-Z]{3}$/ })} />
              {errors.origin && <p className="err">Valid IATA code required</p>}
            </div>
            <div>
              <label className="label">Destination</label>
              <input className="input uppercase" placeholder="LHR" maxLength={3}
                {...register('destination', { required: true, pattern: /^[A-Z]{3}$/ })} />
              {errors.destination && <p className="err">Valid IATA code required</p>}
            </div>
          </div>

          {/* Trip type */}
          <div>
            <label className="label">Trip type</label>
            <div className="flex gap-3">
              {(['one_way', 'return'] as const).map((t) => (
                <label key={t} className="flex items-center gap-2 cursor-pointer">
                  <input type="radio" value={t} {...register('trip_type')} />
                  <span className="text-sm">{t === 'one_way' ? '✈️ One-way' : '🔄 Return'}</span>
                </label>
              ))}
            </div>
          </div>

          {/* Date mode */}
          <div>
            <label className="label">Date search mode</label>
            <div className="grid grid-cols-2 gap-2">
              {([
                ['specific', '📅 Specific date'],
                ['whole_month', '🗓 Whole month'],
                ['weekends', '🏖 Weekends'],
                ['flexible', '🔀 ±3 days'],
              ] as [DateMode, string][]).map(([val, lbl]) => (
                <label key={val} className={`border rounded-lg p-2 text-sm cursor-pointer flex items-center gap-2 transition-colors ${dateMode === val ? 'border-blue-500 bg-blue-50 text-blue-700' : 'border-gray-200 hover:border-gray-300'}`}>
                  <input type="radio" value={val} className="hidden" {...register('date_mode')} />
                  {lbl}
                </label>
              ))}
            </div>
          </div>

          {/* Conditional date inputs */}
          {dateMode === 'specific' && (
            <div>
              <label className="label">Outbound date</label>
              <input type="date" className="input" {...register('outbound_date', { required: dateMode === 'specific' })} />
            </div>
          )}

          {dateMode === 'whole_month' && (
            <div>
              <label className="label">Month</label>
              <input type="month" className="input" {...register('flex_month', { required: dateMode === 'whole_month' })} />
            </div>
          )}

          {dateMode === 'weekends' && (
            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="label">Range start</label>
                <input type="date" className="input" {...register('flex_range_start', { required: dateMode === 'weekends' })} />
              </div>
              <div>
                <label className="label">Range end</label>
                <input type="date" className="input" {...register('flex_range_end', { required: dateMode === 'weekends' })} />
              </div>
            </div>
          )}

          {dateMode === 'flexible' && (
            <div>
              <label className="label">Center date <span className="text-gray-400">(will check ±3 days)</span></label>
              <input type="date" className="input" {...register('flex_center_date', { required: dateMode === 'flexible' })} />
            </div>
          )}

          {/* Return date */}
          {tripType === 'return' && (
            <div>
              <label className="label">Return date <span className="text-gray-400">(fixed)</span></label>
              <input type="date" className="input" {...register('return_date', { required: tripType === 'return' })} />
            </div>
          )}

          {/* Cabin & stops */}
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="label">Cabin class</label>
              <select className="input" {...register('cabin_class')}>
                {CABIN_OPTIONS.map((o) => <option key={o.value} value={o.value}>{o.label}</option>)}
              </select>
            </div>
            <div>
              <label className="label">Max stops</label>
              <select className="input" {...register('max_stops')}>
                {STOPS_OPTIONS.map((o) => <option key={o.value} value={o.value}>{o.label}</option>)}
              </select>
            </div>
          </div>

          {/* Adults, currency, target */}
          <div className="grid grid-cols-3 gap-3">
            <div>
              <label className="label">Adults</label>
              <input type="number" min={1} max={9} className="input" {...register('adults', { required: true, min: 1, max: 9 })} />
            </div>
            <div>
              <label className="label">Currency</label>
              <select className="input" {...register('currency')}>
                {CURRENCIES.map((c) => <option key={c}>{c}</option>)}
              </select>
            </div>
            <div>
              <label className="label">Target price</label>
              <input type="number" min={1} className="input" placeholder="3500" {...register('target_price', { required: true, min: 1 })} />
              {errors.target_price && <p className="err">Required</p>}
            </div>
          </div>

          {/* Notification frequency */}
          <div>
            <label className="label">Notification frequency</label>
            <div className="flex gap-2 flex-wrap">
              {FREQ_OPTIONS.map((o) => (
                <label key={o.value} className="flex items-center gap-1 text-sm cursor-pointer border rounded-lg px-3 py-1.5 hover:border-blue-300">
                  <input type="radio" value={o.value} {...register('notification_frequency')} />
                  {o.label}
                </label>
              ))}
            </div>
          </div>

          {/* Submit */}
          <div className="flex gap-3 pt-2">
            <button type="button" onClick={onClose} className="flex-1 btn-secondary">Cancel</button>
            <button type="submit" disabled={isSubmitting} className="flex-1 btn-primary">
              {isSubmitting ? 'Saving…' : initial ? 'Save changes' : 'Create alert'}
            </button>
          </div>
        </form>
      </div>
    </div>
  )
}
