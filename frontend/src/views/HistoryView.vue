<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { useExpensesStore } from '@/stores/expenses'
import { useBudgetStore } from '@/stores/budget'
import { useRestaurantsStore } from '@/stores/restaurants'
import { useFormat } from '@/composables/useFormat'
import { useAnimatedNumber } from '@/composables/useAnimatedNumber'
import { getCategoryMeta } from '@/utils/constants'
import { formatDateInput } from '@/utils/date'
import type { Expense, ExpenseFilters as ExpenseFiltersType } from '@/types/expense'
import ExpenseFilters from '@/components/expense/ExpenseFilters.vue'
import ExpenseList from '@/components/expense/ExpenseList.vue'
import EmptyState from '@/components/common/EmptyState.vue'
import DataTable from 'primevue/datatable'
import Column from 'primevue/column'
import Button from 'primevue/button'
import { useToast } from 'primevue/usetoast'
import { useConfirm } from 'primevue/useconfirm'

type FilterKey = 'date_from' | 'date_to' | 'category' | 'restaurant_id'

interface ActiveFilterChip {
  key: FilterKey
  label: string
}

const router = useRouter()
const { formatTHB, formatDateShortTH } = useFormat()
const expensesStore = useExpensesStore()
const budgetStore = useBudgetStore()
const restaurantsStore = useRestaurantsStore()
const toast = useToast()
const confirm = useConfirm()

const filters = ref<ExpenseFiltersType>({ page: 1, per_page: 20 })
const showFilters = ref(false)
const exporting = ref(false)
const loadError = ref<string | null>(null)

const activeFilterCount = computed(() => {
  let count = 0
  if (filters.value.date_from) count++
  if (filters.value.date_to) count++
  if (filters.value.category) count++
  if (filters.value.restaurant_id) count++
  return count
})

const activeFilterChips = computed<ActiveFilterChip[]>(() => {
  const chips: ActiveFilterChip[] = []
  if (filters.value.date_from) {
    chips.push({
      key: 'date_from',
      label: `ตั้งแต่ ${formatDateShortTH(filters.value.date_from) || filters.value.date_from}`,
    })
  }
  if (filters.value.date_to) {
    chips.push({
      key: 'date_to',
      label: `ถึง ${formatDateShortTH(filters.value.date_to) || filters.value.date_to}`,
    })
  }
  if (filters.value.category) {
    chips.push({
      key: 'category',
      label: `หมวดหมู่: ${getCategoryLabel(filters.value.category)}`,
    })
  }
  if (filters.value.restaurant_id) {
    const matched = restaurantsStore.restaurants.find(
      (r) => r.id === filters.value.restaurant_id
    )
    chips.push({
      key: 'restaurant_id',
      label: `ร้าน: ${matched?.name || `ร้าน #${filters.value.restaurant_id}`}`,
    })
  }
  return chips
})

const totalAmountInList = computed(() =>
  expensesStore.expenses.reduce((sum, item) => sum + (Number(item.amount) || 0), 0)
)

const animatedTotalAmount = useAnimatedNumber(totalAmountInList, { duration: 380 })
const animatedVisibleCount = useAnimatedNumber(
  () => expensesStore.expenses.length,
  { duration: 300 }
)
const animatedServerTotal = useAnimatedNumber(
  () => expensesStore.meta?.total ?? 0,
  { duration: 340 }
)

async function loadData() {
  loadError.value = null
  try {
    await expensesStore.fetchExpenses(filters.value)
  } catch (err: any) {
    loadError.value =
      err?.response?.data?.error?.message ||
      expensesStore.error ||
      err?.message ||
      'ไม่สามารถโหลดประวัติการใช้จ่ายได้'
  }
}

onMounted(() => {
  loadData()
})

function handleSearch(newFilters: ExpenseFiltersType) {
  filters.value = { ...newFilters, per_page: 20, page: 1 }
  loadData()
}

function handleReset() {
  filters.value = { page: 1, per_page: 20 }
  loadData()
}

function removeFilterChip(key: FilterKey) {
  const next: ExpenseFiltersType = { ...filters.value, page: 1, per_page: 20 }
  delete next[key]
  filters.value = next
  loadData()
}

function getCategoryLabel(cat: string): string {
  return getCategoryMeta(cat).label
}

