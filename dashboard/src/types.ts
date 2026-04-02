export type TripType = 'one_way' | 'return'
export type DateMode = 'specific' | 'whole_month' | 'weekends' | 'flexible'
export type CabinClass = 'economy' | 'premium_economy' | 'business' | 'first'
export type NotifFreq = 'instant' | 'daily' | 'lowest_only'
export type Currency = 'HKD' | 'USD' | 'EUR' | 'GBP' | 'JPY'

export interface FlightAlert {
  id: string
  user_id: number
  chat_id: number
  origin: string
  destination: string
  trip_type: TripType
  target_price: number
  cabin_class: CabinClass
  cabin_class_api: number
  max_stops: number         // 0=non-stop, 1=1 stop, 2=any
  adults: number
  currency: Currency
  notification_frequency: NotifFreq
  date_mode: DateMode
  outbound_date?: string    // YYYY-MM-DD (specific)
  flex_month?: string       // YYYY-MM (whole_month)
  flex_range_start?: string // YYYY-MM-DD (weekends)
  flex_range_end?: string   // YYYY-MM-DD (weekends)
  flex_center_date?: string // YYYY-MM-DD (flexible)
  return_date?: string
  active: boolean
  username?: string
  created_at?: { seconds: number }
  last_checked?: { seconds: number }
  lowest_seen_price?: number
  last_notified?: { seconds: number }
  best_outbound_date?: string
}

export interface PriceHistoryEntry {
  id: string
  price: number
  best_date?: string
  checked_at: { seconds: number }
}

export interface TelegramUser {
  id: number
  first_name: string
  last_name?: string
  username?: string
  photo_url?: string
}

export interface AlertFormValues {
  origin: string
  destination: string
  trip_type: TripType
  date_mode: DateMode
  outbound_date: string
  flex_month: string
  flex_range_start: string
  flex_range_end: string
  flex_center_date: string
  return_date: string
  cabin_class: CabinClass
  max_stops: string
  adults: number
  currency: Currency
  target_price: number
  notification_frequency: NotifFreq
}
