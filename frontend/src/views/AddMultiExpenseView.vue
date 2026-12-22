<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { useExpensesStore } from '@/stores/expenses'
import { useRestaurantsStore } from '@/stores/restaurants'
import { useBudgetStore } from '@/stores/budget'
import { EXPENSE_CATEGORIES, inferCategoryFromName } from '@/utils/constants'
import { formatDateInput } from '@/utils/date'
import { formatTHB } from '@/utils/currency'
import { useAnimatedNumber } from '@/composables/useAnimatedNumber'
import type { ExpenseCategory, ExpenseFormData } from '@/types/expense'
import type { Menu } from '@/types/restaurant'
import Select from 'primevue/select'
import InputNumber from 'primevue/inputnumber'
import InputText from 'primevue/inputtext'
import Button from 'primevue/button'
import Message from 'primevue/message'
import { useToast } from 'primevue/usetoast'

interface DraftItem {
  key: number
  restaurant_id: number | null
  menu_id: number | null
  amount: number
  category: ExpenseCategory
  note: string
  menus: Menu[]
  loadingMenus: boolean
}

const router = useRouter()
const expensesStore = useExpensesStore()
const restaurantsStore = useRestaurantsStore()
const budgetStore = useBudgetStore()
const toast = useToast()

let nextKey = 1
function createEmptyItem(): DraftItem {
  return {
    key: nextKey++,
    restaurant_id: null,
    menu_id: null,
    amount: 0,
    category: 'rice',
    note: '',
    menus: [],
    loadingMenus: false,
  }
}

const date = ref<string>(formatDateInput(new Date()))
const items = ref<DraftItem[]>([createEmptyItem(), createEmptyItem()])
const submitting = ref(false)
const formError = ref('')

onMounted(() => {
  Promise.allSettled([
    restaurantsStore.restaurants.length === 0 ? restaurantsStore.fetchRestaurants() : Promise.resolve(),
    budgetStore.fetchBudgetSummary()
  ])
})

async function onRestaurantChange(item: DraftItem, restaurantId: number | null) {
  item.restaurant_id = restaurantId
  item.menu_id = null
  item.menus = []
  if (!restaurantId) return

  item.loadingMenus = true
  try {
    item.menus = await restaurantsStore.fetchMenus(restaurantId)
  } catch {
    item.menus = []
  } finally {
    item.loadingMenus = false
  }
}

function onMenuChange(item: DraftItem, menuId: number | null) {
  item.menu_id = menuId
  const menu = item.menus.find(m => m.id === menuId)
  if (!menu) return

  item.amount = menu.price
  item.category = inferCategoryFromName(menu.name)
}

function addRow() {
  items.value.push(createEmptyItem())
}

function removeRow(index: number) {
  if (items.value.length <= 1) return
  items.value.splice(index, 1)
}

const totalAmount = computed(() =>
  items.value.reduce((sum, item) => sum + (Number(item.amount) || 0), 0)
)
const animatedTotalAmount = useAnimatedNumber(totalAmount, { duration: 300 })

const currentRemaining = computed(() => budgetStore.summary?.remaining_today ?? 0)
const projectedRemaining = computed(() => currentRemaining.value - totalAmount.value)
const animatedProjectedRemaining = useAnimatedNumber(projectedRemaining, { duration: 300 })

async function handleSubmit() {
  formError.value = ''
  const invalidIndex = items.value.findIndex(
    item => !item.restaurant_id || !item.menu_id || !item.amount || item.amount <= 0
  )

  if (invalidIndex !== -1) {
    formError.value = `กรุณากรอกร้านค้า เมนู และจำนวนเงินของรายการที่ ${invalidIndex + 1} ให้ครบถ้วน`
    return
  }

  const payload: ExpenseFormData[] = items.value.map(item => ({
    restaurant_id: item.restaurant_id!,
    menu_id: item.menu_id!,
    amount: Number(item.amount),
    category: item.category,
    date: date.value,
    note: item.note.trim() || undefined,
  }))

  submitting.value = true
  try {
    await expensesStore.addExpensesBatch(payload)
    await budgetStore.fetchBudgetSummary().catch(() => {})
    toast.add({
      severity: 'success',
      summary: 'บันทึกสำเร็จ',
      detail: `บันทึก ${payload.length} รายการ รวม ${formatTHB(totalAmount.value)} แล้ว`,
      life: 3500
    })
    router.push('/')
  } catch (err: any) {
    formError.value = err.response?.data?.error?.message || err.message || 'ไม่สามารถบันทึกรายการได้'
  } finally {
    submitting.value = false
  }
}
</script>