function getCategoryColor(cat: string): string {
  return getCategoryMeta(cat).color
}

function handleEdit(expense: Expense) {
  router.push(`/expenses/${expense.id}/edit`)
}

function handleDelete(expense: Expense) {
  confirm.require({
    message: `ต้องการลบรายการ "${expense.menu?.name || 'มื้ออาหาร'}" (${formatTHB(expense.amount)}) ใช่หรือไม่?`,
    header: 'ยืนยันการลบรายการ',
    icon: 'pi pi-exclamation-triangle',
    acceptLabel: 'ลบรายการ',
    rejectLabel: 'ยกเลิก',
    acceptClass: 'p-button-danger',
    accept: async () => {
      try {
        await expensesStore.deleteExpense(expense.id)
      } catch (err: any) {
        toast.add({
          severity: 'error',
          summary: 'ลบไม่สำเร็จ',
          detail:
            err?.response?.data?.error?.message ||
            expensesStore.error ||
            err?.message ||
            'เกิดข้อผิดพลาดในการลบรายการ',
          life: 3500,
        })
        return
      }

      toast.add({
        severity: 'success',
        summary: 'ลบสำเร็จ',
        detail: 'ลบรายการรายจ่ายเรียบร้อยแล้ว',
        life: 3000,
      })

      void budgetStore.fetchBudgetSummary().catch(() => {})

      const currentPage = filters.value.page || 1
      if (expensesStore.expenses.length === 0 && currentPage > 1) {
        filters.value = { ...filters.value, page: currentPage - 1 }
        await loadData()
      } else if (expensesStore.meta && expensesStore.meta.total_pages > 1) {
        await loadData()
      }
    },
  })
}

async function extractExportErrorMessage(err: any): Promise<string> {
  const data = err?.response?.data
  if (data instanceof Blob) {
    try {
      const text = await data.text()
      const parsed = JSON.parse(text)
      const apiMsg = parsed?.error?.message || parsed?.message
      if (typeof apiMsg === 'string' && apiMsg.trim()) {
        return apiMsg.trim()
      }
    } catch {
      // Fall back to standard Axios/store error message when Blob is not JSON
    }
  }
  return (
    err?.response?.data?.error?.message ||
    expensesStore.error ||
    err?.message ||
    'ไม่สามารถส่งออกไฟล์ CSV ได้'
  )
}

async function handleExportCsv() {
  exporting.value = true
  try {
    const blob = await expensesStore.exportCsv(filters.value)
    const url = URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url
    link.download = `lunch-expenses-${formatDateInput(new Date())}.csv`
    document.body.appendChild(link)
    link.click()
    document.body.removeChild(link)
    setTimeout(() => URL.revokeObjectURL(url), 1000)
    toast.add({
      severity: 'success',
      summary: 'ส่งออกสำเร็จ',
      detail: 'ดาวน์โหลดไฟล์ CSV เรียบร้อยแล้ว',
      life: 3000,
    })
  } catch (err: any) {
    const detail = await extractExportErrorMessage(err)
    toast.add({
      severity: 'error',
      summary: 'ส่งออกไม่สำเร็จ',
      detail,
      life: 3500,
    })
  } finally {
    exporting.value = false
  }
}

function goToPage(nextPage: number) {
  filters.value = { ...filters.value, page: nextPage }
  loadData()
}
</script>

