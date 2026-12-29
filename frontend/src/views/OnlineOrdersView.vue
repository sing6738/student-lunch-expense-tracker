<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { useOrdersStore } from '@/stores/orders'
import { useBudgetStore } from '@/stores/budget'
import { useFormat } from '@/composables/useFormat'
import { useAnimatedNumber } from '@/composables/useAnimatedNumber'
import { ORDER_STATUSES } from '@/utils/constants'
import type { OnlineOrder, OnlineOrderFormData } from '@/types/order'
import LoadingSpinner from '@/components/common/LoadingSpinner.vue'
import EmptyState from '@/components/common/EmptyState.vue'
import Button from 'primevue/button'
import Dialog from 'primevue/dialog'
import InputText from 'primevue/inputtext'
import InputNumber from 'primevue/inputnumber'
import Select from 'primevue/select'
import Textarea from 'primevue/textarea'
import { useToast } from 'primevue/usetoast'
import { useConfirm } from 'primevue/useconfirm'

const ordersStore = useOrdersStore()
const budgetStore = useBudgetStore()
const { formatTHB, formatDateShortTH, formatDateInput } = useFormat()
const toast = useToast()
const confirm = useConfirm()

const PLATFORMS = ['Shopee', 'Lazada', 'Grab', 'LINE MAN', 'TikTok Shop', 'อื่นๆ']

interface OrderFormState {
  platform: string
  store_name: string
  item_name: string
  price: number | null
  shipping_cost: number | null
  status: string
  date: string
  tracking_number: string
  note: string
}

const statusFilter = ref<string>('all')
const showDialog = ref(false)
const editingOrder = ref<OnlineOrder | null>(null)
const saving = ref(false)
const updatingOrderId = ref<number | null>(null)
const formError = ref('')
const formShakeKey = ref(0)

const form = ref<OrderFormState>({
  platform: 'Shopee',
  store_name: '',
  item_name: '',
  price: 0,
  shipping_cost: 0,
  status: 'ordered',
  date: formatDateInput(new Date()),
  tracking_number: '',
  note: ''
})

const platformOptions = computed(() => {
  const current = (form.value.platform || '').trim()
  if (current && !PLATFORMS.includes(current)) {
    return [current, ...PLATFORMS]
  }
  return PLATFORMS
})

const filteredOrders = computed(() => {
  if (statusFilter.value === 'all') return ordersStore.orders
  return ordersStore.orders.filter((o) => normalizeStatus(o.status) === statusFilter.value)
})

const totalSpent = computed(() => {
  return ordersStore.orders
    .filter((o) => normalizeStatus(o.status) !== 'cancelled')
    .reduce((sum, o) => sum + (o.price || 0) + (o.shipping_cost || 0), 0)
})

const activeShippingCount = computed(() => {
  return ordersStore.orders.filter((o) => {
    const s = normalizeStatus(o.status)
    return s === 'ordered' || s === 'shipping'
  }).length
})

const totalOrderCount = computed(() => ordersStore.orders.length)

const animatedOrderCount = useAnimatedNumber(totalOrderCount)
const animatedActiveShipping = useAnimatedNumber(activeShippingCount)
const animatedTotalSpent = useAnimatedNumber(totalSpent)

function normalizeStatus(status: string): string {
  const s = (status || '').trim()
  if (s === 'สั่งซื้อแล้ว' || s === 'สั่งแล้ว') return 'ordered'
  if (s === 'กำลังจัดส่ง' || s === 'กำลังส่ง') return 'shipping'
  if (s === 'ส่งถึงแล้ว' || s === 'ได้รับแล้ว') return 'delivered'
  if (s === 'ยกเลิก') return 'cancelled'
  return s || 'ordered'
}

function getStatusMeta(status: string) {
  const norm = normalizeStatus(status)
  return ORDER_STATUSES.find((s) => s.value === norm) || { value: norm, label: status || 'สั่งแล้ว', color: 'neutral' }
}

