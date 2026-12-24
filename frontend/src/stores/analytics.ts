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

  async function fetchSummary() {
    const res = await analyticsApi.getSummary()
    summary.value = res.data.data ?? null
    return summary.value
  }

  async function fetchTrend(params?: AnalyticsRangeParams) {
    const res = await analyticsApi.getTrend(params)
    trend.value = res.data.data ?? null
    return trend.value
  }

  async function fetchCategories(params?: AnalyticsRangeParams) {
    const res = await analyticsApi.getCategories(params)
    categories.value = res.data.data ?? []
    return categories.value
  }

  async function fetchCalendar(params?: AnalyticsRangeParams) {
    const res = await analyticsApi.getCalendar(params)
    calendar.value = res.data.data ?? []
    return calendar.value
  }

  async function fetchInsights(params?: AnalyticsRangeParams) {
    const res = await analyticsApi.getInsights(params)
    insights.value = res.data.data ?? null
    return insights.value
  }

  async function fetchAll(params?: AnalyticsRangeParams) {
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
      error.value = err.response?.data?.error?.message || 'โหลดข้อมูลวิเคราะห์ไม่สำเร็จ'
      throw err
    } finally {
      loading.value = false
    }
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
  }
})