<template>
  <div class="multi-expense-page page-container">
    <div class="page-header-row">
      <div class="page-header-left">
        <button type="button" class="back-link-btn" aria-label="ย้อนกลับ" @click="router.back()">
          <i class="pi pi-arrow-left"></i>
        </button>
        <div>
          <h1 class="page-title">บันทึกหลายรายการ</h1>
          <p class="page-sub">เหมาะสำหรับมื้อที่มีทั้งข้าว น้ำ และขนม</p>
        </div>
      </div>

      <router-link to="/expenses/add" class="single-link-pill">
        <i class="pi pi-plus"></i>
        <span>แบบรายการเดียว</span>
      </router-link>
    </div>

    <Message v-if="formError" severity="error" :closable="false">{{ formError }}</Message>

    <div class="app-card date-bar">
      <div class="form-group date-field">
        <label for="batch-date" class="form-label">วันที่จ่าย</label>
        <input id="batch-date" v-model="date" type="date" class="custom-date-input" />
      </div>
      <div class="batch-summary-pill">
        <span class="summary-label">รวมทั้งหมด ({{ items.length }} รายการ)</span>
        <span class="summary-amount tabular-nums">{{ formatTHB(animatedTotalAmount) }}</span>
      </div>
    </div>

    <form @submit.prevent="handleSubmit" class="items-list">
      <TransitionGroup name="list-motion" tag="div" class="items-list-rows">
        <div v-for="(item, index) in items" :key="item.key" class="app-card item-row-card">
          <div class="item-row-header">
            <span class="badge badge-primary">รายการที่ {{ index + 1 }}</span>
            <Button
              v-if="items.length > 1"
              type="button"
              icon="pi pi-trash"
              label="ลบ"
              size="small"
              text
              severity="danger"
              @click="removeRow(index)"
            />
          </div>

          <div class="item-grid">
            <div class="form-group">
              <label class="form-label">ร้านอาหาร *</label>
              <Select
                :modelValue="item.restaurant_id"
                :options="restaurantsStore.activeRestaurants"
                optionLabel="name"
                optionValue="id"
                placeholder="เลือกร้านอาหาร"
                filter
                filterBy="name"
                class="full-control"
                @update:modelValue="onRestaurantChange(item, $event)"
              />
            </div>

            <div class="form-group">
              <label class="form-label">เมนู *</label>
              <Select
                :modelValue="item.menu_id"
                :options="item.menus"
                optionLabel="name"
                optionValue="id"
                :placeholder="item.restaurant_id ? 'เลือกเมนู' : 'เลือกร้านก่อน'"
                :disabled="!item.restaurant_id || item.loadingMenus"
                :loading="item.loadingMenus"
                filter
                filterBy="name"
                class="full-control"
                @update:modelValue="onMenuChange(item, $event)"
              >
                <template #option="{ option }">
                  <div class="menu-opt">
                    <span>{{ option.name }}</span>
                    <span class="menu-opt-price tabular-nums">{{ formatTHB(option.price) }}</span>
                  </div>
                </template>
              </Select>
            </div>

            <div class="form-group">
              <label class="form-label">จำนวนเงิน (บาท) *</label>
              <InputNumber
                v-model="item.amount"
                :min="0"
                :max="10000"
                placeholder="0"
                class="full-control"
                inputClass="full-control tabular-nums"
              />
            </div>

            <div class="form-group">
              <label class="form-label">หมวดหมู่</label>
              <Select
                v-model="item.category"
                :options="EXPENSE_CATEGORIES"
                optionLabel="label"
                optionValue="value"
                class="full-control"
              />
            </div>
          </div>

          <div class="form-group note-group">
            <label class="form-label">โน้ตช่วยจำ (ถ้ามี)</label>
            <InputText v-model="item.note" placeholder="เช่น เพิ่มไข่ดาว, หวานน้อย" class="full-control" />
          </div>
        </div>
      </TransitionGroup>

      <Button
        type="button"
        label="เพิ่มอีกรายการ"
        icon="pi pi-plus"
        class="p-button-outlined add-row-btn"
        @click="addRow"
      />

      <div class="app-card app-card--tinted budget-preview" v-if="budgetStore.summary">
        <div class="preview-row">
          <span>งบคงเหลือปัจจุบัน</span>
          <span class="tabular-nums">{{ formatTHB(currentRemaining) }}</span>
        </div>
        <div class="preview-row">
          <span>หลังบันทึก {{ items.length }} รายการ</span>
          <span
            class="tabular-nums font-bold"
            :class="projectedRemaining < 0 ? 'text-danger' : 'text-primary'"
          >
            {{ formatTHB(animatedProjectedRemaining) }}
          </span>
        </div>
      </div>

      <div class="submit-actions">
        <Button type="button" label="ยกเลิก" severity="secondary" class="p-button-outlined" @click="router.back()" />
        <Button
          type="submit"
          :label="`บันทึกทั้งหมด (${formatTHB(totalAmount)})`"
          icon="pi pi-check"
          :loading="submitting"
          class="submit-all-btn"
        />
      </div>
    </form>
  </div>