function getBadgeClass(color: string) {
  switch (color) {
    case 'warn':
      return 'badge-mango'
    case 'info':
      return 'badge-primary'
    case 'success':
      return 'badge-success'
    case 'danger':
      return 'badge-danger'
    default:
      return 'badge-neutral'
  }
}

function refreshBudgetQuietly() {
  void budgetStore.fetchBudgetSummary().catch(() => {})
}

function triggerFormError(message: string) {
  formError.value = message
  formShakeKey.value += 1
  toast.add({
    severity: 'warn',
    summary: 'กรุณาตรวจสอบข้อมูล',
    detail: message,
    life: 3200
  })
}

function openAddDialog() {
  editingOrder.value = null
  formError.value = ''
  form.value = {
    platform: 'Shopee',
    store_name: '',
    item_name: '',
    price: 0,
    shipping_cost: 0,
    status: 'ordered',
    date: formatDateInput(new Date()),
    tracking_number: '',
    note: ''
  }
  showDialog.value = true
}

function openEditDialog(order: OnlineOrder) {
  editingOrder.value = order
  formError.value = ''
  form.value = {
    platform: order.platform || 'Shopee',
    store_name: order.store_name || '',
    item_name: order.item_name || '',
    price: order.price ?? 0,
    shipping_cost: order.shipping_cost ?? 0,
    status: normalizeStatus(order.status),
    date: order.order_date || formatDateInput(new Date()),
    tracking_number: order.tracking_number || '',
    note: order.note || ''
  }
  showDialog.value = true
}

async function handleSave() {
  if (saving.value) return
  formError.value = ''

  const platform = (form.value.platform || '').trim()
  const storeName = (form.value.store_name || '').trim()
  const itemName = (form.value.item_name || '').trim()
  const trackingNumber = (form.value.tracking_number || '').trim()
  const note = (form.value.note || '').trim()
  const status = normalizeStatus(form.value.status)
  const dateStr = (form.value.date || '').trim()

  if (!platform || platform.length > 50) {
    triggerFormError('กรุณาเลือกแพลตฟอร์ม (ไม่เกิน 50 ตัวอักษร)')
    return
  }
  if (!dateStr) {
    triggerFormError('กรุณาระบุวันที่สั่งซื้อ')
    return
  }
  if (!storeName) {
    triggerFormError('โปรดระบุชื่อร้านค้า')
    return
  }
  if (storeName.length > 100) {
    triggerFormError('ชื่อร้านค้าต้องไม่เกิน 100 ตัวอักษร')
    return
  }
  if (!itemName) {
    triggerFormError('โปรดระบุชื่อรายการสินค้า')
    return
  }
  if (itemName.length > 100) {
    triggerFormError('ชื่อรายการสินค้าต้องไม่เกิน 100 ตัวอักษร')
    return
  }
  if (trackingNumber.length > 100) {
    triggerFormError('เลขพัสดุต้องไม่เกิน 100 ตัวอักษร')
    return
  }
  if (note.length > 200) {
    triggerFormError('หมายเหตุต้องไม่เกิน 200 ตัวอักษร')
    return
  }

  const rawPrice = form.value.price
  const rawShipping = form.value.shipping_cost
  if (rawPrice === null || rawPrice === undefined || !Number.isFinite(Number(rawPrice)) || Number(rawPrice) < 0) {
    triggerFormError('กรุณาระบุราคาสินค้าเป็นตัวเลขที่มากกว่าหรือเท่ากับ 0 บาท')
    return
  }
  if (
    rawShipping === null ||
    rawShipping === undefined ||
    !Number.isFinite(Number(rawShipping)) ||
    Number(rawShipping) < 0
  ) {
    triggerFormError('กรุณาระบุค่าจัดส่งเป็นตัวเลขที่มากกว่าหรือเท่ากับ 0 บาท')
    return
  }

  const priceNum = Number(rawPrice)
  const shippingNum = Number(rawShipping)
  if (status !== 'cancelled' && priceNum + shippingNum <= 0) {
    triggerFormError('ยอดรวม (ราคาสินค้า + ค่าจัดส่ง) ต้องมากกว่า 0 บาท ยกเว้นคำสั่งซื้อที่ยกเลิก')
    return
  }

  const payload: OnlineOrderFormData = {
    platform,
    store_name: storeName,
    item_name: itemName,
    price: priceNum,
    shipping_cost: shippingNum,
    status,
    date: dateStr,
    tracking_number: trackingNumber,
    note,
  }

  saving.value = true
  try {
    if (editingOrder.value) {
      await ordersStore.updateOrder(editingOrder.value.id, payload)
      toast.add({ severity: 'success', summary: 'สำเร็จ', detail: 'แก้ไขคำสั่งซื้อเรียบร้อยแล้ว', life: 2500 })
    } else {
      await ordersStore.addOrder(payload)
      toast.add({ severity: 'success', summary: 'สำเร็จ', detail: 'เพิ่มคำสั่งซื้อเรียบร้อยแล้ว', life: 2500 })
    }
    showDialog.value = false
    await ordersStore.fetchOrders()
    refreshBudgetQuietly()
  } catch (err: any) {
    toast.add({
      severity: 'error',
      summary: 'ข้อผิดพลาด',
      detail: err?.response?.data?.error?.message || 'ไม่สามารถบันทึกคำสั่งซื้อได้',
      life: 3000
    })
  } finally {
    saving.value = false
  }
}

