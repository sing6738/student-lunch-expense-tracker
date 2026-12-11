<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { useExpensesStore } from '@/stores/expenses'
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
const toast = useToast()
const confirm = useConfirm()

const expenseId = Number(route.params.id)
const expenseData = ref<any>(null)
const loading = ref(true)
const loadError = ref<string | null>(null)
const deleting = ref(false)

async function fetchExpense() {
  loading.value = true
  loadError.value = null
  try {
    const res = await expensesApi.get(expenseId)
    if (res.data.success && res.data.data) {
      expenseData.value = res.data.data
    } else {
      loadError.value = 'ไม่พบข้อมูลรายการรายจ่ายนี้'
    }
  } catch (err: any) {
    loadError.value = err.response?.data?.error?.message || 'ไม่สามารถโหลดข้อมูลรายการได้'
    toast.add({ severity: 'error', summary: 'โหลดข้อมูลไม่สำเร็จ', detail: loadError.value, life: 3000 })
  } finally {
    loading.value = false
  }
}

onMounted(fetchExpense)

const handleSubmit = async (data: any) => {
  try {
    await expensesStore.updateExpense(expenseId, data)
    toast.add({ severity: 'success', summary: 'สำเร็จ', detail: 'แก้ไขข้อมูลมื้ออาหารแล้ว', life: 3000 })
    router.push('/history')
  } catch (err: any) {
    toast.add({ severity: 'error', summary: 'เกิดข้อผิดพลาด', detail: expensesStore.error || err.message, life: 3000 })
  }
}

function handleDelete() {
  confirm.require({
    message: 'ต้องการลบรายการรายจ่ายนี้ใช่หรือไม่? การกระทำนี้ไม่สามารถย้อนกลับได้',
    header: 'ยืนยันการลบรายการ',
    icon: 'pi pi-exclamation-triangle',
    acceptLabel: 'ลบรายการ',
    rejectLabel: 'ยกเลิก',
    acceptClass: 'p-button-danger',
    accept: async () => {
      deleting.value = true
      try {
        await expensesStore.deleteExpense(expenseId)
        toast.add({ severity: 'success', summary: 'ลบแล้ว', detail: 'ลบรายการรายจ่ายเรียบร้อยแล้ว', life: 3000 })
        router.push('/history')
      } catch (err: any) {
        toast.add({ severity: 'error', summary: 'ลบไม่สำเร็จ', detail: err.message || 'เกิดข้อผิดพลาด', life: 3000 })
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
          <i class="pi pi-arrow-left"></i>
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
        :initial-data="expenseData"
        :is-editing="true"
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
  transition: background-color var(--transition-fast);
}

.back-link-btn:hover {
  background: var(--surface-hover);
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
