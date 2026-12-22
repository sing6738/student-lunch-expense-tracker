<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { useExpensesStore } from '@/stores/expenses'
import { useFormat } from '@/composables/useFormat'
import { EXPENSE_CATEGORIES, CATEGORY_COLORS } from '@/utils/constants'
import type { Expense, ExpenseFilters as ExpenseFiltersType } from '@/types/expense'
import ExpenseFilters from '@/components/expense/ExpenseFilters.vue'
import ExpenseList from '@/components/expense/ExpenseList.vue'
import EmptyState from '@/components/common/EmptyState.vue'
import DataTable from 'primevue/datatable'
import Column from 'primevue/column'
import Button from 'primevue/button'
import { useToast } from 'primevue/usetoast'
import { useConfirm } from 'primevue/useconfirm'

const router = useRouter()
const { formatTHB, formatDateShortTH } = useFormat()
const expensesStore = useExpensesStore()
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

const totalAmountInList = computed(() =>
  expensesStore.expenses.reduce((sum, item) => sum + (Number(item.amount) || 0), 0)
)

async function loadData() {
  loadError.value = null
  try {
    await expensesStore.fetchExpenses(filters.value)
  } catch (err: any) {
    loadError.value = expensesStore.error || err.message || 'ไม่สามารถโหลดประวัติการใช้จ่ายได้'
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

function getCategoryLabel(cat: string): string {
  return EXPENSE_CATEGORIES.find(c => c.value === cat)?.label || cat
}

function getCategoryColor(cat: string): string {
  return CATEGORY_COLORS[cat] || '#64748B'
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
        toast.add({
          severity: 'success',
          summary: 'ลบสำเร็จ',
          detail: 'ลบรายการรายจ่ายเรียบร้อยแล้ว',
          life: 3000
        })
      } catch (err: any) {
        toast.add({
          severity: 'error',
          summary: 'ลบไม่สำเร็จ',
          detail: err.message || 'เกิดข้อผิดพลาดในการลบรายการ',
          life: 3000
        })
      }
    }
  })
}