async function handleQuickStatus(order: OnlineOrder, newStatus: string) {
  if (updatingOrderId.value === order.id) return
  if (normalizeStatus(order.status) === newStatus) return
  updatingOrderId.value = order.id
  try {
    await ordersStore.updateStatus(order.id, newStatus)
    await ordersStore.fetchOrders()
    refreshBudgetQuietly()
    toast.add({ severity: 'success', summary: 'อัปเดตสถานะแล้ว', life: 2000 })
  } catch (err: any) {
    toast.add({
      severity: 'error',
      summary: 'อัปเดตสถานะไม่สำเร็จ',
      detail: err?.response?.data?.error?.message || 'กรุณาลองใหม่อีกครั้ง',
      life: 3000
    })
  } finally {
    updatingOrderId.value = null
  }
}

function confirmDelete(order: OnlineOrder) {
  confirm.require({
    message: `ต้องการลบรายการ "${order.item_name}" ใช่หรือไม่?`,
    header: 'ยืนยันการลบ',
    icon: 'pi pi-exclamation-triangle',
    acceptLabel: 'ลบรายการ',
    rejectLabel: 'ยกเลิก',
    acceptClass: 'p-button-danger',
    accept: async () => {
      try {
        await ordersStore.deleteOrder(order.id)
        refreshBudgetQuietly()
        toast.add({ severity: 'success', summary: 'ลบสำเร็จ', life: 2000 })
      } catch (err: any) {
        toast.add({
          severity: 'error',
          summary: 'ลบรายการไม่สำเร็จ',
          detail: err?.response?.data?.error?.message || 'กรุณาลองใหม่อีกครั้ง',
          life: 3000
        })
      }
    }
  })
}

async function copyTracking(tracking: string) {
  try {
    if (!navigator.clipboard?.writeText) {
      throw new Error('Clipboard API unavailable')
    }
    await navigator.clipboard.writeText(tracking)
    toast.add({ severity: 'info', summary: 'คัดลอกเลขพัสดุแล้ว', detail: tracking, life: 2000 })
  } catch {
    toast.add({
      severity: 'warn',
      summary: 'ไม่สามารถคัดลอกอัตโนมัติได้',
      detail: `กรุณาคัดลอกเลขพัสดุด้วยตนเอง: ${tracking}`,
      life: 3500
    })
  }
}

async function loadOrders() {
  try {
    await ordersStore.fetchOrders()
  } catch {
    // Handled in store
  }
}

onMounted(() => {
  loadOrders()
})
</script>

