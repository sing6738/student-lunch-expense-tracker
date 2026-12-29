import { defineStore } from 'pinia'
import { ref } from 'vue'
import { getTokenUserId } from '@/api/client'
import { expensesApi } from '@/api/expenses'
import {
  saveExpenseOffline,
  syncOfflineData,
  getOfflineQueueCount,
  type OfflineSyncResult,
} from '@/composables/useOffline'
import { useAuthStore } from '@/stores/auth'
import { useBudgetStore } from '@/stores/budget'
import type { Expense, ExpenseFilters, ExpenseFormData, PaginatedResponse } from '@/types/expense'

export const useExpensesStore = defineStore('expenses', () => {
  const expenses = ref<Expense[]>([])
  const meta = ref<PaginatedResponse<Expense>['meta'] | null>(null)
  const loading = ref(false)
  const error = ref<string | null>(null)

  // Number of expenses currently queued offline, waiting to sync.
  // Refresh this after addExpense() / syncQueue() to drive a "pending" badge.
  const offlineQueueCount = ref(0)
  const isSyncing = ref(false)
  const lastBatchSavedOffline = ref(false)

  let fetchSeq = 0
  let activeSyncCalls = 0

  function resolveActiveUserId(): number | null {
    const authStore = useAuthStore()
    return authStore.user?.id ?? getTokenUserId(authStore.token)
  }

  async function refreshOfflineQueueCount() {
    const authStore = useAuthStore()
    if (!authStore.isAuthenticated) {
      offlineQueueCount.value = 0
      return
    }
    const activeUserId = resolveActiveUserId()
    if (activeUserId === null) {
      offlineQueueCount.value = 0
      return
    }
    offlineQueueCount.value = await getOfflineQueueCount(activeUserId)
  }

  async function fetchExpenses(filters: ExpenseFilters = {}) {
    const seq = ++fetchSeq
    loading.value = true
    error.value = null
    try {
      const res = await expensesApi.list(filters)
      if (seq === fetchSeq) {
        expenses.value = res.data.data
        meta.value = res.data.meta
      }
      return res.data
    } catch (err: any) {
      if (seq === fetchSeq) {
        error.value = err.response?.data?.error?.message || 'โหลดรายการไม่สำเร็จ'
      }
      throw err
    } finally {
      if (seq === fetchSeq) {
        loading.value = false
      }
    }
  }

  // Tries the network first; if the request fails because the device is
  // offline (no response reaches the server), the expense is queued in
  // IndexedDB instead of being lost. Returns whether it was saved online
  // or queued, so the caller can show the right toast.
  async function addExpense(data: ExpenseFormData): Promise<'online' | 'offline'> {
    error.value = null
    try {
      await expensesApi.create(data)
      return 'online'
    } catch (err: any) {
      if (!err.response) {
        // No response = network/connectivity failure, not a validation error
        await saveExpenseOffline(data, resolveActiveUserId())
        await refreshOfflineQueueCount()
        return 'offline'
      }
      error.value = err.response?.data?.error?.message || 'บันทึกรายการไม่สำเร็จ'
      throw err
    }
  }

  async function addExpensesBatch(items: ExpenseFormData[]) {
    error.value = null
    lastBatchSavedOffline.value = false
    try {
      const res = await expensesApi.createBatch({ expenses: items })
      return res.data.data?.ids || []
    } catch (err: any) {
      if (!err.response) {
        const activeUserId = resolveActiveUserId()
        for (const item of items) {
          await saveExpenseOffline(item, activeUserId)
        }
        await refreshOfflineQueueCount()
        lastBatchSavedOffline.value = true
        return []
      }
      error.value = err.response?.data?.error?.message || 'บันทึกรายการไม่สำเร็จ'
      throw err
    }
  }

  async function updateExpense(id: number, data: Partial<ExpenseFormData>) {
    error.value = null
    try {
      const res = await expensesApi.update(id, data)
      return res.data.data
    } catch (err: any) {
      error.value = err.response?.data?.error?.message || 'แก้ไขรายการไม่สำเร็จ'
      throw err
    }
  }

  async function deleteExpense(id: number) {
    error.value = null
    try {
      await expensesApi.delete(id)
      const hadRow = expenses.value.some((e) => e.id === id)
      expenses.value = expenses.value.filter((e) => e.id !== id)
      if (meta.value && hadRow) {
        meta.value.total = Math.max(0, meta.value.total - 1)
        const perPage = Math.max(1, meta.value.per_page || 20)
        meta.value.total_pages = meta.value.total === 0 ? 0 : Math.ceil(meta.value.total / perPage)
      }
    } catch (err: any) {
      error.value = err.response?.data?.error?.message || 'ลบรายการไม่สำเร็จ'
      throw err
    }
  }

  async function exportCsv(filters: ExpenseFilters = {}) {
    const { page: _page, per_page: _perPage, ...exportParams } = filters
    const res = await expensesApi.exportCsv(exportParams)
    return res.data as Blob
  }

  // Replays anything queued while offline. Call this on the 'online'
  // window event or when the app resumes to foreground — iOS Safari does
  // not support the Background Sync API, so this can't run in the
  // background and must be triggered while the app is actually open.
  async function syncQueue(): Promise<OfflineSyncResult> {
    const authStore = useAuthStore()
    if (!authStore.isAuthenticated) {
      offlineQueueCount.value = 0
      return { synced: 0, remaining: 0, dropped: 0 }
    }
    if (!authStore.user && typeof navigator !== 'undefined' && navigator.onLine) {
      await authStore.fetchMe().catch(() => {})
      if (!authStore.isAuthenticated) {
        offlineQueueCount.value = 0
        return { synced: 0, remaining: 0, dropped: 0 }
      }
    }
    const activeUserId = resolveActiveUserId()
    if (activeUserId === null) {
      await refreshOfflineQueueCount()
      return { synced: 0, remaining: 0, dropped: 0 }
    }
    activeSyncCalls++
    isSyncing.value = true
    try {
      const result = await syncOfflineData(
        (data) => expensesApi.create(data),
        activeUserId
      )
      await refreshOfflineQueueCount()
      if (result.synced > 0) {
        void useBudgetStore().fetchBudgetSummary().catch(() => {})
      }
      return result
    } finally {
      activeSyncCalls--
      isSyncing.value = activeSyncCalls > 0
    }
  }

  function resetState() {
    fetchSeq++
    expenses.value = []
    meta.value = null
    loading.value = false
    error.value = null
    offlineQueueCount.value = 0
    isSyncing.value = false
    lastBatchSavedOffline.value = false
  }

  // Hydrate offline queue badge count on initial store setup
  void refreshOfflineQueueCount().catch(() => {})

  return {
    expenses,
    meta,
    loading,
    error,
    offlineQueueCount,
    isSyncing,
    lastBatchSavedOffline,
    refreshOfflineQueueCount,
    fetchExpenses,
    addExpense,
    addExpensesBatch,
    updateExpense,
    deleteExpense,
    exportCsv,
    syncQueue,
    resetState,
  }
})

