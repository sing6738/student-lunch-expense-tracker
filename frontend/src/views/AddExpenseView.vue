<script setup lang="ts">
import { ref, computed, watch, onUnmounted } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { useExpensesStore } from '@/stores/expenses'
import { useBudgetStore } from '@/stores/budget'
import { useFormat } from '@/composables/useFormat'
import { formatDateInput, formatDateShortTH, getBangkokTodayStr } from '@/utils/date'
import ExpenseForm from '@/components/expense/ExpenseForm.vue'
import CategoryIcon from '@/components/common/CategoryIcon.vue'
import { useToast } from 'primevue/usetoast'

const router = useRouter()
const route = useRoute()
const expensesStore = useExpensesStore()
const budgetStore = useBudgetStore()
const toast = useToast()
const { formatTHB } = useFormat()

function parsePositiveQueryInt(val: unknown): number | undefined {
  const raw = Array.isArray(val) ? val[0] : val
  if (raw === undefined || raw === null || raw === '') return undefined
  const n = Number(raw)
  return Number.isInteger(n) && n > 0 ? n : undefined
}

function parseFiniteQueryPrice(val: unknown): number | undefined {
  const raw = Array.isArray(val) ? val[0] : val
  if (raw === undefined || raw === null || raw === '') return undefined
  const n = Number(raw)
  return Number.isFinite(n) && n >= 0 ? n : undefined
}

// Pre-fill query parameters if navigated from roulette or quick reorder
const initialData = computed(() => {
  const rawCategory = Array.isArray(route.query.category) ? route.query.category[0] : route.query.category
  return {
    restaurant_id: parsePositiveQueryInt(route.query.restaurant_id),
    menu_id: parsePositiveQueryInt(route.query.menu_id),
    price: parseFiniteQueryPrice(route.query.price),
    category: typeof rawCategory === 'string' && rawCategory.trim() ? rawCategory : undefined,
  }
})

// Success state modal/view
const showSuccessModal = ref(false)
const savedRecord = ref<{
  amount: number
  date: string
  isToday: boolean
  isOffline: boolean
  budgetState: 'configured' | 'unset' | 'unavailable'
  remainingBudget: number | null
} | null>(null)
const submitting = ref(false)

watch(showSuccessModal, (open) => {
  if (typeof document !== 'undefined') {
    document.body.style.overflow = open ? 'hidden' : ''
  }
})

onUnmounted(() => {
  if (typeof document !== 'undefined') {
    document.body.style.overflow = ''
  }
})

