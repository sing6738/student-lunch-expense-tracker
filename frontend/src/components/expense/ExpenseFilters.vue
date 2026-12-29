<script setup lang="ts">
import { ref, computed, watch, onMounted, onUnmounted } from 'vue'
import { useRestaurantsStore } from '@/stores/restaurants'
import { EXPENSE_CATEGORIES } from '@/utils/constants'
import type { ExpenseCategory, ExpenseFilters } from '@/types/expense'
import DatePicker from 'primevue/datepicker'
import Select from 'primevue/select'
import Button from 'primevue/button'

interface Props {
  modelValue: ExpenseFilters
}

const props = defineProps<Props>()
const emit = defineEmits<{
  'update:modelValue': [filters: ExpenseFilters]
  search: [filters: ExpenseFilters]
  reset: []
}>()

const restaurantsStore = useRestaurantsStore()

const dateFrom = ref<Date | null>(null)
const dateTo = ref<Date | null>(null)
const category = ref<ExpenseCategory | null>(null)
const restaurantId = ref<number | null>(null)
const isShaking = ref(false)
let shakeTimer: ReturnType<typeof setTimeout> | null = null

const ids = {
  dateFrom: 'history-filter-date-from',
  dateTo: 'history-filter-date-to',
  category: 'history-filter-category',
  restaurant: 'history-filter-restaurant',
  dateError: 'history-filter-date-error',
} as const

// PrimeVue DatePicker uses local browser calendar fields, so keep Date <-> YYYY-MM-DD
// strictly in local calendar time (noon avoids DST edge shifts).
function formatLocalCalendarDate(d: Date): string {
  if (isNaN(d.getTime())) return ''
  const y = d.getFullYear()
  const m = String(d.getMonth() + 1).padStart(2, '0')
  const day = String(d.getDate()).padStart(2, '0')
  return `${y}-${m}-${day}`
}

function parseLocalCalendarDate(ymd: string): Date | null {
  const match = /^(\d{4})-(\d{2})-(\d{2})$/.exec(ymd.trim())
  if (!match) return null
  const y = Number(match[1])
  const m = Number(match[2])
  const d = Number(match[3])
  const parsed = new Date(y, m - 1, d, 12, 0, 0)
  if (
    parsed.getFullYear() !== y ||
    parsed.getMonth() !== m - 1 ||
    parsed.getDate() !== d
  ) {
    return null
  }
  return parsed
}

function syncFromModel(val: ExpenseFilters) {
  const nextFrom = val.date_from || ''
  const curFrom = dateFrom.value ? formatLocalCalendarDate(dateFrom.value) : ''
  if (!nextFrom) {
    dateFrom.value = null
  } else if (nextFrom !== curFrom) {
    dateFrom.value = parseLocalCalendarDate(nextFrom)
  }

  const nextTo = val.date_to || ''
  const curTo = dateTo.value ? formatLocalCalendarDate(dateTo.value) : ''
  if (!nextTo) {
    dateTo.value = null
  } else if (nextTo !== curTo) {
    dateTo.value = parseLocalCalendarDate(nextTo)
  }

  category.value = val.category ?? null
  restaurantId.value = val.restaurant_id ?? null
}

watch(() => props.modelValue, syncFromModel, { deep: true, immediate: true })

onMounted(() => {
  if (restaurantsStore.restaurants.length === 0) {
    restaurantsStore.fetchRestaurants().catch(() => {})
  }
})

onUnmounted(() => {
  if (shakeTimer) {
    clearTimeout(shakeTimer)
    shakeTimer = null
  }
})

const formattedDateFrom = computed(() =>
  dateFrom.value ? formatLocalCalendarDate(dateFrom.value) : ''
)

const formattedDateTo = computed(() =>
  dateTo.value ? formatLocalCalendarDate(dateTo.value) : ''
)

const dateRangeError = computed(() => {
  if (
    formattedDateFrom.value &&
    formattedDateTo.value &&
    formattedDateFrom.value > formattedDateTo.value
  ) {
    return 'วันที่เริ่มต้นต้องไม่มากกว่าวันที่สิ้นสุด'
  }
  return null
})

watch(dateRangeError, (err) => {
  if (err) {
    triggerShake()
  }
})

const hasActiveFilters = computed(() =>
  !!(dateFrom.value || dateTo.value || category.value || restaurantId.value)
)

function triggerShake() {
  isShaking.value = false
  if (shakeTimer) clearTimeout(shakeTimer)
  requestAnimationFrame(() => {
    isShaking.value = true
    shakeTimer = setTimeout(() => {
      isShaking.value = false
      shakeTimer = null
    }, 450)
  })
}

function swapDates(): void {
  const prevFrom = dateFrom.value
  dateFrom.value = dateTo.value
  dateTo.value = prevFrom
}

function handleSearch(): void {
  if (dateRangeError.value) {
    triggerShake()
    return
  }

  const filters: ExpenseFilters = {
    date_from: formattedDateFrom.value || undefined,
    date_to: formattedDateTo.value || undefined,
    category: category.value || undefined,
    restaurant_id: restaurantId.value || undefined,
    page: 1,
    per_page: 20,
  }
  emit('update:modelValue', filters)
  emit('search', filters)
}

function handleReset(): void {
  dateFrom.value = null
  dateTo.value = null
  category.value = null
  restaurantId.value = null
  emit('update:modelValue', { page: 1, per_page: 20 })
  emit('reset')
}
</script>