<template>
  <div class="orders-page">
    <div class="page-header-row stagger-enter" style="--stagger: 0">
      <div class="header-left">
        <p class="editorial-eyebrow">ติดตามการจัดส่งและค่าใช้จ่าย</p>
        <h1 class="page-title">คำสั่งซื้อออนไลน์</h1>
        <p class="page-subtitle">รวบรวมรายการสั่งอาหาร ของใช้ และเลขพัสดุไว้ในหน้าเดียว</p>
      </div>

      <Button label="เพิ่มคำสั่งซื้อ" icon="pi pi-plus" @click="openAddDialog" />
    </div>

    <!-- Summary Strip -->
    <div class="summary-grid stagger-enter" style="--stagger: 1">
      <div class="app-card stat-card">
        <span class="stat-label">รายการทั้งหมด</span>
        <strong class="stat-value tabular-nums">{{ animatedOrderCount }} รายการ</strong>
      </div>
      <div class="app-card stat-card">
        <span class="stat-label">รอจัดส่ง / กำลังส่ง</span>
        <strong class="stat-value tabular-nums accent">{{ animatedActiveShipping }} รายการ</strong>
      </div>
      <div class="app-card stat-card">
        <span class="stat-label">ยอดสั่งซื้อรวม</span>
        <strong class="stat-value tabular-nums primary">{{ formatTHB(animatedTotalSpent) }}</strong>
      </div>
    </div>

    <!-- Status Filter Tabs -->
    <div class="segmented-control status-segmented stagger-enter" style="--stagger: 2" role="tablist" aria-label="กรองตามสถานะ">
      <button
        type="button"
        role="tab"
        :aria-selected="statusFilter === 'all'"
        class="segmented-btn"
        :class="{ 'is-active': statusFilter === 'all' }"
        @click="statusFilter = 'all'"
      >
        ทั้งหมด ({{ ordersStore.orders.length }})
      </button>
      <button
        v-for="st in ORDER_STATUSES"
        :key="st.value"
        type="button"
        role="tab"
        :aria-selected="statusFilter === st.value"
        class="segmented-btn"
        :class="{ 'is-active': statusFilter === st.value }"
        @click="statusFilter = st.value"
      >
        {{ st.label }}
      </button>
    </div>

    <!-- Error -->
    <div v-if="ordersStore.error" class="error-banner" role="alert">
      <i class="pi pi-exclamation-triangle" aria-hidden="true"></i>
      <span class="flex-1">{{ ordersStore.error }}</span>
      <Button label="ลองใหม่" size="small" outlined @click="loadOrders" />
    </div>

    <!-- Loading -->
    <LoadingSpinner v-else-if="ordersStore.loading" label="กำลังโหลดรายการคำสั่งซื้อ..." />

    <!-- Empty -->
    <div v-else-if="filteredOrders.length === 0" class="app-card">
      <EmptyState
        v-if="ordersStore.orders.length === 0"
        icon="pi pi-shopping-bag"
        title="ยังไม่มีรายการคำสั่งซื้อ"
        message="บันทึกรายการสั่งซื้อออนไลน์เพื่อติดตามสถานะจัดส่งและยอดใช้จ่ายในแต่ละวัน"
        actionLabel="เพิ่มคำสั่งซื้อแรก"
        actionIcon="pi pi-plus"
        :onAction="openAddDialog"
      />
      <EmptyState
        v-else
        icon="pi pi-filter"
        title="ไม่พบคำสั่งซื้อในสถานะนี้"
        message="ลองเปลี่ยนตัวกรองสถานะเพื่อดูรายการทั้งหมดที่บันทึกไว้"
        actionLabel="แสดงทั้งหมด"
        actionIcon="pi pi-refresh"
        :onAction="() => { statusFilter = 'all' }"
      />
    </div>

    <!-- Orders List -->
    <TransitionGroup v-else name="list-motion" tag="div" class="orders-list">
      <article v-for="order in filteredOrders" :key="order.id" class="app-card order-card">
        <div class="order-top">
          <div class="order-meta">
            <span class="badge badge-neutral">{{ order.platform }}</span>
            <span class="order-date tabular-nums">{{ formatDateShortTH(order.order_date) }}</span>
          </div>
          <span :class="['badge', getBadgeClass(getStatusMeta(order.status).color)]">
            {{ getStatusMeta(order.status).label }}
          </span>
        </div>

        <div class="order-body">
          <div class="order-info">
            <h3 class="order-item">{{ order.item_name }}</h3>
            <p class="order-store">
              <i class="pi pi-shop" aria-hidden="true"></i>
              <span>{{ order.store_name }}</span>
            </p>
          </div>
          <div class="order-price-box">
            <strong class="order-total tabular-nums">
              {{ formatTHB((order.price || 0) + (order.shipping_cost || 0)) }}
            </strong>
            <span v-if="order.shipping_cost > 0" class="shipping-sub tabular-nums">
              ค่าส่ง {{ formatTHB(order.shipping_cost) }}
            </span>
          </div>
        </div>

        <div v-if="order.tracking_number || order.note" class="order-extra">
          <button
            v-if="order.tracking_number"
            type="button"
            class="tracking-pill"
            :aria-label="`คัดลอกเลขพัสดุ ${order.tracking_number}`"
            title="แตะเพื่อคัดลอกเลขพัสดุ"
            @click="copyTracking(order.tracking_number)"
          >
            <i class="pi pi-truck" aria-hidden="true"></i>
            <span class="tabular-nums">{{ order.tracking_number }}</span>
            <i class="pi pi-copy" aria-hidden="true"></i>
          </button>
          <p v-if="order.note" class="order-note">{{ order.note }}</p>
        </div>

        <div class="order-actions">
          <Select
            :modelValue="normalizeStatus(order.status)"
            :options="ORDER_STATUSES"
            optionLabel="label"
            optionValue="value"
            :disabled="updatingOrderId === order.id"
            :loading="updatingOrderId === order.id"
            :aria-label="`เปลี่ยนสถานะคำสั่งซื้อ ${order.item_name}`"
            class="status-select"
            @update:modelValue="(val) => handleQuickStatus(order, val)"
          />
          <div class="icon-actions">
            <Button
              icon="pi pi-pencil"
              text
              rounded
              :disabled="updatingOrderId === order.id"
              :aria-label="`แก้ไขคำสั่งซื้อ ${order.item_name}`"
              @click="openEditDialog(order)"
            />
            <Button
              icon="pi pi-trash"
              text
              rounded
              severity="danger"
              :disabled="updatingOrderId === order.id"
              :aria-label="`ลบคำสั่งซื้อ ${order.item_name}`"
              @click="confirmDelete(order)"
            />
          </div>
        </div>
      </article>
    </TransitionGroup>

    <!-- Add / Edit Dialog -->
    <Dialog
      v-model:visible="showDialog"
      :header="editingOrder ? 'แก้ไขคำสั่งซื้อ' : 'เพิ่มคำสั่งซื้อออนไลน์'"
      modal
      :style="{ width: '92vw', maxWidth: '500px' }"
    >
      <form class="order-form" @submit.prevent="handleSave">
        <div
          v-if="formError"
          :key="formShakeKey"
          class="inline-form-error shake-error"
          role="alert"
        >
          <i class="pi pi-exclamation-circle" aria-hidden="true"></i>
          <span>{{ formError }}</span>
        </div>

        <div class="form-row-2">
          <div class="form-group">
            <label class="form-label" for="order-platform">แพลตฟอร์ม</label>
            <Select v-model="form.platform" inputId="order-platform" :options="platformOptions" fluid />
          </div>
          <div class="form-group">
            <label class="form-label" for="order-date">วันที่สั่งซื้อ</label>
            <InputText id="order-date" v-model="form.date" type="date" fluid />
          </div>
        </div>

        <div class="form-group">
          <label class="form-label" for="order-store">ชื่อร้านค้า *</label>
          <InputText
            id="order-store"
            v-model="form.store_name"
            maxlength="100"
            placeholder="เช่น ร้านขนมปังโฮมเมด"
            fluid
            @input="formError = ''"
          />
        </div>

        <div class="form-group">
          <label class="form-label" for="order-item">รายการสินค้า *</label>
          <InputText
            id="order-item"
            v-model="form.item_name"
            maxlength="100"
            placeholder="เช่น แซนด์วิชอกไก่ / กาแฟเย็น"
            fluid
            @input="formError = ''"
          />
        </div>

        <div class="form-row-2">
          <div class="form-group">
            <label class="form-label" for="order-price">ราคาสินค้า (บาท)</label>
            <InputNumber
              v-model="form.price"
              inputId="order-price"
              :min="0"
              :maxFractionDigits="2"
              suffix=" บาท"
              fluid
              @update:modelValue="formError = ''"
            />
          </div>
          <div class="form-group">
            <label class="form-label" for="order-shipping">ค่าจัดส่ง (บาท)</label>
            <InputNumber
              v-model="form.shipping_cost"
              inputId="order-shipping"
              :min="0"
              :maxFractionDigits="2"
              suffix=" บาท"
              fluid
              @update:modelValue="formError = ''"
            />
          </div>
        </div>

        <div class="form-row-2">
          <div class="form-group">
            <label class="form-label" for="order-status">สถานะ</label>
            <Select
              v-model="form.status"
              inputId="order-status"
              :options="ORDER_STATUSES"
              optionLabel="label"
              optionValue="value"
              fluid
              @update:modelValue="formError = ''"
            />
          </div>
          <div class="form-group">
            <label class="form-label" for="order-tracking">เลขพัสดุ (ถ้ามี)</label>
            <InputText
              id="order-tracking"
              v-model="form.tracking_number"
              maxlength="100"
              placeholder="เช่น TH0123456"
              fluid
            />
          </div>
        </div>

        <div class="form-group">
          <div class="label-counter-row">
            <label class="form-label" for="order-note">หมายเหตุ</label>
            <span class="char-counter tabular-nums">{{ (form.note || '').length }}/200</span>
          </div>
          <Textarea
            id="order-note"
            v-model="form.note"
            maxlength="200"
            rows="2"
            placeholder="รายละเอียดเพิ่มเติม..."
            fluid
          />
        </div>

        <div class="dialog-footer">
          <Button type="button" label="ยกเลิก" severity="secondary" outlined @click="showDialog = false" />
          <Button
            type="submit"
            :label="editingOrder ? 'บันทึกการแก้ไข' : 'เพิ่มคำสั่งซื้อ'"
            icon="pi pi-check"
            :loading="saving"
            :disabled="saving"
          />
        </div>
      </form>
    </Dialog>
  </div>
