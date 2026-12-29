<script setup lang="ts">
import { ref, computed, watch } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { useExpensesStore } from '@/stores/expenses'
import { useBudgetStore } from '@/stores/budget'
import { expensesApi } from '@/api/expenses'
import ExpenseForm from '@/components/expense/ExpenseForm.vue'
import LoadingSpinner from '@/components/common/LoadingSpinner.vue'
import EmptyState from '@/components/common/EmptyState.vue'
import Button from 'primevue/button'
import { useToast } from 'primevue/usetoast'
import { useConfirm } from 'primevue/useconfirm'

const router = useRouter()
const route = useRoute()
const expensesStore = useExpensesStore()
const budgetStore = useBudgetStore()
const toast = useToast()
const confirm = useConfirm()

const expenseId = computed<number | null>(() => {
  const raw = Array.isArray(route.params.id) ? route.params.id[0] : route.params.id
  if (typeof raw !== 'string' || !/^\d+$/.test(raw)) return null
  const n = Number(raw)
  return Number.isInteger(n) && n > 0 ? n : null
})

const expenseData = ref<any>(null)
const loading = ref(true)
const loadError = ref<string | null>(null)
const submitting = ref(false)
const deleting = ref(false)

let fetchSeq = 0

async function fetchExpense(id: number | null) {
  const seq = ++fetchSeq
  expenseData.value = null
  loadError.value = null

  if (id === null) {
    loading.value = false
    loadError.value = 'รหัสรายการรายจ่ายไม่ถูกต้อง'
    return
  }

  loading.value = true
  try {
    const res = await expensesApi.get(id)
    if (seq !== fetchSeq) return
    if (res.data.success && res.data.data) {
      expenseData.value = res.data.data
    } else {
      loadError.value = 'ไม่พบข้อมูลรายการรายจ่ายนี้'
    }
  } catch (err: any) {
    if (seq !== fetchSeq) return
    loadError.value = err.response?.data?.error?.message || expensesStore.error || err.message || 'ไม่สามารถโหลดข้อมูลรายการได้'
    toast.add({ severity: 'error', summary: 'โหลดข้อมูลไม่สำเร็จ', detail: loadError.value, life: 3000 })
  } finally {
    if (seq === fetchSeq) {
      loading.value = false
    }
  }
}

watch(
  expenseId,
  (id) => {
    void fetchExpense(id)
  },
  { immediate: true }
)

const handleSubmit = async (data: any) => {
  const id = expenseId.value
  if (id === null || submitting.value || deleting.value) return
  submitting.value = true
  try {
    await expensesStore.updateExpense(id, data)
    await budgetStore.fetchBudgetSummary().catch(() => {})
    toast.add({ severity: 'success', summary: 'สำเร็จ', detail: 'แก้ไขข้อมูลมื้ออาหารแล้ว', life: 3000 })
    router.push('/history')
  } catch (err: any) {
    const detail = err.response?.data?.error?.message || expensesStore.error || err.message || 'เกิดข้อผิดพลาดในการแก้ไขรายการ'
    toast.add({ severity: 'error', summary: 'เกิดข้อผิดพลาด', detail, life: 3500 })
  } finally {
    submitting.value = false
  }
}

function handleDelete() {
  const id = expenseId.value
  if (id === null || deleting.value || submitting.value) return
  confirm.require({
    message: 'ต้องการลบรายการรายจ่ายนี้ใช่หรือไม่? การกระทำนี้ไม่สามารถย้อนกลับได้',
    header: 'ยืนยันการลบรายการ',
    icon: 'pi pi-exclamation-triangle',
    acceptLabel: 'ลบรายการ',
    rejectLabel: 'ยกเลิก',
    acceptClass: 'p-button-danger',
    accept: async () => {
      if (deleting.value || submitting.value) return
      deleting.value = true
      try {
        await expensesStore.deleteExpense(id)
        await budgetStore.fetchBudgetSummary().catch(() => {})
        toast.add({ severity: 'success', summary: 'ลบแล้ว', detail: 'ลบรายการรายจ่ายเรียบร้อยแล้ว', life: 3000 })
        router.push('/history')
      } catch (err: any) {
        const detail = err.response?.data?.error?.message || expensesStore.error || err.message || 'เกิดข้อผิดพลาด'
        toast.add({ severity: 'error', summary: 'ลบไม่สำเร็จ', detail, life: 3500 })
      } finally {
        deleting.value = false
      }
    }
  })
}
</script>

<template>
  <div class="edit-expense-page">
    <div class="page-header-row">
      <div class="page-header-left">
        <button type="button" class="back-link-btn" aria-label="ย้อนกลับ" @click="router.back()">
          <i class="pi pi-arrow-left" aria-hidden="true"></i>
        </button>
        <div>
          <h1 class="page-title">แก้ไขรายการรายจ่าย</h1>
          <p class="page-sub">ปรับปรุงข้อมูลเมนูหรือยอดเงิน</p>
        </div>
      </div>

      <Button
        v-if="expenseData"
        type="button"
        label="ลบรายการ"
        icon="pi pi-trash"
        severity="danger"
        text
        :loading="deleting"
        :disabled="submitting || deleting"
        @click="handleDelete"
      />
    </div>

    <div v-if="loading" class="app-card loading-card">
      <LoadingSpinner :size="36" label="กำลังโหลดข้อมูลรายการ..." />
    </div>

    <div v-else-if="loadError || !expenseData" class="app-card">
      <EmptyState
        icon="pi pi-exclamation-circle"
        title="ไม่พบรายการรายจ่าย"
        :message="loadError || 'รายการนี้อาจถูกลบไปแล้ว'"
        action-label="กลับหน้าประวัติ"
        action-icon="pi pi-arrow-left"
        :on-action="() => router.push('/history')"
      />
    </div>

    <div v-else class="form-wrapper">
      <ExpenseForm
        :key="expenseId ?? 'invalid'"
        :initial-data="expenseData"
        :is-editing="true"
        :is-submitting="submitting"
        @submit="handleSubmit"
        @cancel="router.back()"
      />
    </div>
  </div>
</template>

<style scoped>
.edit-expense-page {
  max-width: 640px;
  margin: 0 auto;
}

.page-header-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.75rem;
  margin-bottom: 1rem;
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
  font-size: 1rem;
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

.loading-card {
  padding: 2rem 1rem;
}

.form-wrapper {
  background: var(--surface-card);
  border: 1px solid var(--surface-border);
  border-radius: var(--border-radius-lg);
  padding: 1.25rem 1rem;
  box-shadow: var(--shadow-sm);
}
</style>
