<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { useOrdersStore } from '@/stores/orders'
import { useFormat } from '@/composables/useFormat'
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
const { formatTHB, formatDateShortTH, formatDateInput } = useFormat()
const toast = useToast()
const confirm = useConfirm()

const PLATFORMS = ['Shopee', 'Lazada', 'Grab', 'LINE MAN', 'TikTok Shop', 'อื่นๆ']

const statusFilter = ref<string>('all')
const showDialog = ref(false)
const editingOrder = ref<OnlineOrder | null>(null)
const saving = ref(false)

const form = ref<OnlineOrderFormData>({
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

function openAddDialog() {
  editingOrder.value = null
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
  form.value = {
    platform: order.platform || 'Shopee',
    store_name: order.store_name || '',
    item_name: order.item_name || '',
    price: order.price || 0,
    shipping_cost: order.shipping_cost || 0,
    status: normalizeStatus(order.status),
    date: order.order_date || formatDateInput(new Date()),
    tracking_number: order.tracking_number || '',
    note: order.note || ''
  }
  showDialog.value = true
}

async function handleSave() {
  if (!form.value.store_name.trim() || !form.value.item_name.trim()) {
    toast.add({
      severity: 'warn',
      summary: 'กรุณากรอกข้อมูล',
      detail: 'โปรดระบุชื่อร้านและชื่อสินค้า',
      life: 3000
    })
    return
  }

  saving.value = true
  try {
    if (editingOrder.value) {
      await ordersStore.updateOrder(editingOrder.value.id, form.value)
      toast.add({ severity: 'success', summary: 'สำเร็จ', detail: 'แก้ไขคำสั่งซื้อเรียบร้อยแล้ว', life: 2500 })
    } else {
      await ordersStore.addOrder(form.value)
      toast.add({ severity: 'success', summary: 'สำเร็จ', detail: 'เพิ่มคำสั่งซื้อเรียบร้อยแล้ว', life: 2500 })
    }
    showDialog.value = false
    await ordersStore.fetchOrders()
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
  try {
    await ordersStore.updateStatus(order.id, newStatus)
    await ordersStore.fetchOrders()
    toast.add({ severity: 'success', summary: 'อัปเดตสถานะแล้ว', life: 2000 })
  } catch {
    toast.add({ severity: 'error', summary: 'อัปเดตสถานะไม่สำเร็จ', life: 3000 })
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
        toast.add({ severity: 'success', summary: 'ลบสำเร็จ', life: 2000 })
      } catch {
        toast.add({ severity: 'error', summary: 'ลบรายการไม่สำเร็จ', life: 3000 })
      }
    }
  })
}

