<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { useRestaurantsStore } from '@/stores/restaurants'
import { EXPENSE_CATEGORIES } from '@/utils/constants'
import type { ExpenseCategory, ExpenseFilters } from '@/types/expense'
import DatePicker from 'primevue/datepicker'
import Select from 'primevue/select'
import Button from 'primevue/button'
import { formatDateInput } from '@/utils/date'

interface Props {
  modelValue: ExpenseFilters
}

defineProps<Props>()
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

onMounted(() => {
  if (restaurantsStore.restaurants.length === 0) {
    restaurantsStore.fetchRestaurants().catch(() => {})
  }
})

const hasActiveFilters = computed(() =>
  !!(dateFrom.value || dateTo.value || category.value || restaurantId.value)
)

function handleSearch(): void {
  const filters: ExpenseFilters = {
    date_from: dateFrom.value ? formatDateInput(dateFrom.value) : undefined,
    date_to: dateTo.value ? formatDateInput(dateTo.value) : undefined,
    category: category.value || undefined,
    restaurant_id: restaurantId.value || undefined,
    page: 1,
  }
  emit('update:modelValue', filters)
  emit('search', filters)
}

function handleReset(): void {
  dateFrom.value = null
  dateTo.value = null
  category.value = null
  restaurantId.value = null
  emit('update:modelValue', { page: 1 })
  emit('reset')
}
</script>

<template>
  <div class="expense-filters app-card">
    <div class="filters-grid">
      <div class="form-group">
        <label class="filter-label">จากวันที่</label>
        <DatePicker
          v-model="dateFrom"
          dateFormat="yy-mm-dd"
          placeholder="เลือกวันเริ่มต้น"
          showButtonBar
          class="filter-control"
        />
      </div>

      <div class="form-group">
        <label class="filter-label">ถึงวันที่</label>
        <DatePicker
          v-model="dateTo"
          dateFormat="yy-mm-dd"
          placeholder="เลือกวันสิ้นสุด"
          showButtonBar
          class="filter-control"
        />
      </div>

      <div class="form-group">
        <label class="filter-label">หมวดหมู่</label>
        <Select
          v-model="category"
          :options="EXPENSE_CATEGORIES"
          optionLabel="label"
          optionValue="value"
          placeholder="ทุกหมวดหมู่"
          showClear
          class="filter-control"
        />
      </div>

      <div class="form-group">
        <label class="filter-label">ร้านอาหาร</label>
        <Select
          v-model="restaurantId"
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

    <div class="filters-actions">
      <Button
        v-if="hasActiveFilters"
        type="button"
        label="ล้างตัวกรอง"
        icon="pi pi-times"
        text
        severity="secondary"
        @click="handleReset"
      />
      <Button
        type="button"
        label="กรองรายการ"
        icon="pi pi-filter"
        class="p-button-outlined"
        @click="handleSearch"
      />
    </div>
  </div>
</template>

<style scoped>
.expense-filters {
  padding: 1rem 1.15rem;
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
}

.filter-control {
  width: 100%;
}

.filter-control :deep(.p-datepicker-input) {
  width: 100%;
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
</style>
