import { defineStore } from 'pinia'
import { ref } from 'vue'
import { monthlyBudgetApi } from '@/api/monthlyBudget'
import type { MonthlyBudget, MonthlyBudgetSummary } from '@/types/monthlyBudget'

export const useMonthlyBudgetStore = defineStore('monthlyBudget', () => {
  const current = ref<MonthlyBudget | null>(null)
  const summary = ref<MonthlyBudgetSummary | null>(null)
  const loading = ref(false)
  const error = ref<string | null>(null)

  let budgetSeq = 0
  let summarySeq = 0
  let budgetPending = false
  let summaryPending = false

  function updateLoading() {
    loading.value = budgetPending || summaryPending
  }

  // year/month default to the current month on the backend when omitted,
  // so callers can just do fetchMonthlyBudget() for "this month".
  async function fetchMonthlyBudget(year?: number, month?: number) {
    const seq = ++budgetSeq
    budgetPending = true
    updateLoading()
    error.value = null
    try {
      const res = await monthlyBudgetApi.get(year, month)
      const data = res.data.data ?? null
      if (seq === budgetSeq) {
        current.value = data
      }
      return data
    } catch (err: any) {
      if (seq === budgetSeq) {
        error.value = err.response?.data?.error?.message || 'โหลดงบประมาณรายเดือนไม่สำเร็จ'
      }
      throw err
    } finally {
      if (seq === budgetSeq) {
        budgetPending = false
        updateLoading()
      }
    }
  }

  async function saveMonthlyBudget(data: Partial<MonthlyBudget>) {
    const res = await monthlyBudgetApi.update(data)
    // Refetch to get server-computed fields (total_fixed, remaining_for_variable)
    await fetchMonthlyBudget(data.year, data.month)
    return res.data.data
  }

  // Returns null (not throwing) when the user hasn't set up a budget for
  // that month yet — the backend returns 404 in that case, which is a
  // normal "not configured" state here, not an error to surface.
  async function fetchSummary(year?: number, month?: number) {
    const seq = ++summarySeq
    summaryPending = true
    updateLoading()
    error.value = null
    try {
      const res = await monthlyBudgetApi.getSummary(year, month)
      const data = res.data.data ?? null
      if (seq === summarySeq) {
        summary.value = data
      }
      return data
    } catch (err: any) {
      if (err.response?.status === 404) {
        if (seq === summarySeq) {
          summary.value = null
        }
        return null
      }
      if (seq === summarySeq) {
        error.value = err.response?.data?.error?.message || 'โหลดสรุปงบประมาณไม่สำเร็จ'
      }
      throw err
    } finally {
      if (seq === summarySeq) {
        summaryPending = false
        updateLoading()
      }
    }
  }

  function resetState() {
    budgetSeq++
    summarySeq++
    budgetPending = false
    summaryPending = false
    current.value = null
    summary.value = null
    loading.value = false
    error.value = null
  }

  return {
    current,
    summary,
    loading,
    error,
    fetchMonthlyBudget,
    saveMonthlyBudget,
    fetchSummary,
    resetState,
  }
})
