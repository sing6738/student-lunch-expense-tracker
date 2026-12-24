import Dexie, { type Table } from 'dexie'
import { ref, onMounted, onUnmounted } from 'vue'
import { useToast } from 'primevue/usetoast'

interface OfflineExpense {
  id?: number;
  data: any;
  createdAt: number;
}

class LunchExpenseDB extends Dexie {
  expenses!: Table<OfflineExpense>

  constructor() {
    super('LunchExpenseDB')
    this.version(1).stores({
      expenses: '++id, createdAt'
    })
  }
}

const db = new LunchExpenseDB()

// Plain (non-lifecycle) helpers — safe to import from a Pinia store or
// anywhere outside a component's setup(), since they don't touch
// onMounted/onUnmounted.
export async function saveExpenseOffline(expenseData: any) {
  await db.expenses.add({
    data: expenseData,
    createdAt: Date.now()
  })
}

export async function getOfflineQueue() {
  return db.expenses.toArray()
}

export async function getOfflineQueueCount() {
  return db.expenses.count()
}

// Runs the queued expenses through a provided "create" function (usually
// expensesApi.create) and drops each item from the queue once it succeeds.
// Stops and keeps the remaining items queued on the first failure so a
// flaky connection doesn't drop data.
export async function syncOfflineData(createFn: (data: any) => Promise<unknown>) {
  const offlineItems = await db.expenses.toArray()
  let synced = 0
  for (const item of offlineItems) {
    try {
      await createFn(item.data)
      await db.expenses.delete(item.id!)
      synced++
    } catch (err) {
      break
    }
  }
  return { synced, remaining: offlineItems.length - synced }
}

// Component-facing composable: online/offline toasts + auto-sync queue on
// reconnect or foreground resume. Only use inside a component's setup().
export function useOffline(onSync?: () => Promise<{ synced: number; remaining: number }>) {
  const isOnline = ref(typeof navigator !== 'undefined' ? navigator.onLine : true)
  const toast = useToast()
  let syncing = false

  const trySync = async (announceWhenOnline: boolean) => {
    if (syncing || !navigator.onLine) return
    const pending = await getOfflineQueueCount()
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
      if (result.synced > 0 && result.remaining === 0) {
        toast.add({
          severity: 'success',
          summary: 'ซิงค์ข้อมูลสำเร็จ',
          detail: `ส่งรายการออฟไลน์ ${result.synced} รายการขึ้นระบบแล้ว`,
          life: 3500,
        })
      } else if (result.remaining > 0) {
        toast.add({
          severity: 'warn',
          summary: 'ซิงค์ได้บางส่วน',
          detail: `ส่งแล้ว ${result.synced} รายการ เหลือรอส่งอีก ${result.remaining} รายการ`,
          life: 4000,
        })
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
