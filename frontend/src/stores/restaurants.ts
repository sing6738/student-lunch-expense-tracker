import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { restaurantsApi } from '@/api/restaurants'
import { isSystemRestaurantName } from '@/utils/constants'
import type { Restaurant, Menu } from '@/types/restaurant'

export const useRestaurantsStore = defineStore('restaurants', () => {
  const restaurants = ref<Restaurant[]>([])
  // Cache menus per restaurant_id so switching restaurants in a form
  // doesn't refetch every time.
  const menusByRestaurant = ref<Record<number, Menu[]>>({})
  const loading = ref(false)
  const error = ref<string | null>(null)

  let fetchSeq = 0
  let resetSeq = 0

  const activeRestaurants = computed(() =>
    restaurants.value.filter((r) => r.is_active && !isSystemRestaurantName(r.name))
  )

  async function fetchRestaurants() {
    const seq = ++fetchSeq
    loading.value = true
    error.value = null
    try {
      const res = await restaurantsApi.list()
      const data = (res.data.data ?? []).filter((r) => !isSystemRestaurantName(r.name))
      if (seq === fetchSeq) {
        restaurants.value = data
      }
      return data
    } catch (err: any) {
      if (seq === fetchSeq) {
        error.value = err.response?.data?.error?.message || 'โหลดรายชื่อร้านไม่สำเร็จ'
      }
      throw err
    } finally {
      if (seq === fetchSeq) {
        loading.value = false
      }
    }
  }

  async function fetchMenus(restaurantId: number, force = false): Promise<Menu[]> {
    if (!force && menusByRestaurant.value[restaurantId]) {
      return menusByRestaurant.value[restaurantId]
    }
    const currentReset = resetSeq
    const res = await restaurantsApi.getMenus(restaurantId)
    const data = res.data.data ?? []
    if (currentReset === resetSeq) {
      menusByRestaurant.value[restaurantId] = data
    }
    return data
  }

  async function createRestaurant(name: string): Promise<Restaurant> {
    const res = await restaurantsApi.createRestaurant({ name })
    const created = res.data.data!
    restaurants.value = [...restaurants.value, created].sort((a, b) => a.name.localeCompare(b.name, 'th'))
    menusByRestaurant.value[created.id] = []
    return created
  }

  async function updateRestaurant(id: number, name: string): Promise<Restaurant> {
    const res = await restaurantsApi.updateRestaurant(id, { name })
    const updated = res.data.data!
    restaurants.value = restaurants.value
      .map((r) => (r.id === id ? updated : r))
      .sort((a, b) => a.name.localeCompare(b.name, 'th'))
    return updated
  }

  async function deleteRestaurant(id: number): Promise<void> {
    await restaurantsApi.deleteRestaurant(id)
    restaurants.value = restaurants.value.filter((r) => r.id !== id)
    delete menusByRestaurant.value[id]
  }

  async function createMenu(restaurantId: number, data: { name: string; price: number }): Promise<Menu> {
    const res = await restaurantsApi.createMenu(restaurantId, data)
    const created = res.data.data!
    const current = menusByRestaurant.value[restaurantId] || []
    menusByRestaurant.value[restaurantId] = [...current, created].sort((a, b) => a.name.localeCompare(b.name, 'th'))
    return created
  }

  async function updateMenu(restaurantId: number, menuId: number, data: { name?: string; price?: number }): Promise<Menu> {
    const res = await restaurantsApi.updateMenu(menuId, data)
    const updated = res.data.data!
    const current = menusByRestaurant.value[restaurantId] || []
    menusByRestaurant.value[restaurantId] = current
      .map((m) => (m.id === menuId ? updated : m))
      .sort((a, b) => a.name.localeCompare(b.name, 'th'))
    return updated
  }

  async function deleteMenu(restaurantId: number, menuId: number): Promise<void> {
    await restaurantsApi.deleteMenu(menuId)
    const current = menusByRestaurant.value[restaurantId] || []
    menusByRestaurant.value[restaurantId] = current.filter((m) => m.id !== menuId)
  }

  function resetState() {
    fetchSeq++
    resetSeq++
    restaurants.value = []
    menusByRestaurant.value = {}
    loading.value = false
    error.value = null
  }

  return {
    restaurants,
    menusByRestaurant,
    loading,
    error,
    activeRestaurants,
    fetchRestaurants,
    fetchMenus,
    createRestaurant,
    updateRestaurant,
    deleteRestaurant,
    createMenu,
    updateMenu,
    deleteMenu,
    resetState,
  }
})