<template>
  <div class="history-page page-container">
    <header class="page-header ledger-header">
      <div>
        <span class="editorial-eyebrow">สมุดบันทึกรายจ่าย</span>
        <h1 class="page-title">ประวัติการใช้จ่าย</h1>
        <p class="page-subtitle">ตรวจสอบ แก้ไข หรือส่งออกรายการมื้อเที่ยงย้อนหลังตามเวลาประเทศไทย</p>
      </div>

      <div class="header-actions">
        <Button
          type="button"
          :label="showFilters ? 'ซ่อนตัวกรอง' : 'ตัวกรอง'"
          icon="pi pi-filter"
          :badge="activeFilterCount > 0 ? String(activeFilterCount) : undefined"
          :aria-expanded="showFilters"
          aria-controls="history-filters-panel"
          class="p-button-outlined filter-toggle-btn"
          @click="showFilters = !showFilters"
        />
        <Button
          type="button"
          icon="pi pi-download"
          label="ส่งออก CSV"
          :loading="exporting"
          class="p-button-outlined"
          @click="handleExportCsv"
        />
        <Button
          type="button"
          icon="pi pi-plus"
          label="เพิ่มรายการ"
          @click="router.push('/expenses/add')"
        />
      </div>
    </header>

    <!-- Active Filter Chips Bar -->
    <div
      v-if="activeFilterCount > 0"
      class="filter-chip-bar"
      role="region"
      aria-label="ตัวกรองที่กำลังใช้งาน"
    >
      <TransitionGroup name="list-motion" tag="div" class="active-chips-list">
        <button
          v-for="chip in activeFilterChips"
          :key="chip.key"
          type="button"
          class="filter-chip"
          :aria-label="`ลบตัวกรอง ${chip.label}`"
          @click="removeFilterChip(chip.key)"
        >
          <span>{{ chip.label }}</span>
          <i class="pi pi-times" aria-hidden="true" />
        </button>
      </TransitionGroup>

      <button
        type="button"
        class="clear-all-chips-btn"
        @click="handleReset"
      >
        ล้างทั้งหมด
      </button>
    </div>

    <!-- Filters (Smooth CSS grid disclosure; inert blocks tab focus when hidden) -->
    <div
      id="history-filters-panel"
      class="collapse-wrapper"
      :class="{ 'is-open': showFilters }"
      :aria-hidden="!showFilters"
      :inert="!showFilters"
    >
      <div class="collapse-inner">
        <div class="filters-panel">
          <ExpenseFilters
            v-model="filters"
            @search="handleSearch"
            @reset="handleReset"
          />
        </div>
      </div>
    </div>

    <!-- Ledger Summary Strip -->
    <div
      v-if="!loadError && expensesStore.expenses.length > 0"
      class="summary-strip app-card app-card--tinted"
    >
      <div class="summary-item">
        <span class="summary-label">รายการที่แสดง</span>
        <span class="summary-value tabular-nums">
          {{ Math.round(animatedVisibleCount) }}
          <template v-if="expensesStore.meta?.total"> / {{ Math.round(animatedServerTotal) }}</template>
          รายการ
        </span>
        <span class="summary-order-note">เรียงจากรายการล่าสุด · หน้าละ 20 รายการ</span>
      </div>
      <div class="summary-item summary-item-right">
        <span class="summary-label">ยอดรวมหน้านี้</span>
        <span class="summary-value summary-amount tabular-nums">
          {{ formatTHB(animatedTotalAmount) }}
        </span>
      </div>
    </div>

    <!-- Error State -->
    <div v-if="loadError" class="app-card error-banner" role="alert">
      <div class="error-banner-left">
        <i class="pi pi-exclamation-triangle text-coral" aria-hidden="true" />
        <div>
          <p class="error-title">ไม่สามารถโหลดประวัติการใช้จ่ายได้</p>
          <p class="error-sub">{{ loadError }}</p>
        </div>
      </div>
      <Button
        type="button"
        label="ลองใหม่"
        icon="pi pi-refresh"
        size="small"
        class="p-button-outlined"
        @click="loadData"
      />
    </div>

    <!-- Mobile Card List (< 768px) -->
    <div v-else class="mobile-only-list">
      <ExpenseList
        :expenses="expensesStore.expenses"
        :loading="expensesStore.loading"
        empty-title="ไม่พบประวัติรายจ่าย"
        empty-message="ยังไม่มีรายการในช่วงเวลาหรือตัวกรองที่เลือก"
        empty-action-label="บันทึกมื้อกลางวัน"
        @edit="handleEdit"
        @delete="handleDelete"
        @add-new="router.push('/expenses/add')"
      />
    </div>

    <!-- Desktop Editorial Ledger DataTable (>= 768px) -->
    <div v-if="!loadError" class="desktop-only-table app-card table-card">
      <DataTable
        :value="expensesStore.expenses"
        :loading="expensesStore.loading"
        stripedRows
        class="history-table"
      >
        <template #empty>
          <EmptyState
            icon="pi pi-receipt"
            title="ไม่พบประวัติรายจ่าย"
            message="ยังไม่มีรายการในช่วงเวลาหรือตัวกรองที่เลือก"
            action-label="บันทึกมื้อกลางวัน"
            action-icon="pi pi-plus"
            :on-action="() => router.push('/expenses/add')"
          />
        </template>

        <Column field="date" header="วันที่" style="width: 15%">
          <template #body="{ data }">
            <span class="date-cell tabular-nums">{{ formatDateShortTH(data.date) }}</span>
          </template>
        </Column>

        <Column field="menu.name" header="เมนูอาหาร" style="width: 25%">
          <template #body="{ data }">
            <div class="menu-cell">
              <span class="menu-name">{{ data.menu?.name || 'มื้ออาหาร' }}</span>
              <span v-if="data.note" class="menu-note">{{ data.note }}</span>
            </div>
          </template>
        </Column>

        <Column field="restaurant.name" header="ร้านอาหาร" style="width: 19%">
          <template #body="{ data }">
            <span class="restaurant-cell">{{ data.restaurant?.name || '-' }}</span>
          </template>
        </Column>

        <Column field="category" header="หมวดหมู่" style="width: 16%">
          <template #body="{ data }">
            <span
              class="badge"
              :style="{
                backgroundColor: getCategoryColor(data.category) + '1A',
                color: getCategoryColor(data.category)
              }"
            >
              {{ getCategoryLabel(data.category) }}
            </span>
          </template>
        </Column>

        <Column field="amount" header="จำนวนเงิน" style="width: 13%">
          <template #body="{ data }">
            <span class="amount-cell tabular-nums">{{ formatTHB(data.amount) }}</span>
          </template>
        </Column>

        <Column header="จัดการ" style="width: 12%">
          <template #body="{ data }">
            <div class="row-actions">
              <Button
                type="button"
                icon="pi pi-pencil"
                text
                rounded
                class="row-action-btn"
                :aria-label="`แก้ไข ${data.menu?.name || 'มื้ออาหาร'}`"
                @click="handleEdit(data)"
              />
              <Button
                type="button"
                icon="pi pi-trash"
                text
                rounded
                severity="danger"
                class="row-action-btn"
                :aria-label="`ลบ ${data.menu?.name || 'มื้ออาหาร'}`"
                @click="handleDelete(data)"
              />
            </div>
          </template>
        </Column>
      </DataTable>
    </div>

    <!-- Server Pagination -->
    <nav
      v-if="!loadError && expensesStore.meta && expensesStore.meta.total_pages > 1"
      class="pagination-bar"
      aria-label="แบ่งหน้าประวัติรายจ่าย"
    >
      <Button
        type="button"
        label="ก่อนหน้า"
        icon="pi pi-chevron-left"
        class="p-button-outlined"
        size="small"
        :disabled="expensesStore.meta.page <= 1 || expensesStore.loading"
        @click="goToPage(expensesStore.meta.page - 1)"
      />
      <span class="page-indicator tabular-nums">
        หน้า {{ expensesStore.meta.page }} / {{ expensesStore.meta.total_pages }}
      </span>
      <Button
        type="button"
        label="ถัดไป"
        icon="pi pi-chevron-right"
        iconPos="right"
        class="p-button-outlined"
        size="small"
        :disabled="expensesStore.meta.page >= expensesStore.meta.total_pages || expensesStore.loading"
        @click="goToPage(expensesStore.meta.page + 1)"
      />
    </nav>
  </div>
