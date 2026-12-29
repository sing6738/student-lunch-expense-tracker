<script setup lang="ts">
import { ref, computed, onMounted, onUnmounted, nextTick } from 'vue'
import { useRouter } from 'vue-router'
import { useExpensesStore } from '@/stores/expenses'
import { useRestaurantsStore } from '@/stores/restaurants'
import { useBudgetStore } from '@/stores/budget'
import { EXPENSE_CATEGORIES, inferCategoryFromName } from '@/utils/constants'
import { formatDateShortTH, getBangkokTodayStr } from '@/utils/date'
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
  amount: number | null
  category: ExpenseCategory
  note: string
  menus: Menu[]
  loadingMenus: boolean
  menuFetchSeq: number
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
    menuFetchSeq: 0,
  }
}

const date = ref<string>(getBangkokTodayStr())
const items = ref<DraftItem[]>([createEmptyItem(), createEmptyItem()])
const submitting = ref(false)
const formError = ref('')
const isShaking = ref(false)
let shakeTimer: ReturnType<typeof setTimeout> | null = null

function triggerValidationShake() {
  isShaking.value = false
  nextTick(() => {
    isShaking.value = true
    if (shakeTimer) clearTimeout(shakeTimer)
    shakeTimer = setTimeout(() => {
      isShaking.value = false
    }, 460)
  })
}

onMounted(() => {
  Promise.allSettled([
    restaurantsStore.restaurants.length === 0 ? restaurantsStore.fetchRestaurants() : Promise.resolve(),
    budgetStore.fetchBudgetSummary()
  ])
})

onUnmounted(() => {
  if (shakeTimer) clearTimeout(shakeTimer)
})