const handleSubmit = async (data: any) => {
  if (submitting.value) return
  submitting.value = true
  try {
    const savedAmount = Number(data.amount) || 0
    const savedDate = data.date ? (formatDateInput(data.date) || getBangkokTodayStr()) : getBangkokTodayStr()
    const isToday = savedDate === getBangkokTodayStr()

    const status = await expensesStore.addExpense({ ...data, date: savedDate })

    let finalRemaining: number | null = null
    let budgetState: 'configured' | 'unset' | 'unavailable' = 'unavailable'

    if (status === 'offline') {
      // Offline-queued: Do NOT trigger network request fetchBudgetSummary()!
      if (budgetStore.summary === null) {
        budgetState = 'unavailable'
      } else if ((budgetStore.summary.daily_budget ?? 0) > 0) {
        budgetState = 'configured'
        if (isToday) {
          finalRemaining = budgetStore.summary.remaining_today - savedAmount
          budgetStore.summary.spent_today += savedAmount
          budgetStore.summary.remaining_today = finalRemaining
          budgetStore.summary.is_over_budget = finalRemaining < 0
        }
      } else {
        budgetState = 'unset'
        if (isToday) {
          budgetStore.summary.spent_today += savedAmount
          budgetStore.summary.is_over_budget = false
        }
      }

      savedRecord.value = {
        amount: savedAmount,
        date: savedDate,
        isToday,
        isOffline: true,
        budgetState,
        remainingBudget: isToday && budgetState === 'configured' ? finalRemaining : null
      }
      showSuccessModal.value = true

      toast.add({
        severity: 'info',
        summary: 'บันทึกในคิวออฟไลน์แล้ว',
        detail: 'บันทึกรายการลงเครื่องแล้ว ข้อมูลจะซิงค์อัตโนมัติเมื่อต่ออินเทอร์เน็ต',
        life: 4000
      })
    } else {
      // Online: attempt to refresh budget summary, falling back safely if network blips
      try {
        await budgetStore.fetchBudgetSummary()
        if (budgetStore.summary === null) {
          budgetState = 'unavailable'
        } else if ((budgetStore.summary.daily_budget ?? 0) > 0) {
          budgetState = 'configured'
          finalRemaining = isToday ? budgetStore.summary.remaining_today : null
        } else {
          budgetState = 'unset'
        }
      } catch {
        if (budgetStore.summary === null) {
          budgetState = 'unavailable'
        } else if ((budgetStore.summary.daily_budget ?? 0) > 0) {
          budgetState = 'configured'
          finalRemaining = isToday ? budgetStore.summary.remaining_today - savedAmount : null
        } else {
          budgetState = 'unset'
        }
      }

      savedRecord.value = {
        amount: savedAmount,
        date: savedDate,
        isToday,
        isOffline: false,
        budgetState,
        remainingBudget: isToday && budgetState === 'configured' ? finalRemaining : null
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
    const detail = err.response?.data?.error?.message || expensesStore.error || err.message || 'ไม่สามารถบันทึกรายจ่ายได้'
    toast.add({
      severity: 'error',
      summary: 'บันทึกไม่สำเร็จ',
      detail,
      life: 3500
    })
  } finally {
    submitting.value = false
  }
}

function handleAddAnother() {
  showSuccessModal.value = false
  savedRecord.value = null
  // Replace route to clear queries
  router.replace('/expenses/add')
}

function handleBackHome() {
  showSuccessModal.value = false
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
            {{ savedRecord?.isToday ? (savedRecord.budgetState === 'configured' ? 'ตัดยอดมื้ออาหารออกจากงบวันนี้แล้ว' : 'บันทึกมื้ออาหารวันนี้เรียบร้อยแล้ว') : `บันทึกย้อนหลังวันที่ ${formatDateShortTH(savedRecord?.date || '')} เรียบร้อยแล้ว` }}
          </p>

          <div class="success-summary-box">
            <div class="summary-line">
              <span class="label">ยอดที่บันทึก</span>
              <span class="value font-bold text-main tabular-nums">{{ formatTHB(savedRecord?.amount || 0) }}</span>
            </div>
            <div v-if="savedRecord && !savedRecord.isToday" class="summary-line">
              <span class="label">ผลกระทบงบวันนี้</span>
              <span class="value font-semibold text-muted">ไม่กระทบงบวันนี้</span>
            </div>
            <div v-else-if="savedRecord && savedRecord.budgetState === 'configured' && savedRecord.remainingBudget !== null" class="summary-line">
              <span class="label">
                {{ savedRecord.isOffline ? 'งบคงเหลือคาดการณ์' : 'งบคงเหลือวันนี้' }}
              </span>
              <span
                class="value font-bold tabular-nums"
                :class="savedRecord.remainingBudget < 0 ? 'text-coral' : 'text-primary'"
              >
                {{ formatTHB(savedRecord.remainingBudget) }}
              </span>
            </div>
            <div v-else-if="savedRecord && savedRecord.budgetState === 'unset'" class="summary-line">
              <span class="label">งบคงเหลือวันนี้</span>
              <span class="value text-muted">ยังไม่ได้ตั้งงบรายวัน</span>
            </div>
            <div v-else class="summary-line">
              <span class="label">งบคงเหลือวันนี้</span>
              <span class="value text-muted">ไม่สามารถตรวจสอบงบได้ในขณะนี้</span>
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
          <i class="pi pi-arrow-left" aria-hidden="true"></i>
        </button>
        <div>
          <h1 class="page-title">บันทึกมื้อกลางวัน</h1>
          <p class="page-sub">เลือกร้านและเมนูในโรงอาหาร หักงบวันนี้ให้อัตโนมัติ</p>
        </div>
      </div>
      <router-link to="/expenses/add-multi" class="multi-link-pill">
        <i class="pi pi-list-check" aria-hidden="true"></i>
        <span>หลายรายการ</span>
      </router-link>
    </div>

    <!-- Form Container -->
    <div class="form-wrapper">
      <ExpenseForm
        :key="route.fullPath"
        :initial-data="initialData"
        :is-submitting="submitting"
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
  transition: background-color var(--transition-fast), transform var(--duration-instant) var(--ease-out-quart);
}

.back-link-btn:hover {
  background: var(--surface-hover);
}

.back-link-btn:active {
  transform: scale(0.95);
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
  transition: background-color var(--transition-fast), transform var(--duration-instant) var(--ease-out-quart);
}

.multi-link-pill:hover {
  background: rgba(22, 62, 50, 0.14);
}

.multi-link-pill:active {
  transform: scale(0.97);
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
  box-shadow: var(--shadow-sm);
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
  gap: 0.5rem;
  font-size: 0.85rem;
}

.label {
  color: var(--text-muted);
}

.font-bold {
  font-weight: 700;
}

.font-semibold {
  font-weight: 600;
}

.text-main {
  color: var(--text-main);
}

.text-muted {
  color: var(--text-muted);
}

.text-primary {
  color: var(--primary-color);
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
  color: var(--primary-text);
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
  transition: background-color var(--transition-fast), transform var(--duration-instant) var(--ease-out-quart);
}

.action-btn-primary:hover {
  background: var(--primary-color-hover);
}

.action-btn-primary:active {
  transform: scale(0.985);
}

.action-btn-secondary {
  width: 100%;
  background: var(--surface-card);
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
  transition: background-color var(--transition-fast), transform var(--duration-instant) var(--ease-out-quart);
}

.action-btn-secondary:hover {
  background: var(--surface-hover);
}

.action-btn-secondary:active {
  transform: scale(0.985);
}
</style>
