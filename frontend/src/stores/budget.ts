import { defineStore } from 'pinia'
import { ref } from 'vue'
import { budgetApi } from '@/api/budget'
import type { BudgetSummary } from '@/types/budget'

export const useBudgetStore = defineStore('budget', () => {
  const summary = ref<BudgetSummary | null>(null)
  const loading = ref(false)
  const error = ref<string | null>(null)

  let summarySeq = 0

  async function fetchBudgetSummary() {
    const seq = ++summarySeq
    loading.value = true
    error.value = null
    try {
      const res = await budgetApi.getSummary()
      const data = res.data.data ?? null
      if (seq === summarySeq) {
        summary.value = data
      }
      return data
    } catch (err: any) {
      if (seq === summarySeq) {
        error.value = err.response?.data?.error?.message || 'โหลดข้อมูลงบประมาณไม่สำเร็จ'
      }
      throw err
    } finally {
      if (seq === summarySeq) {
        loading.value = false
      }
    }
  }

  async function updateBudget(dailyBudget: number) {
    await budgetApi.update({ daily_budget: dailyBudget })
    // Refetch so `summary` (spent_today, remaining_today, is_over_budget)
    // stays consistent instead of only patching daily_budget locally.
    await fetchBudgetSummary()
  }

  function resetState() {
    summarySeq++
    summary.value = null
    loading.value = false
    error.value = null
  }

  return {
    summary,
    loading,
    error,
    fetchBudgetSummary,
    updateBudget,
    resetState,
  }
})
