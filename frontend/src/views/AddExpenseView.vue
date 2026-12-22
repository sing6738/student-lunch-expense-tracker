<script setup lang="ts">
import { ref, computed } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { useExpensesStore } from '@/stores/expenses'
import { useBudgetStore } from '@/stores/budget'
import { useFormat } from '@/composables/useFormat'
import ExpenseForm from '@/components/expense/ExpenseForm.vue'
import CategoryIcon from '@/components/common/CategoryIcon.vue'
import { useToast } from 'primevue/usetoast'

const router = useRouter()
const route = useRoute()
const expensesStore = useExpensesStore()
const budgetStore = useBudgetStore()
const toast = useToast()
const { formatTHB } = useFormat()

// Pre-fill query parameters if navigated from roulette or quick reorder
const initialData = computed(() => {
  return {
    restaurant_id: route.query.restaurant_id ? Number(route.query.restaurant_id) : undefined,
    menu_id: route.query.menu_id ? Number(route.query.menu_id) : undefined,
    price: route.query.price ? Number(route.query.price) : undefined,
    category: route.query.category as string || undefined,
  }
})

// Success state modal/view
const showSuccessModal = ref(false)
const savedRecord = ref<{
  amount: number
  isOffline: boolean
  remainingBudget: number
} | null>(null)
const isSubmitting = ref(false)

const handleSubmit = async (data: any) => {
  isSubmitting.value = true
  try {
    const status = await expensesStore.addExpense(data)
    
    // Calculate projected remaining budget locally first
    const currentRemaining = budgetStore.summary?.remaining_today ?? (budgetStore.summary?.daily_budget ?? 0)
    let finalRemaining = currentRemaining - Number(data.amount)

    if (status === 'offline') {
      // Offline-queued: Do NOT trigger network request fetchBudgetSummary()!
      // Update local store summary optimistically so UI remains consistent
      if (budgetStore.summary) {
        budgetStore.summary.spent_today += Number(data.amount)
        budgetStore.summary.remaining_today = finalRemaining
        budgetStore.summary.is_over_budget = finalRemaining < 0
      }
      
      savedRecord.value = {
        amount: Number(data.amount),
        isOffline: true,
        remainingBudget: finalRemaining
      }
      showSuccessModal.value = true

      toast.add({
        severity: 'info',
        summary: 'บันทึกในคิวออฟไลน์แล้ว',
        detail: 'บันทึกรายการลงเครื่องแล้ว ข้อมูลจะซิงค์อัตโนมัติเมื่อต่ออินเทอร์เน็ต',
        life: 4000
      })
    } else {
      // Online: attempt to refresh budget summary, falling back to local calculation if network blips
      try {
        await budgetStore.fetchBudgetSummary()
        if (budgetStore.summary) {
          finalRemaining = budgetStore.summary.remaining_today
        }
      } catch {
        // network blip after save; keep projected remaining
      }

      savedRecord.value = {
        amount: Number(data.amount),
        isOffline: false,
        remainingBudget: finalRemaining
      }
      showSuccessModal.value = true

      toast.add({
        severity: 'success',
        summary: 'สำเร็จ',
        detail: 'บันทึกรายจ่ายเรียบร้อยแล้ว',
        life: 3000
      })
    }
  } catch (err: any) {
    toast.add({
      severity: 'error',
      summary: 'บันทึกไม่สำเร็จ',
      detail: expensesStore.error || err.message,
      life: 3000
    })
  } finally {
    isSubmitting.value = false
  }
}

function handleAddAnother() {
  showSuccessModal.value = false
  savedRecord.value = null
  // Replace route to clear queries
  router.replace('/expenses/add')
}

function handleBackHome() {
  router.push('/')
}
</script>

<template>
  <div class="add-expense-page">
    <!-- Success Modal Overlay -->
    <Transition name="modal-fade">
      <div v-if="showSuccessModal" class="success-overlay" role="dialog" aria-modal="true" aria-labelledby="success-title">
        <div class="success-card modal-panel">
          <div class="success-icon-wrap" :class="{ 'offline-icon-wrap': savedRecord?.isOffline }">
            <i v-if="savedRecord?.isOffline" class="pi pi-cloud-upload success-vector-icon" aria-hidden="true"></i>
            <CategoryIcon v-else name="check-draw" :size="32" />
          </div>

          <h2 id="success-title" class="success-title">
            {{ savedRecord?.isOffline ? 'บันทึกลงคิวออฟไลน์แล้ว' : 'บันทึกรายการสำเร็จ' }}
          </h2>

          <div v-if="savedRecord?.isOffline" class="offline-sync-tag">
            <i class="pi pi-clock" aria-hidden="true"></i>
            <span>รอซิงค์อัตโนมัติเมื่อออนไลน์</span>
          </div>
          <p v-else class="success-sub">
            ข้อมูลค่าอาหารถูกบันทึกเข้าระบบเรียบร้อยแล้ว
          </p>

          <div class="success-summary-box">
            <div class="summary-line">
              <span class="label">ยอดที่บันทึก</span>
              <span class="value font-bold text-main tabular-nums">{{ formatTHB(savedRecord?.amount || 0) }}</span>
            </div>
            <div class="summary-line">
              <span class="label">
                {{ savedRecord?.isOffline ? 'งบคงเหลือคาดการณ์' : 'งบคงเหลือวันนี้' }}
              </span>
              <span
                class="value font-bold tabular-nums"
                :class="(savedRecord?.remainingBudget || 0) < 0 ? 'text-coral' : 'text-primary'"
              >
                {{ formatTHB(savedRecord?.remainingBudget || 0) }}
              </span>
            </div>
          </div>

          <div class="success-actions">
            <button type="button" class="action-btn-secondary" @click="handleAddAnother">
              <i class="pi pi-plus" aria-hidden="true"></i>
              <span>เพิ่มอีกรายการ</span>
            </button>
            <button type="button" class="action-btn-primary" @click="handleBackHome">
              <i class="pi pi-home" aria-hidden="true"></i>
              <span>กลับหน้าวันนี้</span>
            </button>
          </div>
        </div>
      </div>
    </Transition>

    <!-- Header bar -->
    <div class="page-header-row">
      <div class="page-header-left">
        <button type="button" class="back-link-btn" aria-label="ย้อนกลับ" @click="router.back()">
          <i class="pi pi-arrow-left"></i>
        </button>
        <div>
          <h1 class="page-title">บันทึกมื้อกลางวัน</h1>
          <p class="page-sub">บันทึกง่าย รวดเร็วในไม่กี่วินาที</p>
        </div>
      </div>
      <router-link to="/expenses/add-multi" class="multi-link-pill">
        <i class="pi pi-list-check"></i>
        <span>หลายรายการ</span>
      </router-link>
    </div>

    <!-- Form Container -->
    <div class="form-wrapper">
      <ExpenseForm 
        :key="route.fullPath"
        :initial-data="initialData"
        @submit="handleSubmit" 
        @cancel="router.back()" 
      />
    </div>
  </div>