</template>

<style scoped>
.orders-page {
  max-width: 820px;
  margin: 0 auto;
  display: flex;
  flex-direction: column;
  gap: 1.15rem;
  padding-bottom: 2rem;
}

.page-header-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  flex-wrap: wrap;
  gap: 0.75rem;
}

.header-left {
  display: flex;
  flex-direction: column;
  gap: 0.1rem;
}

.summary-grid {
  display: grid;
  grid-template-columns: repeat(1, minmax(0, 1fr));
  gap: 0.75rem;
}

@media (min-width: 640px) {
  .summary-grid {
    grid-template-columns: repeat(3, minmax(0, 1fr));
  }
}

.stat-card {
  display: flex;
  flex-direction: column;
  gap: 0.2rem;
}

.stat-label {
  font-size: 0.78rem;
  color: var(--text-muted);
}

.stat-value {
  font-size: 1.2rem;
  font-weight: 800;
  color: var(--text-main);
}

.stat-value.primary {
  color: var(--primary-color);
}

.stat-value.accent {
  color: var(--mango-dark);
}

.status-segmented {
  max-width: 100%;
  overflow-x: auto;
  scrollbar-width: none;
}

.status-segmented::-webkit-scrollbar {
  display: none;
}

.status-segmented .segmented-btn {
  white-space: nowrap;
  flex: 1 0 auto;
}