async function onRestaurantChange(item: DraftItem, restaurantId: number | null) {
  const seq = ++item.menuFetchSeq
  item.restaurant_id = restaurantId
  item.menu_id = null
  item.menus = []
  if (!restaurantId) {
    item.loadingMenus = false
    return
  }

  item.loadingMenus = true
  try {
    const list = await restaurantsStore.fetchMenus(restaurantId)
    if (seq !== item.menuFetchSeq) return
    item.menus = list
  } catch {
    if (seq !== item.menuFetchSeq) return
    item.menus = []
  } finally {
    if (seq === item.menuFetchSeq) {
      item.loadingMenus = false
    }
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
  items.value.reduce((sum, item) => sum + (Number.isFinite(Number(item.amount)) ? Number(item.amount) : 0), 0)
)
const animatedTotalAmount = useAnimatedNumber(totalAmount, { duration: 300 })

const todayStr = computed(() => getBangkokTodayStr())
const isTodaySelected = computed(() => date.value === todayStr.value)
const hasBudgetSummary = computed(() => budgetStore.summary !== null)
const hasConfiguredBudget = computed(() => (budgetStore.summary?.daily_budget ?? 0) > 0)
const currentRemaining = computed(() => budgetStore.summary?.remaining_today ?? 0)
const projectedRemaining = computed(() => {
  if (!hasConfiguredBudget.value) return 0
  if (!isTodaySelected.value) return currentRemaining.value
  return currentRemaining.value - totalAmount.value
})
const animatedProjectedRemaining = useAnimatedNumber(projectedRemaining, { duration: 300 })
const isProjectedOver = computed(() => hasConfiguredBudget.value && isTodaySelected.value && projectedRemaining.value < 0)

const nonTodayLabel = computed(() => {
  const formatted = date.value ? formatDateShortTH(date.value) : ''
  return formatted
    ? `รายการวันที่ ${formatted} · ไม่กระทบงบวันนี้`
    : 'ยังไม่ได้เลือกวันที่ · กรุณาระบุวันที่จ่าย'
})

async function handleSubmit() {
  if (submitting.value) return
  formError.value = ''

  if (!date.value || !date.value.trim()) {
    formError.value = 'กรุณาระบุวันที่จ่าย'
    triggerValidationShake()
    return
  }

  const invalidIndex = items.value.findIndex(item => {
    const val = Number(item.amount)
    return !item.restaurant_id || !item.menu_id || !Number.isFinite(val) || val <= 0
  })

  if (invalidIndex !== -1) {
    formError.value = `กรุณากรอกร้านค้า เมนู และจำนวนเงินของรายการที่ ${invalidIndex + 1} ให้ครบถ้วน`
    triggerValidationShake()
    return
  }

  const payload: ExpenseFormData[] = items.value.map(item => ({
    restaurant_id: item.restaurant_id!,
    menu_id: item.menu_id!,
    amount: Number(item.amount),
    category: item.category,
    date: date.value,
    note: item.note.trim().slice(0, 200) || undefined,
  }))

  submitting.value = true
  try {
    await expensesStore.addExpensesBatch(payload)

    if (expensesStore.lastBatchSavedOffline) {
      if (isTodaySelected.value && budgetStore.summary) {
        budgetStore.summary.spent_today += totalAmount.value
        if (hasConfiguredBudget.value) {
          const updatedRemaining = budgetStore.summary.remaining_today - totalAmount.value
          budgetStore.summary.remaining_today = updatedRemaining
          budgetStore.summary.is_over_budget = updatedRemaining < 0
        } else {
          budgetStore.summary.is_over_budget = false
        }
      }

      toast.add({
        severity: 'info',
        summary: 'บันทึกในคิวออฟไลน์แล้ว',
        detail: `เก็บ ${payload.length} รายการไว้ในเครื่องแล้ว ข้อมูลจะซิงค์อัตโนมัติเมื่อออนไลน์`,
        life: 4000
      })
      router.push('/')
      return
    }

    await budgetStore.fetchBudgetSummary().catch(() => {})
    toast.add({
      severity: 'success',
      summary: 'บันทึกสำเร็จ',
      detail: `บันทึก ${payload.length} รายการ รวม ${formatTHB(totalAmount.value)} แล้ว`,
      life: 3500
    })
    router.push('/')
  } catch (err: any) {
    formError.value = err.response?.data?.error?.message || expensesStore.error || err.message || 'ไม่สามารถบันทึกรายการได้'
    triggerValidationShake()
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
          <i class="pi pi-arrow-left" aria-hidden="true"></i>
        </button>
        <div>
          <h1 class="page-title">บันทึกหลายรายการ</h1>
          <p class="page-sub">เหมาะสำหรับมื้อที่มีทั้งข้าว น้ำ และขนม</p>
        </div>
      </div>

      <router-link to="/expenses/add" class="single-link-pill">
        <i class="pi pi-plus" aria-hidden="true"></i>
        <span>แบบรายการเดียว</span>
      </router-link>
    </div>

    <Message v-if="formError" severity="error" :closable="false" :class="{ 'shake-error': isShaking }">
      {{ formError }}
    </Message>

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
              :aria-label="`ลบรายการที่ ${index + 1}`"
              :disabled="submitting"
              @click="removeRow(index)"
            />
          </div>

          <div class="item-grid">
            <div class="form-group">
              <label :for="`multi-restaurant-${item.key}`" class="form-label">ร้านอาหาร *</label>
              <Select
                :inputId="`multi-restaurant-${item.key}`"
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
              <label :for="`multi-menu-${item.key}`" class="form-label">เมนู *</label>
              <Select
                :inputId="`multi-menu-${item.key}`"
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
              <label :for="`multi-amount-${item.key}`" class="form-label">จำนวนเงิน (บาท) *</label>
              <InputNumber
                :inputId="`multi-amount-${item.key}`"
                v-model="item.amount"
                :min="0"
                :max="10000"
                placeholder="0"
                class="full-control"
                inputClass="full-control tabular-nums"
              />
            </div>

            <div class="form-group">
              <label :for="`multi-category-${item.key}`" class="form-label">หมวดหมู่</label>
              <Select
                :inputId="`multi-category-${item.key}`"
                v-model="item.category"
                :options="EXPENSE_CATEGORIES"
                optionLabel="label"
                optionValue="value"
                class="full-control"
              />
            </div>
          </div>

          <div class="form-group note-group">
            <div class="note-label-row">
              <label :for="`multi-note-${item.key}`" class="form-label">โน้ตช่วยจำ (ถ้ามี)</label>
              <span class="char-counter tabular-nums" :class="{ 'char-counter-limit': item.note.length >= 200 }">
                {{ item.note.length }}/200
              </span>
            </div>
            <InputText
              :id="`multi-note-${item.key}`"
              v-model="item.note"
              maxlength="200"
              placeholder="เช่น เพิ่มไข่ดาว, หวานน้อย"
              class="full-control"
            />
          </div>
        </div>
      </TransitionGroup>

      <Button
        type="button"
        label="เพิ่มอีกรายการ"
        icon="pi pi-plus"
        class="p-button-outlined add-row-btn"
        :disabled="submitting"
        @click="addRow"
      />

      <Transition name="stage-fade" mode="out-in">
        <div
          v-if="!hasBudgetSummary && !budgetStore.loading"
          key="budget-unavailable"
          class="app-card budget-preview budget-preview-muted"
        >
          <div class="preview-note">
            <i class="pi pi-info-circle" aria-hidden="true"></i>
            <span>ไม่สามารถโหลดข้อมูลงบวันนี้ได้ · สามารถบันทึกรายการได้ตามปกติ</span>
          </div>
        </div>

        <div
          v-else-if="hasBudgetSummary && !hasConfiguredBudget"
          key="budget-unset"
          class="app-card budget-preview budget-preview-muted"
        >
          <div class="preview-note">
            <i class="pi pi-info-circle" aria-hidden="true"></i>
            <span>ยังไม่ได้ตั้งงบรายวัน สามารถบันทึกรายการได้ตามปกติ หรือ</span>
            <router-link to="/budget" class="budget-inline-link">ตั้งงบรายวัน</router-link>
          </div>
        </div>

        <div
          v-else-if="hasConfiguredBudget && !isTodaySelected"
          key="non-today"
          class="app-card budget-preview budget-preview-muted"
        >
          <div class="preview-note">
            <i class="pi pi-calendar" aria-hidden="true"></i>
            <span>{{ nonTodayLabel }}</span>
          </div>
          <div class="preview-row">
            <span class="preview-muted-label">งบคงเหลือวันนี้ (ไม่เปลี่ยนแปลง)</span>
            <span class="tabular-nums font-bold text-primary">{{ formatTHB(currentRemaining) }}</span>
          </div>
        </div>

        <div
          v-else-if="hasConfiguredBudget"
          key="today"
          class="app-card app-card--tinted budget-preview"
          :class="{ 'budget-preview-over': isProjectedOver }"
        >
          <div class="preview-row">
            <span>งบคงเหลือปัจจุบัน</span>
            <span class="tabular-nums">{{ formatTHB(currentRemaining) }}</span>
          </div>
          <div class="preview-row">
            <span>หักรวมชุดนี้ ({{ items.length }} รายการ)</span>
            <span class="tabular-nums text-danger">-{{ formatTHB(totalAmount) }}</span>
          </div>
          <div class="preview-divider"></div>
          <div class="preview-row">
            <span>หลังบันทึก {{ items.length }} รายการ</span>
            <span
              class="tabular-nums font-bold"
              :class="isProjectedOver ? 'text-danger' : 'text-primary'"
            >
              {{ formatTHB(animatedProjectedRemaining) }}
            </span>
          </div>
          <div v-if="isProjectedOver" class="preview-over-note">
            <i class="pi pi-info-circle" aria-hidden="true"></i>
            <span>ยอดรวมชุดนี้เกินงบรายวัน {{ formatTHB(Math.abs(projectedRemaining)) }}</span>
          </div>
        </div>
      </Transition>

      <div class="submit-actions">
        <Button
          type="button"
          label="ยกเลิก"
          severity="secondary"
          class="p-button-outlined"
          :disabled="submitting"
          @click="router.back()"
        />
        <Button
          type="submit"
          :label="`บันทึกทั้งหมด (${formatTHB(totalAmount)})`"
          icon="pi pi-check"
          :loading="submitting"
          :disabled="submitting"
          class="submit-all-btn"
          :class="{ 'shake-error': isShaking }"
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
  min-width: 0;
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
  transition: background-color var(--transition-fast), transform var(--duration-instant) var(--ease-out-quart);
}

.back-link-btn:hover {
  background: var(--surface-hover);
}

.back-link-btn:active {
  transform: scale(0.95);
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
  transition: background-color var(--transition-fast), transform var(--duration-instant) var(--ease-out-quart);
}

.single-link-pill:hover {
  background: var(--surface-hover);
}

.single-link-pill:active {
  transform: scale(0.97);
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

.item-grid > .form-group {
  min-width: 0;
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

.note-label-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 0.5rem;
}

.char-counter {
  font-size: 0.75rem;
  color: var(--text-light);
}

.char-counter-limit {
  color: var(--warning-coral);
  font-weight: 600;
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
  gap: 0.45rem;
  font-size: 0.9rem;
}

.budget-preview-muted {
  background: var(--surface-subtle);
  border-color: var(--surface-border);
}

.budget-preview-over {
  background: var(--warning-coral-light);
  border-color: rgba(200, 50, 43, 0.28);
}

.preview-note {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 0.35rem;
  font-size: 0.83rem;
  color: var(--text-muted);
}

.preview-muted-label {
  color: var(--text-muted);
  font-size: 0.85rem;
}

.budget-inline-link {
  color: var(--primary-color);
  font-weight: 600;
  text-decoration: underline;
}

.preview-divider {
  height: 1px;
  background-color: var(--surface-border);
  margin: 0.1rem 0;
}

.preview-over-note {
  display: flex;
  align-items: center;
  gap: 0.35rem;
  font-size: 0.78rem;
  color: var(--warning-coral);
  margin-top: 0.15rem;
}

.preview-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 0.5rem;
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
