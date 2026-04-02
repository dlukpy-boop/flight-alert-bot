import { useState, useEffect } from 'react'
import { collection, query, orderBy, limit, onSnapshot } from 'firebase/firestore'
import { db } from '../firebase'
import type { PriceHistoryEntry } from '../types'

export function usePriceHistory(alertId: string, maxEntries = 30) {
  const [history, setHistory] = useState<PriceHistoryEntry[]>([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    const q = query(
      collection(db, 'alerts', alertId, 'price_history'),
      orderBy('checked_at', 'asc'),
      limit(maxEntries),
    )
    const unsub = onSnapshot(q, (snap) => {
      setHistory(snap.docs.map((d) => ({ id: d.id, ...d.data() } as PriceHistoryEntry)))
      setLoading(false)
    }, () => setLoading(false))
    return unsub
  }, [alertId, maxEntries])

  return { history, loading }
}