.error-banner {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.75rem;
  padding: 1rem;
  border-radius: var(--border-radius);
  background: var(--warning-coral-light);
  border: 1px solid rgba(200, 50, 43, 0.25);
  color: var(--warning-coral);
}

.flex-1 {
  flex: 1;
  min-width: 180px;
}

.orders-list {
  display: flex;
  flex-direction: column;
  gap: 0.85rem;
}

.order-card {
  display: flex;
  flex-direction: column;
  gap: 0.75rem;
}

.order-top {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 0.5rem;
}

.order-meta {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  flex-wrap: wrap;
}

.order-date {
  font-size: 0.78rem;
  color: var(--text-muted);
}

.order-body {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 0.75rem;
}

.order-info {
  min-width: 0;
}

.order-item {
  margin: 0;
  font-size: 1.05rem;
  font-weight: 700;
  color: var(--text-main);
  overflow-wrap: anywhere;
}

.order-store {
  margin: 0.2rem 0 0;
  font-size: 0.825rem;
  color: var(--text-muted);
  display: flex;
  align-items: center;
  gap: 0.35rem;
}

.order-price-box {
  text-align: right;
  flex-shrink: 0;
}

.order-total {
  display: block;
  font-size: 1.15rem;
  font-weight: 800;
  color: var(--primary-color);
}