</template>

<style scoped>
.history-page {
  width: 100%;
}

.ledger-header {
  align-items: flex-end;
}

.editorial-eyebrow {
  display: inline-block;
  font-size: 0.74rem;
  font-weight: 700;
  color: var(--mango-dark);
  letter-spacing: 0;
  margin-bottom: 0.2rem;
}

.text-coral {
  color: var(--warning-coral);
}

.header-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
}

/* Active Filter Chips Bar */
.filter-chip-bar {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.5rem;
  padding: 0.25rem 0;
}

.active-chips-list {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.45rem;
}

.filter-chip {
  display: inline-flex;
  align-items: center;
  gap: 0.4rem;
  min-height: 36px;
  padding: 0.3rem 0.72rem;
  border-radius: var(--border-radius-full);
  border: 1px solid rgba(22, 62, 50, 0.2);
  background: var(--primary-light);
  color: var(--primary-color);
  font-family: var(--font-sans);
  font-size: 0.8rem;
  font-weight: 600;
  cursor: pointer;
  transition:
    background-color var(--transition-fast),
    border-color var(--transition-fast),
    color var(--transition-fast),
    transform var(--duration-instant) var(--ease-out-quart);
}

.filter-chip:hover {
  background: #DCE8E2;
  border-color: var(--primary-color);
}

