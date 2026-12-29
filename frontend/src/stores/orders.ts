import { defineStore } from 'pinia'
import { ref } from 'vue'
import { ordersApi } from '@/api/orders'
import type { OnlineOrder, OnlineOrderFormData } from '@/types/order'

export const useOrdersStore = defineStore('orders', () => {
  const orders = ref<OnlineOrder[]>([])
  const loading = ref(false)
  const error = ref<string | null>(null)

  let fetchSeq = 0

  async function fetchOrders() {
    const seq = ++fetchSeq
    loading.value = true
    error.value = null
    try {
      const res = await ordersApi.list()
      const data = res.data.data ?? []
      if (seq === fetchSeq) {
        orders.value = data
      }
      return data
    } catch (err: any) {
      if (seq === fetchSeq) {
        error.value = err.response?.data?.error?.message || 'โหลดรายการสั่งซื้อไม่สำเร็จ'
      }
      throw err
    } finally {
      if (seq === fetchSeq) {
        loading.value = false
      }
    }
  }

  async function addOrder(data: OnlineOrderFormData) {
    error.value = null
    try {
      const res = await ordersApi.create(data)
      return res.data.data?.id
    } catch (err: any) {
      error.value = err.response?.data?.error?.message || 'เพิ่มรายการสั่งซื้อไม่สำเร็จ'
      throw err
    }
  }

  async function updateOrder(id: number, data: Partial<OnlineOrderFormData>) {
    error.value = null
    try {
      const res = await ordersApi.update(id, data)
      return res.data.data
    } catch (err: any) {
      error.value = err.response?.data?.error?.message || 'แก้ไขรายการสั่งซื้อไม่สำเร็จ'
      throw err
    }
  }

  // There's no dedicated /orders/:id/status route — status is just one
  // of the fields the PUT /orders/:id endpoint accepts, so this is a thin
  // convenience wrapper rather than a separate API call.
  async function updateStatus(id: number, status: string) {
    return updateOrder(id, { status })
  }

  async function deleteOrder(id: number) {
    error.value = null
    try {
      await ordersApi.delete(id)
      orders.value = orders.value.filter(o => o.id !== id)
    } catch (err: any) {
      error.value = err.response?.data?.error?.message || 'ลบรายการสั่งซื้อไม่สำเร็จ'
      throw err
    }
  }

  function resetState() {
    fetchSeq++
    orders.value = []
    loading.value = false
    error.value = null
  }

  return {
    orders,
    loading,
    error,
    fetchOrders,
    addOrder,
    updateOrder,
    updateStatus,
    deleteOrder,
    resetState,
  }
})