async function copyTracking(tracking: string) {
  try {
    await navigator.clipboard.writeText(tracking)
    toast.add({ severity: 'info', summary: 'คัดลอกเลขพัสดุแล้ว', detail: tracking, life: 2000 })
  } catch {
    // Ignore clipboard failure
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
    <div class="page-header-row">
      <div class="header-left">
        <div class="header-icon">
          <i class="pi pi-shopping-bag"></i>
        </div>
        <div>
          <h1 class="page-title">คำสั่งซื้อออนไลน์</h1>
          <p class="page-subtitle">ติดตามรายการสั่งอาหาร/ของใช้ออนไลน์และเลขพัสดุ</p>
        </div>
      </div>

      <Button label="เพิ่มคำสั่งซื้อ" icon="pi pi-plus" @click="openAddDialog" />
    </div>

    <!-- Summary Strip -->
    <div class="summary-grid">
      <div class="app-card stat-card">
        <span class="stat-label">รายการทั้งหมด</span>
        <strong class="stat-value tabular-nums">{{ ordersStore.orders.length }} รายการ</strong>
      </div>
      <div class="app-card stat-card">
        <span class="stat-label">รอจัดส่ง / กำลังส่ง</span>
        <strong class="stat-value tabular-nums accent">{{ activeShippingCount }} รายการ</strong>
      </div>
      <div class="app-card stat-card">
        <span class="stat-label">ยอดสั่งซื้อรวม</span>
        <strong class="stat-value tabular-nums primary">{{ formatTHB(totalSpent) }}</strong>
      </div>
    </div>

    <!-- Status Filter Chips -->
    <div class="filter-chips" role="tablist" aria-label="กรองตามสถานะ">
      <button
        type="button"
        class="filter-chip"
        :class="{ active: statusFilter === 'all' }"
        @click="statusFilter = 'all'"
      >
        ทั้งหมด ({{ ordersStore.orders.length }})
      </button>
      <button
        v-for="st in ORDER_STATUSES"
        :key="st.value"
        type="button"
        class="filter-chip"
        :class="{ active: statusFilter === st.value }"
        @click="statusFilter = st.value"
      >
        {{ st.label }}
      </button>
    </div>

    <!-- Error -->
    <div v-if="ordersStore.error" class="error-banner">
      <i class="pi pi-exclamation-triangle"></i>
      <span class="flex-1">{{ ordersStore.error }}</span>
      <Button label="ลองใหม่" size="small" outlined @click="loadOrders" />
    </div>

    <!-- Loading -->
    <LoadingSpinner v-else-if="ordersStore.loading" label="กำลังโหลดรายการคำสั่งซื้อ..." />

    <!-- Empty -->
    <div v-else-if="filteredOrders.length === 0" class="app-card">
      <EmptyState
        icon="pi pi-shopping-bag"
        title="ยังไม่มีรายการคำสั่งซื้อ"
        message="บันทึกรายการสั่งซื้อออนไลน์เพื่อติดตามสถานะและค่าใช้จ่ายได้ง่ายๆ"
        actionLabel="เพิ่มคำสั่งซื้อแรก"
        actionIcon="pi pi-plus"
        :onAction="openAddDialog"
      />
    </div>

    <!-- Orders List -->
    <TransitionGroup v-else name="list-motion" tag="div" class="orders-list">
      <article v-for="order in filteredOrders" :key="order.id" class="app-card order-card">
        <div class="order-top">
          <div class="order-meta">
            <span class="badge badge-neutral">{{ order.platform }}</span>
            <span class="order-date">{{ formatDateShortTH(order.order_date) }}</span>
          </div>
          <span :class="['badge', getBadgeClass(getStatusMeta(order.status).color)]">
            {{ getStatusMeta(order.status).label }}
          </span>
        </div>

        <div class="order-body">
          <div class="order-info">
            <h3 class="order-item">{{ order.item_name }}</h3>
            <p class="order-store">
              <i class="pi pi-shop"></i> {{ order.store_name }}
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
            @click="copyTracking(order.tracking_number)"
            title="แตะเพื่อคัดลอกเลขพัสดุ"
          >
            <i class="pi pi-truck"></i>
            <span>{{ order.tracking_number }}</span>
            <i class="pi pi-copy"></i>
          </button>
          <p v-if="order.note" class="order-note">{{ order.note }}</p>
        </div>

        <div class="order-actions">
          <Select
            :modelValue="normalizeStatus(order.status)"
            :options="ORDER_STATUSES"
            optionLabel="label"
            optionValue="value"
            class="status-select"
            @update:modelValue="(val) => handleQuickStatus(order, val)"
          />
          <div class="icon-actions">
            <Button
              icon="pi pi-pencil"
              text
              rounded
              aria-label="แก้ไข"
              @click="openEditDialog(order)"
            />
            <Button
              icon="pi pi-trash"
              text
              rounded
              severity="danger"
              aria-label="ลบ"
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
        <div class="form-row-2">
          <div class="form-group">
            <label class="form-label">แพลตฟอร์ม</label>
            <Select v-model="form.platform" :options="PLATFORMS" fluid />
          </div>
          <div class="form-group">
            <label class="form-label">วันที่สั่งซื้อ</label>
            <InputText v-model="form.date" type="date" fluid />
          </div>
        </div>

        <div class="form-group">
          <label class="form-label">ชื่อร้านค้า *</label>
          <InputText v-model="form.store_name" placeholder="เช่น ร้านขนมปังโฮมเมด" fluid />
        </div>

        <div class="form-group">
          <label class="form-label">รายการสินค้า *</label>
          <InputText v-model="form.item_name" placeholder="เช่น แซนด์วิชอกไก่ / กาแฟเย็น" fluid />
        </div>

        <div class="form-row-2">
          <div class="form-group">
            <label class="form-label">ราคาสินค้า (บาท)</label>
            <InputNumber v-model="form.price" :min="0" suffix=" บาท" fluid />
          </div>
          <div class="form-group">
            <label class="form-label">ค่าจัดส่ง (บาท)</label>
            <InputNumber v-model="form.shipping_cost" :min="0" suffix=" บาท" fluid />
          </div>
        </div>

        <div class="form-row-2">
          <div class="form-group">
            <label class="form-label">สถานะ</label>
            <Select
              v-model="form.status"
              :options="ORDER_STATUSES"
              optionLabel="label"
              optionValue="value"
              fluid
            />
          </div>
          <div class="form-group">
            <label class="form-label">เลขพัสดุ (ถ้ามี)</label>
            <InputText v-model="form.tracking_number" placeholder="เช่น TH0123456" fluid />
          </div>
        </div>

        <div class="form-group">
          <label class="form-label">หมายเหตุ</label>
          <Textarea v-model="form.note" rows="2" placeholder="รายละเอียดเพิ่มเติม..." fluid />
        </div>

        <div class="dialog-footer">
          <Button type="button" label="ยกเลิก" severity="secondary" outlined @click="showDialog = false" />
          <Button type="submit" :label="editingOrder ? 'บันทึกการแก้ไข' : 'เพิ่มคำสั่งซื้อ'" icon="pi pi-check" :loading="saving" />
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
  align-items: center;
  gap: 0.75rem;
}

.header-icon {
  width: 44px;
  height: 44px;
  border-radius: var(--border-radius-sm);
  background: var(--primary-light);
  color: var(--primary-color);
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 1.25rem;
  flex-shrink: 0;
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

.filter-chips {
  display: flex;
  gap: 0.45rem;
  overflow-x: auto;
  padding-bottom: 0.2rem;
}

.filter-chip {
  min-height: 38px;
  padding: 0.35rem 0.85rem;
  border-radius: var(--border-radius-full);
  border: 1px solid var(--surface-border);
  background: var(--surface-card);
  color: var(--text-main);
  font-family: inherit;
  font-size: 0.82rem;
  font-weight: 600;
  white-space: nowrap;
  cursor: pointer;
}

.filter-chip.active {
  background: var(--primary-color);
  border-color: var(--primary-color);
  color: #ffffff;
}

.error-banner {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  padding: 1rem;
  border-radius: var(--border-radius);
  background: var(--warning-coral-light);
  border: 1px solid #fecaca;
  color: var(--warning-coral);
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

.order-item {
  margin: 0;
  font-size: 1.05rem;
  font-weight: 700;
  color: var(--text-main);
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
  gap: 0.4rem;
}

.tracking-pill {
  align-self: flex-start;
  display: inline-flex;
  align-items: center;
  gap: 0.4rem;
  padding: 0.3rem 0.7rem;
  border-radius: var(--border-radius-full);
  border: 1px dashed var(--surface-border-strong);
  background: var(--surface-ground);
  color: var(--text-main);
  font-size: 0.78rem;
  font-family: inherit;
  cursor: pointer;
}

.order-note {
  margin: 0;
  font-size: 0.8rem;
  color: var(--text-muted);
  background: var(--surface-ground);
  padding: 0.5rem 0.75rem;
  border-radius: var(--border-radius-sm);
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

.order-form {
  display: flex;
  flex-direction: column;
  gap: 0.9rem;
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
