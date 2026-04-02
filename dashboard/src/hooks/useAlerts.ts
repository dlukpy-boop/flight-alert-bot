import { useState, useEffect } from 'react'
import {
  collection, query, where, orderBy, onSnapshot,
  addDoc, updateDoc, deleteDoc, doc, serverTimestamp,
} from 'firebase/firestore'
import { db } from '../firebase'
import type { FlightAlert, AlertFormValues } from '../types'

const CABIN_CLASS_API: Record<string, number> = {
  economy: 1, premium_economy: 2, business: 3, first: 4,
}

export function useAlerts(userId: number | null) {
  const [alerts, setAlerts] = useState<FlightAlert[]>([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    if (!userId) { setAlerts([]); setLoading(false); return }

    const q = query(
      collection(db, 'alerts'),
      where('user_id', '==', userId),
      orderBy('created_at', 'desc'),
    )
    const unsub = onSnapshot(q, (snap) => {
      setAlerts(snap.docs.map((d) => ({ id: d.id, ...d.data() } as FlightAlert)))
      setLoading(false)
    }, () => setLoading(false))
    return unsub
  }, [userId])

  async function createAlert(values: AlertFormValues, userId: number, chatId: number) {
    const doc_data = {
      user_id: userId,
      chat_id: chatId,
      origin: values.origin.toUpperCase(),
      destination: values.destination.toUpperCase(),
      trip_type: values.trip_type,
      target_price: Number(values.target_price),
      cabin_class: values.cabin_class,
      cabin_class_api: CABIN_CLASS_API[values.cabin_class],
      max_stops: Number(values.max_stops),
      adults: Number(values.adults),
      currency: values.currency,
      notification_frequency: values.notification_frequency,
      date_mode: values.date_mode,
      outbound_date: values.date_mode === 'specific' ? values.outbound_date : null,
      flex_month: values.date_mode === 'whole_month' ? values.flex_month : null,
      flex_range_start: values.date_mode === 'weekends' ? values.flex_range_start : null,
      flex_range_end: values.date_mode === 'weekends' ? values.flex_range_end : null,
      flex_center_date: values.date_mode === 'flexible' ? values.flex_center_date : null,
      return_date: values.trip_type === 'return' && values.return_date ? values.return_date : null,
      active: true,
      created_at: serverTimestamp(),
    }
    await addDoc(collection(db, 'alerts'), doc_data)
  }

  async function updateAlert(alertId: string, values: Partial<AlertFormValues>) {
    const updates: Record<string, unknown> = {}
    if (values.target_price !== undefined) updates.target_price = Number(values.target_price)
    if (values.notification_frequency) updates.notification_frequency = values.notification_frequency
    if (values.date_mode) {
      updates.date_mode = values.date_mode
      updates.outbound_date = values.date_mode === 'specific' ? values.outbound_date : null
      updates.flex_month = values.date_mode === 'whole_month' ? values.flex_month : null
      updates.flex_range_start = values.date_mode === 'weekends' ? values.flex_range_start : null
      updates.flex_range_end = values.date_mode === 'weekends' ? values.flex_range_end : null
      updates.flex_center_date = values.date_mode === 'flexible' ? values.flex_center_date : null
    }
    if (values.return_date !== undefined) updates.return_date = values.return_date || null
    await updateDoc(doc(db, 'alerts', alertId), updates)
  }

  async function toggleAlert(alertId: string, active: boolean) {
    await updateDoc(doc(db, 'alerts', alertId), { active })
  }

  async function deleteAlert(alertId: string) {
    await deleteDoc(doc(db, 'alerts', alertId))
  }

  return { alerts, loading, createAlert, updateAlert, toggleAlert, deleteAlert }
}
