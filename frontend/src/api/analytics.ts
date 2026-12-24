import { apiClient } from './client'
import type { ApiResponse } from '../types/api'
import type {
  AnalyticsSummary,
  AnalyticsTrend,
  AnalyticsCategory,
  AnalyticsCalendar,
  AnalyticsInsights,
} from '../types/analytics'

export interface AnalyticsRangeParams {
  days?: number
  year?: number
  month?: number
}

export const analyticsApi = {
  getSummary: () => apiClient.get<ApiResponse<AnalyticsSummary>>('/analytics/summary'),
  getTrend: (params?: AnalyticsRangeParams) =>
    apiClient.get<ApiResponse<AnalyticsTrend>>('/analytics/trend', { params }),
  getCategories: (params?: AnalyticsRangeParams) =>
    apiClient.get<ApiResponse<AnalyticsCategory[]>>('/analytics/categories', { params }),
  getCalendar: (params?: AnalyticsRangeParams) =>
    apiClient.get<ApiResponse<AnalyticsCalendar[]>>('/analytics/calendar', { params }),
  getInsights: (params?: AnalyticsRangeParams) =>
    apiClient.get<ApiResponse<AnalyticsInsights>>('/analytics/insights', { params }),
}
