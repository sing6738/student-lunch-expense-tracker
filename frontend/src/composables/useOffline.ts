import Dexie, { type Table } from 'dexie'
import { ref, onMounted, onUnmounted } from 'vue'
import { useToast } from 'primevue/usetoast'

export interface OfflineExpense {
  id?: number
  userId?: number | null
  data: any
  createdAt: number
}

export interface OfflineSyncResult {
  synced: number
  remaining: number
  dropped: number
}

class LunchExpenseDB extends Dexie {
  expenses!: Table<OfflineExpense>

  constructor() {
    super('LunchExpenseDB')
    this.version(1).stores({
      expenses: '++id, createdAt',
    })
    // Version 2 adds userId indexing while keeping existing v1 rows (userId undefined)
    this.version(2).stores({
      expenses: '++id, userId, createdAt',
    })
  }
}

const db = new LunchExpenseDB()

let inFlightSync: Promise<OfflineSyncResult> | null = null

function matchesUser(item: OfflineExpense, userId?: number | null): boolean {
  if (userId === undefined) return true
  if (userId === null) return item.userId == null
  return item.userId == null || item.userId === userId
}

function isPoisonPillError(err: any): boolean {
  const status = err?.response?.status
  return status === 400 || status === 404 || status === 422
}

// Plain (non-lifecycle) helpers — safe to import from a Pinia store or
// anywhere outside a component's setup(), since they don't touch
// onMounted/onUnmounted.
export async function saveExpenseOffline(expenseData: any, userId?: number | null) {
  await db.expenses.add({
    userId: userId ?? null,
    data: expenseData,
    createdAt: Date.now(),
  })
}

export async function getOfflineQueue(userId?: number | null) {
  const items = await db.expenses.orderBy('createdAt').toArray()
  return userId === undefined ? items : items.filter((item) => matchesUser(item, userId))
}

export async function getOfflineQueueCount(userId?: number | null) {
  if (userId === undefined) {
    return db.expenses.count()
  }
  const items = await getOfflineQueue(userId)
  return items.length
}

// Runs the queued expenses for the active user through a provided "create"
// function (usually expensesApi.create). Concurrent callers share a single
// in-flight promise so reconnect races never double-POST. Permanent client
// validation errors (400/404/422) drop only the bad row so valid items still
// flush; transient/auth/network errors stop the loop and keep items queued.
export function syncOfflineData(
  createFn: (data: any) => Promise<unknown>,
  userId?: number | null
): Promise<OfflineSyncResult> {
  if (inFlightSync) return inFlightSync

  inFlightSync = (async (): Promise<OfflineSyncResult> => {
    const allItems = await db.expenses.orderBy('createdAt').toArray()
    const offlineItems = allItems.filter((item) => matchesUser(item, userId))
    let synced = 0
    let dropped = 0

    for (const item of offlineItems) {
      try {
        await createFn(item.data)
        if (item.id !== undefined) {
          await db.expenses.delete(item.id)
        }
        synced++
      } catch (err: any) {
        if (isPoisonPillError(err)) {
          if (item.id !== undefined) {
            await db.expenses.delete(item.id)
          }
          dropped++
          continue
        }
        // Stop on network failure (!err.response), 401/403, 429, or 5xx
        break
      }
    }

    return {
      synced,
      remaining: Math.max(0, offlineItems.length - synced - dropped),
      dropped,
    }
  })().finally(() => {
    inFlightSync = null
  })

  return inFlightSync
}

export interface UseOfflineOptions {
  getUserId?: () => number | null
}

// Component-facing composable: online/offline toasts + auto-sync queue on
// reconnect or foreground resume. Only use inside a component's setup().
export function useOffline(
  onSync?: () => Promise<{ synced: number; remaining: number; dropped?: number }>,
  options?: UseOfflineOptions
) {
  const isOnline = ref(typeof navigator !== 'undefined' ? navigator.onLine : true)
  const toast = useToast()
  let syncing = false

  const trySync = async (announceWhenOnline: boolean) => {
    if (syncing || !navigator.onLine) return
    const hasUserResolver = typeof options?.getUserId === 'function'
    const userId = hasUserResolver ? options!.getUserId!() : undefined
    if (hasUserResolver && userId === null) {
      if (announceWhenOnline) {
        toast.add({ severity: 'success', summary: 'กลับมาออนไลน์แล้ว', detail: 'เชื่อมต่ออินเทอร์เน็ตเรียบร้อย', life: 2500 })
      }
      return
    }
    const pending = await getOfflineQueueCount(userId)
    if (pending === 0) {
      if (announceWhenOnline) {
        toast.add({ severity: 'success', summary: 'กลับมาออนไลน์แล้ว', detail: 'เชื่อมต่ออินเทอร์เน็ตเรียบร้อย', life: 2500 })
      }
      return
    }
    if (!onSync) return
    syncing = true
    try {
      const result = await onSync()
      const dropped = result.dropped ?? 0
      if (result.synced > 0 && result.remaining === 0 && dropped === 0) {
        toast.add({
          severity: 'success',
          summary: 'ซิงค์ข้อมูลสำเร็จ',
          detail: `ส่งรายการออฟไลน์ ${result.synced} รายการขึ้นระบบแล้ว`,
          life: 3500,
        })
      } else if (dropped > 0 || result.remaining > 0) {
        const parts: string[] = []
        if (result.synced > 0) parts.push(`ส่งแล้ว ${result.synced} รายการ`)
        if (dropped > 0) parts.push(`ข้ามรายการที่ไม่ถูกต้อง ${dropped} รายการ`)
        if (result.remaining > 0) parts.push(`เหลือรอส่งอีก ${result.remaining} รายการ`)
        toast.add({
          severity: 'warn',
          summary: 'ซิงค์ได้บางส่วน',
          detail: parts.join(' '),
          life: 4500,
        })
      } else if (announceWhenOnline) {
        toast.add({ severity: 'success', summary: 'กลับมาออนไลน์แล้ว', detail: 'เชื่อมต่ออินเทอร์เน็ตเรียบร้อย', life: 2500 })
      }
    } catch {
      // Keep items queued until next reconnect attempt
    } finally {
      syncing = false
    }
  }

  const handleOnline = () => {
    isOnline.value = true
    void trySync(true)
  }

  const handleOffline = () => {
    isOnline.value = false
    toast.add({
      severity: 'warn',
      summary: 'ออฟไลน์',
      detail: 'ข้อมูลจะถูกเก็บไว้ชั่วคราวและบันทึกเมื่อเชื่อมต่ออินเทอร์เน็ตอีกครั้ง',
      life: 3000,
    })
  }

  const handleVisibility = () => {
    if (document.visibilityState === 'visible' && navigator.onLine) {
      void trySync(false)
    }
  }

  onMounted(() => {
    window.addEventListener('online', handleOnline)
    window.addEventListener('offline', handleOffline)
    document.addEventListener('visibilitychange', handleVisibility)
    if (navigator.onLine) {
      void trySync(false)
    }
  })

  onUnmounted(() => {
    window.removeEventListener('online', handleOnline)
    window.removeEventListener('offline', handleOffline)
    document.removeEventListener('visibilitychange', handleVisibility)
  })

  return {
    isOnline,
    saveExpenseOffline,
    syncOfflineData,
    getOfflineQueue,
    getOfflineQueueCount,
    trySync,
  }
}
