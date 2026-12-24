import { apiClient } from './client'
import type { ApiResponse } from '../types/api'
import type { User } from '../types/auth'

export interface TelegramLinkStatus {
  linked: boolean
  linked_at: string | null
}

export interface TelegramLinkCodeResponse {
  code: string
  expires_at: string
}

export const profileApi = {
  get: () => apiClient.get<ApiResponse<User>>('/profile'),
  update: (data: Partial<User> & { password?: string }) => apiClient.put<ApiResponse>('/profile', data),
  getTelegramStatus: () => apiClient.get<ApiResponse<TelegramLinkStatus>>('/profile/telegram-status'),
  createTelegramCode: () => apiClient.post<ApiResponse<TelegramLinkCodeResponse>>('/profile/telegram-code'),
  unlinkTelegram: () => apiClient.delete<ApiResponse>('/profile/telegram-link'),
}
