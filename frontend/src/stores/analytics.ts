import { defineStore } from 'pinia'
import { ref } from 'vue'
import { analyticsApi, type AnalyticsRangeParams } from '@/api/analytics'
import type {
  AnalyticsSummary,
  AnalyticsTrend,
  AnalyticsCategory,
  AnalyticsCalendar,
  AnalyticsInsights,
} from '@/types/analytics'

export const useAnalyticsStore = defineStore('analytics', () => {
  const summary = ref<AnalyticsSummary | null>(null)
  const trend = ref<AnalyticsTrend | null>(null)
  const categories = ref<AnalyticsCategory[]>([])
  const calendar = ref<AnalyticsCalendar[]>([])
  const insights = ref<AnalyticsInsights | null>(null)
  const loading = ref(false)
  const error = ref<string | null>(null)

  let summarySeq = 0
  let trendSeq = 0
  let categoriesSeq = 0
  let calendarSeq = 0
  let insightsSeq = 0
  let fetchAllSeq = 0

  async function fetchSummary() {
    const seq = ++summarySeq
    const res = await analyticsApi.getSummary()
    const data = res.data.data ?? null
    if (seq === summarySeq) {
      summary.value = data
    }
    return data
  }

  async function fetchTrend(params?: AnalyticsRangeParams) {
    const seq = ++trendSeq
    const res = await analyticsApi.getTrend(params)
    const data = res.data.data ?? null
    if (seq === trendSeq) {
      trend.value = data
    }
    return data
  }

  async function fetchCategories(params?: AnalyticsRangeParams) {
    const seq = ++categoriesSeq
    const res = await analyticsApi.getCategories(params)
    const data = res.data.data ?? []
    if (seq === categoriesSeq) {
      categories.value = data
    }
    return data
  }

  async function fetchCalendar(params?: AnalyticsRangeParams) {
    const seq = ++calendarSeq
    const res = await analyticsApi.getCalendar(params)
    const data = res.data.data ?? []
    if (seq === calendarSeq) {
      calendar.value = data
    }
    return data
  }

  async function fetchInsights(params?: AnalyticsRangeParams) {
    const seq = ++insightsSeq
    const res = await analyticsApi.getInsights(params)
    const data = res.data.data ?? null
    if (seq === insightsSeq) {
      insights.value = data
    }
    return data
  }

  async function fetchAll(params?: AnalyticsRangeParams) {
    const seq = ++fetchAllSeq
    loading.value = true
    error.value = null
    try {
      await Promise.all([
        fetchSummary(),
        fetchTrend(params),
        fetchCategories(params),
        fetchCalendar({ days: 30 }),
        fetchInsights(params),
      ])
    } catch (err: any) {
      if (seq === fetchAllSeq) {
        error.value = err.response?.data?.error?.message || 'โหลดข้อมูลวิเคราะห์ไม่สำเร็จ'
      }
      throw err
    } finally {
      if (seq === fetchAllSeq) {
        loading.value = false
      }
    }
  }

  function resetState() {
    summarySeq++
    trendSeq++
    categoriesSeq++
    calendarSeq++
    insightsSeq++
    fetchAllSeq++
    summary.value = null
    trend.value = null
    categories.value = []
    calendar.value = []
    insights.value = null
    loading.value = false
    error.value = null
  }

  return {
    summary,
    trend,
    categories,
    calendar,
    insights,
    loading,
    error,
    fetchSummary,
    fetchTrend,
    fetchCategories,
    fetchCalendar,
    fetchInsights,
    fetchAll,
    resetState,
  }
})