</template>

<style scoped>
.add-expense-page {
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

.multi-link-pill {
  display: inline-flex;
  align-items: center;
  gap: 0.35rem;
  padding: 0.45rem 0.8rem;
  border-radius: var(--border-radius-full);
  background: var(--primary-light);
  color: var(--primary-color);
  font-size: 0.8rem;
  font-weight: 600;
  text-decoration: none;
  white-space: nowrap;
  min-height: 44px;
  transition: background-color var(--transition-fast);
}

.multi-link-pill:hover {
  background: rgba(27, 77, 62, 0.14);
}

.page-title {
  font-size: 1.25rem;
  font-weight: 700;
  color: var(--primary-color);
  margin: 0;
  line-height: 1.2;
}

.page-sub {
  font-size: 0.775rem;
  color: var(--text-muted);
  margin: 0.15rem 0 0;
}

.form-wrapper {
  background: var(--surface-card);
  border: 1px solid var(--surface-border);
  border-radius: var(--border-radius-lg);
  padding: 1.25rem 1rem;
  box-shadow: 0 4px 16px rgba(27, 77, 62, 0.05);
}

/* Success Modal */
.success-overlay {
  position: fixed;
  inset: 0;
  background: rgba(18, 28, 24, 0.44);
  backdrop-filter: blur(4px);
  z-index: 100;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 1rem;
}

.success-card {
  background: var(--surface-card);
  border: 1px solid var(--surface-border);
  border-radius: 20px;
  padding: 1.75rem 1.5rem;
  width: 100%;
  max-width: 360px;
  text-align: center;
  box-shadow: var(--shadow-lg);
}

.success-icon-wrap {
  width: 64px;
  height: 64px;
  border-radius: 50%;
  background: var(--success-light);
  color: var(--success-color);
  display: flex;
  align-items: center;
  justify-content: center;
  margin: 0 auto 0.9rem;
}

.offline-icon-wrap {
  background: var(--mango-light);
  color: var(--mango-dark);
}

.success-vector-icon {
  font-size: 1.65rem;
}

.success-title {
  font-size: 1.3rem;
  font-weight: 700;
  color: var(--text-main);
  margin: 0 0 0.25rem;
}

.success-sub {
  font-size: 0.84rem;
  color: var(--text-muted);
  margin: 0 0 1.25rem;
}

.offline-sync-tag {
  display: inline-flex;
  align-items: center;
  gap: 0.4rem;
  background: var(--mango-light);
  color: var(--mango-dark);
  border: 1px solid rgba(194, 132, 36, 0.3);
  padding: 0.28rem 0.7rem;
  border-radius: var(--border-radius-full);
  font-size: 0.78rem;
  font-weight: 600;
  margin: 0 auto 1.25rem;
}

.success-summary-box {
  background: var(--surface-hover);
  border-radius: var(--border-radius);
  padding: 0.85rem 1rem;
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
  margin-bottom: 1.25rem;
}

.summary-line {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-size: 0.85rem;
}

.text-coral {
  color: var(--warning-coral);
}

.success-actions {
  display: flex;
  flex-direction: column;
  gap: 0.6rem;
}

.action-btn-primary {
  width: 100%;
  background: var(--primary-color);
  color: #ffffff;
  border: none;
  border-radius: var(--border-radius);
  padding: 0.75rem;
  font-weight: 700;
  font-size: 0.95rem;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 0.4rem;
  font-family: inherit;
  min-height: 48px;
}

.action-btn-secondary {
  width: 100%;
  background: #ffffff;
  color: var(--text-main);
  border: 1.5px solid var(--surface-border);
  border-radius: var(--border-radius);
  padding: 0.75rem;
  font-weight: 600;
  font-size: 0.9rem;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 0.4rem;
  font-family: inherit;
  min-height: 48px;
}

.action-btn-secondary:hover {
  background: var(--surface-hover);
}
</style>