</template>

<style scoped>
.multi-expense-page {
  max-width: 720px;
  margin: 0 auto;
}

.page-header-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.75rem;
}

.page-header-left {
  display: flex;
  align-items: center;
  gap: 0.75rem;
}

.back-link-btn {
  background: var(--surface-card);
  border: 1px solid var(--surface-border);
  border-radius: 50%;
  width: 44px;
  height: 44px;
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  color: var(--text-main);
  flex-shrink: 0;
}

.page-title {
  font-size: 1.25rem;
  font-weight: 700;
  color: var(--primary-color);
  margin: 0;
}

.page-sub {
  font-size: 0.8rem;
  color: var(--text-muted);
  margin: 0.15rem 0 0;
}

.single-link-pill {
  display: inline-flex;
  align-items: center;
  gap: 0.35rem;
  padding: 0.45rem 0.8rem;
  border-radius: var(--border-radius-full);
  background: var(--surface-subtle);
  color: var(--text-main);
  font-size: 0.8rem;
  font-weight: 600;
  text-decoration: none;
  min-height: 44px;
  white-space: nowrap;
}

.date-bar {
  display: flex;
  flex-wrap: wrap;
  align-items: flex-end;
  justify-content: space-between;
  gap: 1rem;
}

.date-field {
  min-width: 180px;
  flex: 1;
}

.custom-date-input {
  width: 100%;
  padding: 0.5rem 0.75rem;
  border: 1px solid var(--surface-border-strong);
  border-radius: var(--border-radius-sm);
  font-family: inherit;
  font-size: 0.9rem;
  min-height: 44px;
  background: var(--surface-card);
  color: var(--text-main);
}

.batch-summary-pill {
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  background: var(--primary-light);
  padding: 0.55rem 1rem;
  border-radius: var(--border-radius-sm);
}

.summary-label {
  font-size: 0.75rem;
  color: var(--text-muted);
}

.summary-amount {
  font-size: 1.25rem;
  font-weight: 700;
  color: var(--primary-color);
}

.items-list {
  display: flex;
  flex-direction: column;
  gap: 1rem;
}

.items-list-rows {
  display: flex;
  flex-direction: column;
  gap: 1rem;
}

.item-row-card {
  display: flex;
  flex-direction: column;
  gap: 0.85rem;
}

.item-row-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.item-grid {
  display: grid;
  grid-template-columns: 1fr;
  gap: 0.85rem;
}

@media (min-width: 600px) {
  .item-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}

.full-control {
  width: 100%;
}

.note-group {
  margin-top: 0.15rem;
}

.menu-opt {
  display: flex;
  justify-content: space-between;
  align-items: center;
  width: 100%;
  gap: 0.5rem;
}

.menu-opt-price {
  color: var(--primary-color);
  font-weight: 700;
}

.add-row-btn {
  width: 100%;
}

.budget-preview {
  display: flex;
  flex-direction: column;
  gap: 0.4rem;
  font-size: 0.9rem;
}

.preview-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.font-bold {
  font-weight: 700;
}

.text-danger {
  color: var(--warning-coral);
}

.text-primary {
  color: var(--primary-color);
}

.submit-actions {
  display: flex;
  gap: 0.75rem;
  margin-top: 0.25rem;
}

.submit-all-btn {
  flex: 1;
}
</style>