.shipping-sub {
  font-size: 0.75rem;
  color: var(--text-muted);
}

.order-extra {
  display: flex;
  flex-direction: column;
  gap: 0.45rem;
}

.tracking-pill {
  align-self: flex-start;
  display: inline-flex;
  align-items: center;
  gap: 0.4rem;
  min-height: 40px;
  padding: 0.35rem 0.8rem;
  border-radius: var(--border-radius-full);
  border: 1px dashed var(--surface-border-strong);
  background: var(--surface-ground);
  color: var(--text-main);
  font-size: 0.8rem;
  font-family: inherit;
  cursor: pointer;
  transition:
    background-color var(--transition-fast),
    border-color var(--transition-fast),
    color var(--transition-fast),
    transform var(--duration-instant) var(--ease-out-quart);
}

.tracking-pill:hover {
  background: var(--primary-light);
  border-color: var(--primary-color);
  color: var(--primary-color);
}

.tracking-pill:active {
  transform: scale(0.97);
}

.order-note {
  margin: 0;
  font-size: 0.8rem;
  color: var(--text-muted);
  background: var(--surface-ground);
  padding: 0.5rem 0.75rem;
  border-radius: var(--border-radius-sm);
  overflow-wrap: anywhere;
}

.order-actions {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 0.75rem;
  padding-top: 0.65rem;
  border-top: 1px solid var(--surface-border);
}

.status-select {
  min-width: 140px;
}

.icon-actions {
  display: flex;
  align-items: center;
  gap: 0.25rem;
}

.icon-actions :deep(.p-button) {
  width: 44px;
  height: 44px;
}

.order-form {
  display: flex;
  flex-direction: column;
  gap: 0.9rem;
}

.inline-form-error {
  display: flex;
  align-items: flex-start;
  gap: 0.45rem;
  padding: 0.65rem 0.85rem;
  border-radius: var(--border-radius-sm);
  background: var(--warning-coral-light);
  border: 1px solid rgba(200, 50, 43, 0.28);
  color: var(--warning-coral);
  font-size: 0.84rem;
  font-weight: 600;
}

.label-counter-row {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  gap: 0.5rem;
}

.char-counter {
  font-size: 0.74rem;
  color: var(--text-light);
}

.form-row-2 {
  display: grid;
  grid-template-columns: repeat(1, minmax(0, 1fr));
  gap: 0.75rem;
}

@media (min-width: 520px) {
  .form-row-2 {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}

.dialog-footer {
  display: flex;
  justify-content: flex-end;
  gap: 0.5rem;
  margin-top: 0.5rem;
}
</style>
