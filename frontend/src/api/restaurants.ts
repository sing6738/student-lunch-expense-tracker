import { apiClient } from './client'
import type { ApiResponse } from '../types/api'
import type { Restaurant, Menu } from '../types/restaurant'

export const restaurantsApi = {
  list: () => apiClient.get<ApiResponse<Restaurant[]>>('/restaurants'),
  createRestaurant: (data: { name: string }) => apiClient.post<ApiResponse<Restaurant>>('/restaurants', data),
  updateRestaurant: (id: number, data: { name: string }) => apiClient.put<ApiResponse<Restaurant>>(`/restaurants/${id}`, data),
  deleteRestaurant: (id: number) => apiClient.delete<ApiResponse>(`/restaurants/${id}`),
  getMenus: (restaurantId: number) => apiClient.get<ApiResponse<Menu[]>>(`/restaurants/${restaurantId}/menus`),
  createMenu: (restaurantId: number, data: { name: string; price: number }) =>
    apiClient.post<ApiResponse<Menu>>(`/restaurants/${restaurantId}/menus`, data),
  getMenu: (menuId: number) => apiClient.get<ApiResponse<Menu>>(`/menus/${menuId}`),
  updateMenu: (menuId: number, data: { name?: string; price?: number }) =>
    apiClient.put<ApiResponse<Menu>>(`/menus/${menuId}`, data),
  deleteMenu: (menuId: number) => apiClient.delete<ApiResponse>(`/menus/${menuId}`),
}