<template>
  <form class="expense-filters app-card" novalidate @submit.prevent="handleSearch">
    <div class="filters-grid">
      <div class="form-group">
        <label :for="ids.dateFrom" class="filter-label">จากวันที่</label>
        <DatePicker
          v-model="dateFrom"
          :inputId="ids.dateFrom"
          dateFormat="yy-mm-dd"
          placeholder="เลือกวันเริ่มต้น"
          showButtonBar
          :invalid="Boolean(dateRangeError)"
          :aria-describedby="dateRangeError ? ids.dateError : undefined"
          class="filter-control"
        />
      </div>

      <div class="form-group">
        <label :for="ids.dateTo" class="filter-label">ถึงวันที่</label>
        <DatePicker
          v-model="dateTo"
          :inputId="ids.dateTo"
          dateFormat="yy-mm-dd"
          placeholder="เลือกวันสิ้นสุด"
          showButtonBar
          :invalid="Boolean(dateRangeError)"
          :aria-describedby="dateRangeError ? ids.dateError : undefined"
          class="filter-control"
        />
      </div>

      <div class="form-group">
        <label :for="ids.category" class="filter-label">หมวดหมู่</label>
        <Select
          v-model="category"
          :inputId="ids.category"
          :options="EXPENSE_CATEGORIES"
          optionLabel="label"
          optionValue="value"
          placeholder="ทุกหมวดหมู่"
          showClear
          class="filter-control"
        />
      </div>

      <div class="form-group">
        <label :for="ids.restaurant" class="filter-label">ร้านอาหาร</label>
        <Select
          v-model="restaurantId"
          :inputId="ids.restaurant"
          :options="restaurantsStore.activeRestaurants"
          optionLabel="name"
          optionValue="id"
          placeholder="ทุกร้าน"
          showClear
          filter
          filterBy="name"
          class="filter-control"
        />
      </div>
    </div>

    <Transition name="stage-fade">
      <div
        v-if="dateRangeError"
        :id="ids.dateError"
        role="alert"
        class="date-range-warning"
        :class="{ 'shake-error': isShaking }"
      >
        <span class="warning-text">
          <i class="pi pi-exclamation-circle" aria-hidden="true" />
          <span>{{ dateRangeError }}</span>
        </span>
        <button type="button" class="swap-dates-btn" @click="swapDates">
          <i class="pi pi-arrows-h" aria-hidden="true" />
          <span>สลับวันที่</span>
        </button>
      </div>
    </Transition>

    <div class="filters-actions">
      <Button
        v-if="hasActiveFilters"
        type="button"
        label="ล้างตัวกรอง"
        icon="pi pi-times"
        text
        severity="secondary"
        class="filter-action-btn"
        @click="handleReset"
      />
      <Button
        type="submit"
        label="กรองรายการ"
        icon="pi pi-filter"
        :disabled="Boolean(dateRangeError)"
        class="p-button-outlined filter-action-btn"
      />
    </div>
  </form>
</template>

<style scoped>
.expense-filters {
  padding: 1rem 1.15rem;
  background: var(--surface-card);
  border: 1px solid var(--surface-border);
}

.filters-grid {
  display: grid;
  grid-template-columns: 1fr;
  gap: 0.85rem;
}

@media (min-width: 560px) {
  .filters-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}

@media (min-width: 900px) {
  .filters-grid {
    grid-template-columns: repeat(4, minmax(0, 1fr));
  }
}

.filter-label {
  font-size: 0.8rem;
  font-weight: 600;
  color: var(--text-muted);
  cursor: pointer;
}

.filter-control {
  width: 100%;
}

.filter-control :deep(.p-datepicker-input) {
  width: 100%;
}

.date-range-warning {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 0.5rem 0.75rem;
  margin-top: 0.85rem;
  padding: 0.65rem 0.85rem;
  border-radius: var(--border-radius-sm);
  background: var(--warning-coral-light);
  border: 1px solid rgba(200, 50, 43, 0.28);
  color: var(--warning-coral);
  font-size: 0.82rem;
  font-weight: 600;
}

.warning-text {
  display: inline-flex;
  align-items: center;
  gap: 0.45rem;
}

.swap-dates-btn {
  display: inline-flex;
  align-items: center;
  gap: 0.35rem;
  min-height: 36px;
  padding: 0.35rem 0.75rem;
  border-radius: var(--border-radius-xs);
  border: 1px solid rgba(200, 50, 43, 0.32);
  background: var(--surface-card);
  color: var(--warning-coral);
  font-family: var(--font-sans);
  font-size: 0.78rem;
  font-weight: 600;
  cursor: pointer;
  transition: background-color var(--transition-fast), border-color var(--transition-fast), transform var(--duration-instant) var(--ease-out-quart);
}

.swap-dates-btn:hover {
  background: #FFFFFF;
  border-color: var(--warning-coral);
}

.swap-dates-btn:active {
  transform: scale(0.96);
}

@media (hover: none), (pointer: coarse), (max-width: 767px) {
  .swap-dates-btn {
    min-height: 44px;
  }
}

.shake-error {
  animation: filterGentleShake 360ms var(--ease-out-quart);
}

@keyframes filterGentleShake {
  0%, 100% { transform: translate3d(0, 0, 0); }
  20% { transform: translate3d(-5px, 0, 0); }
  45% { transform: translate3d(4px, 0, 0); }
  70% { transform: translate3d(-3px, 0, 0); }
  88% { transform: translate3d(2px, 0, 0); }
}

.filters-actions {
  display: flex;
  flex-wrap: wrap;
  justify-content: flex-end;
  gap: 0.5rem;
  margin-top: 1rem;
  padding-top: 0.85rem;
  border-top: 1px solid var(--surface-border);
}

.filter-action-btn {
  min-height: 44px;
}
</style>