async function handleExportCsv() {
  exporting.value = true
  try {
    const blob = await expensesStore.exportCsv()
    const url = URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url
    link.download = `lunch-expenses-${new Date().toISOString().slice(0, 10)}.csv`
    document.body.appendChild(link)
    link.click()
    document.body.removeChild(link)
    URL.revokeObjectURL(url)
    toast.add({
      severity: 'success',
      summary: 'ส่งออกสำเร็จ',
      detail: 'ดาวน์โหลดไฟล์ CSV เรียบร้อยแล้ว',
      life: 3000
    })
  } catch (err: any) {
    toast.add({
      severity: 'error',
      summary: 'ส่งออกไม่สำเร็จ',
      detail: err.message || 'ไม่สามารถส่งออกไฟล์ CSV ได้',
      life: 3000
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
    <header class="page-header">
      <div>
        <h1 class="page-title">
          <i class="pi pi-history text-primary" aria-hidden="true" />
          ประวัติการใช้จ่าย
        </h1>
        <p class="page-subtitle">ตรวจสอบ แก้ไข หรือส่งออกข้อมูลมื้อเที่ยงย้อนหลัง</p>
      </div>

      <div class="header-actions">
        <Button
          type="button"
          :label="showFilters ? 'ซ่อนตัวกรอง' : 'ตัวกรอง'"
          icon="pi pi-filter"
          :badge="activeFilterCount > 0 ? String(activeFilterCount) : undefined"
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

    <!-- Filters (Smooth CSS grid disclosure) -->
    <div class="collapse-wrapper" :class="{ 'is-open': showFilters }" :aria-hidden="!showFilters">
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

    <!-- Summary Strip -->
    <div class="summary-strip app-card app-card--tinted" v-if="!loadError && expensesStore.expenses.length > 0">
      <div class="summary-item">
        <span class="summary-label">รายการที่แสดง</span>
        <span class="summary-value tabular-nums">
          {{ expensesStore.expenses.length }}
          <template v-if="expensesStore.meta?.total"> / {{ expensesStore.meta.total }}</template>
          รายการ
        </span>
      </div>
      <div class="summary-item summary-item-right">
        <span class="summary-label">ยอดรวมหน้านี้</span>
        <span class="summary-value summary-amount tabular-nums">{{ formatTHB(totalAmountInList) }}</span>
      </div>
    </div>

    <!-- Error State -->
    <div v-if="loadError" class="app-card error-banner">
      <div class="error-banner-left">
        <i class="pi pi-exclamation-triangle text-coral" />
        <div>
          <p class="error-title">ไม่สามารถโหลดประวัติการใช้จ่ายได้</p>
          <p class="error-sub">{{ loadError }}</p>
        </div>
      </div>
      <Button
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
        :on-edit="handleEdit"
        :on-delete="handleDelete"
        @add-new="router.push('/expenses/add')"
      />
    </div>

    <!-- Desktop DataTable (>= 768px) -->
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

        <Column field="date" header="วันที่" sortable style="width: 15%">
          <template #body="{ data }">
            <span class="date-cell">{{ formatDateShortTH(data.date) }}</span>
          </template>
        </Column>

        <Column field="menu.name" header="เมนูอาหาร" style="width: 24%">
          <template #body="{ data }">
            <div class="menu-cell">
              <span class="menu-name">{{ data.menu?.name || 'มื้ออาหาร' }}</span>
              <span v-if="data.note" class="menu-note">{{ data.note }}</span>
            </div>
          </template>
        </Column>

        <Column field="restaurant.name" header="ร้านอาหาร" style="width: 20%">
          <template #body="{ data }">
            <span class="restaurant-cell">{{ data.restaurant?.name || '-' }}</span>
          </template>
        </Column>

        <Column field="category" header="หมวดหมู่" style="width: 17%">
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

        <Column field="amount" header="จำนวนเงิน" sortable style="width: 12%">
          <template #body="{ data }">
            <span class="amount-cell tabular-nums">{{ formatTHB(data.amount) }}</span>
          </template>
        </Column>

        <Column header="จัดการ" style="width: 12%">
          <template #body="{ data }">
            <div class="row-actions">
              <Button
                icon="pi pi-pencil"
                text
                rounded
                aria-label="แก้ไข"
                @click="handleEdit(data)"
              />
              <Button
                icon="pi pi-trash"
                text
                rounded
                severity="danger"
                aria-label="ลบ"
                @click="handleDelete(data)"
              />
            </div>
          </template>
        </Column>
      </DataTable>
    </div>

    <!-- Server Pagination -->
    <div
      v-if="!loadError && expensesStore.meta && expensesStore.meta.total_pages > 1"
      class="pagination-bar"
    >
      <Button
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
        label="ถัดไป"
        icon="pi pi-chevron-right"
        iconPos="right"
        class="p-button-outlined"
        size="small"
        :disabled="expensesStore.meta.page >= expensesStore.meta.total_pages || expensesStore.loading"
        @click="goToPage(expensesStore.meta.page + 1)"
      />
    </div>
  </div>
</template>

<style scoped>
.history-page {
  width: 100%;
}

.text-primary {
  color: var(--primary-color);
}

.text-coral {
  color: var(--warning-coral);
}

.header-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
}

.summary-strip {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 1rem;
  padding: 0.85rem 1.15rem;
}

.summary-item {
  display: flex;
  flex-direction: column;
  gap: 0.1rem;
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

.summary-amount {
  color: var(--primary-color);
  font-size: 1.15rem;
}

.error-banner {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 0.75rem;
  background: var(--warning-coral-light);
  border-color: rgba(220, 38, 38, 0.35);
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

.date-cell {
  font-size: 0.875rem;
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
  font-size: 0.9rem;
  color: var(--text-main);
}

.amount-cell {
  font-weight: 700;
  color: var(--primary-color);
}

.row-actions {
  display: flex;
  align-items: center;
  gap: 0.25rem;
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