.filter-chip:active {
  transform: scale(0.96);
}

.filter-chip .pi {
  font-size: 0.7rem;
  opacity: 0.8;
}

.clear-all-chips-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-height: 36px;
  padding: 0.3rem 0.65rem;
  border: 1px solid transparent;
  border-radius: var(--border-radius-full);
  background: transparent;
  color: var(--text-muted);
  font-family: var(--font-sans);
  font-size: 0.8rem;
  font-weight: 600;
  cursor: pointer;
  transition:
    background-color var(--transition-fast),
    color var(--transition-fast),
    transform var(--duration-instant) var(--ease-out-quart);
}

.clear-all-chips-btn:hover {
  background: var(--surface-subtle);
  color: var(--text-main);
}

.clear-all-chips-btn:active {
  transform: scale(0.96);
}

@media (hover: none), (pointer: coarse), (max-width: 767px) {
  .filter-chip,
  .clear-all-chips-btn {
    min-height: 44px;
  }
}

.summary-strip {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 1rem;
  padding: 0.9rem 1.2rem;
}

.summary-item {
  display: flex;
  flex-direction: column;
  gap: 0.12rem;
}

.summary-item-right {
  align-items: flex-end;
}

.summary-label {
  font-size: 0.78rem;
  color: var(--text-muted);
}

.summary-value {
  font-size: 1rem;
  font-weight: 700;
  color: var(--text-main);
}

.summary-order-note {
  font-size: 0.74rem;
  color: var(--text-muted);
  margin-top: 0.05rem;
}

.summary-amount {
  color: var(--primary-color);
  font-size: 1.22rem;
}

.error-banner {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 0.75rem;
  background: var(--warning-coral-light);
  border-color: rgba(200, 50, 43, 0.28);
}

.error-banner-left {
  display: flex;
  align-items: center;
  gap: 0.75rem;
}

.error-title {
  margin: 0;
  font-weight: 700;
  color: var(--warning-coral);
  font-size: 0.95rem;
}

.error-sub {
  margin: 0.15rem 0 0;
  font-size: 0.8rem;
  color: var(--text-muted);
}

.mobile-only-list {
  display: block;
}

.desktop-only-table {
  display: none;
  padding: 0;
  overflow: hidden;
}

@media (min-width: 768px) {
  .mobile-only-list {
    display: none;
  }
  .desktop-only-table {
    display: block;
  }
}

.table-card :deep(.p-datatable-thead > tr > th) {
  background: var(--surface-subtle);
  color: var(--text-muted);
  font-size: 0.78rem;
  font-weight: 700;
  border-bottom: 1px solid var(--surface-border);
  padding: 0.78rem 1rem;
}

.table-card :deep(.p-datatable-tbody > tr > td) {
  padding: 0.78rem 1rem;
  border-bottom: 1px solid var(--surface-border);
}

.table-card :deep(.p-datatable-tbody > tr.p-row-odd) {
  background: rgba(247, 246, 242, 0.55);
}

.date-cell {
  font-size: 0.85rem;
  color: var(--text-muted);
  white-space: nowrap;
}

.menu-cell {
  display: flex;
  flex-direction: column;
}

.menu-name {
  font-weight: 600;
  color: var(--text-main);
}

.menu-note {
  font-size: 0.78rem;
  color: var(--text-muted);
}

.restaurant-cell {
  font-size: 0.88rem;
  color: var(--text-main);
}

.amount-cell {
  font-weight: 700;
  color: var(--primary-color);
}

.row-actions {
  display: flex;
  align-items: center;
  gap: 0.15rem;
}

.row-action-btn {
  min-width: 44px;
  min-height: 44px;
}

.pagination-bar {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 1rem;
  margin-top: 0.5rem;
}

.page-indicator {
  font-size: 0.875rem;
  font-weight: 600;
  color: var(--text-muted);
}
</style>
