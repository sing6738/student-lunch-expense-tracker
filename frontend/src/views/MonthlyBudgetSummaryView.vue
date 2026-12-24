<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { useMonthlyBudgetStore } from '@/stores/monthlyBudget'
import { useFormat } from '@/composables/useFormat'
import { useAnimatedNumber } from '@/composables/useAnimatedNumber'
import LoadingSpinner from '@/components/common/LoadingSpinner.vue'
import EmptyState from '@/components/common/EmptyState.vue'
import ProgressBar from 'primevue/progressbar'
import Button from 'primevue/button'

const router = useRouter()
const monthlyBudgetStore = useMonthlyBudgetStore()
const { formatTHB } = useFormat()

const THAI_MONTHS = [
  'มกราคม', 'กุมภาพันธ์', 'มีนาคม', 'เมษายน', 'พฤษภาคม', 'มิถุนายน',
  'กรกฎาคม', 'สิงหาคม', 'กันยายน', 'ตุลาคม', 'พฤศจิกายน', 'ธันวาคม'
]

const now = new Date()
const selectedYear = ref(now.getFullYear())
const selectedMonth = ref(now.getMonth() + 1)

const currentMonthLabel = computed(() => {
  return `${THAI_MONTHS[selectedMonth.value - 1]} ${selectedYear.value + 543}`
})

const summary = computed(() => monthlyBudgetStore.summary)
const animatedRemainingBalance = useAnimatedNumber(
  () => summary.value?.remaining_balance ?? 0,
  { duration: 420 }
)

const variableUsedPercent = computed(() => {
  if (!summary.value || summary.value.remaining_for_variable <= 0) return 0
  return Math.min(
    100,
    Math.round((summary.value.total_spent_variable / summary.value.remaining_for_variable) * 100)
  )
})

const isOver = computed(() => (summary.value?.remaining_balance ?? 0) < 0)

const progressColor = computed(() => {
  if (isOver.value || variableUsedPercent.value >= 90) return '#C8322B'
  if (variableUsedPercent.value >= 70) return '#C28424'
  return '#163E32'
})

async function loadSummary() {
  try {
    await monthlyBudgetStore.fetchSummary(selectedYear.value, selectedMonth.value)
  } catch {
    // Error handled in store
  }
}

function changeMonth(delta: number) {
  let m = selectedMonth.value + delta
  let y = selectedYear.value
  if (m > 12) {
    m = 1
    y += 1
  } else if (m < 1) {
    m = 12
    y -= 1
  }
  selectedMonth.value = m
  selectedYear.value = y
  loadSummary()
}

onMounted(() => {
  loadSummary()
})
</script>

<template>
  <div class="summary-page">
    <div class="page-header">
      <div class="header-left">
        <div class="header-icon">
          <i class="pi pi-chart-pie"></i>
        </div>
        <div>
          <h1 class="page-title">สรุปงบประมาณรายเดือน</h1>
          <p class="page-sub">เปรียบเทียบงบกินอยู่ที่ตั้งไว้กับยอดใช้จ่ายจริง</p>
        </div>
      </div>

      <router-link to="/monthly-budget" class="edit-link">
        <i class="pi pi-pencil"></i>
        แก้ไขงบเดือนนี้
      </router-link>
    </div>

    <!-- Month Switcher -->
    <div class="month-switcher">
      <button type="button" class="nav-arrow" aria-label="เดือนก่อนหน้า" @click="changeMonth(-1)">
        <i class="pi pi-chevron-left"></i>
      </button>
      <span class="month-label">{{ currentMonthLabel }}</span>
      <button type="button" class="nav-arrow" aria-label="เดือนถัดไป" @click="changeMonth(1)">
        <i class="pi pi-chevron-right"></i>
      </button>
    </div>

    <div v-if="monthlyBudgetStore.error" class="error-banner">
      <i class="pi pi-exclamation-triangle"></i>
      <span class="flex-1">{{ monthlyBudgetStore.error }}</span>
      <Button label="ลองใหม่" size="small" outlined @click="loadSummary" />
    </div>

    <LoadingSpinner v-else-if="monthlyBudgetStore.loading" />

    <!-- Not configured empty state -->
    <div v-else-if="!summary" class="empty-card">
      <EmptyState
        icon="pi pi-calendar-times"
        :title="`ยังไม่ได้ตั้งค่างบประมาณเดือน ${currentMonthLabel}`"
        message="กำหนดรายรับและค่าใช้จ่ายคงที่ของเดือนนี้เพื่อดูสรุปยอดคงเหลือแบบเรียลไทม์"
        actionLabel="ตั้งค่างบเดือนนี้"
        actionIcon="pi pi-plus"
        :onAction="() => router.push('/monthly-budget')"
      />
    </div>

    <!-- Summary Dashboard -->
    <template v-else>
      <!-- Hero Balance Card -->
      <div class="hero-card stagger-enter" :class="{ 'is-over': isOver }" style="--stagger: 0">
        <span class="hero-label">ยอดเงินคงเหลือสุทธิเดือนนี้</span>
        <strong class="hero-amount tabular-nums">{{ formatTHB(animatedRemainingBalance) }}</strong>
        <p class="hero-sub">
          <template v-if="isOver">
            ใช้จ่ายเกินงบผันแปรไปแล้ว <span class="tabular-nums">{{ formatTHB(Math.abs(summary.remaining_balance)) }}</span>
          </template>
          <template v-else>
            จากงบกินอยู่ผันแปรทั้งหมด <span class="tabular-nums">{{ formatTHB(summary.remaining_for_variable) }}</span>
          </template>
        </p>

        <div class="progress-wrap">
          <div class="progress-meta tabular-nums">
            <span>ใช้จ่ายผันแปรไปแล้ว {{ variableUsedPercent }}%</span>
            <span>{{ formatTHB(summary.total_spent_variable) }} / {{ formatTHB(summary.remaining_for_variable) }}</span>
          </div>
          <ProgressBar
            :value="variableUsedPercent"
            :showValue="false"
            class="summary-progress"
            :style="{ '--progress-color': progressColor }"
            :pt="{
              value: {
                style: {
                  width: '100%',
                  transform: `translate3d(${variableUsedPercent - 100}%, 0, 0)`,
                },
              },
            }"
          />
        </div>
      </div>

      <!-- Breakdown Grid -->
      <div class="breakdown-grid stagger-enter" style="--stagger: 1">
        <div class="b-card">
          <span class="b-label">รายรับทั้งหมด</span>
          <strong class="b-val tabular-nums">{{ formatTHB(summary.total_income) }}</strong>
        </div>
        <div class="b-card">
          <span class="b-label">ค่าใช้จ่ายคงที่</span>
          <strong class="b-val text-coral tabular-nums">- {{ formatTHB(summary.total_fixed) }}</strong>
        </div>
        <div class="b-card">
          <span class="b-label">งบกินอยู่ (ผันแปร)</span>
          <strong class="b-val text-emerald tabular-nums">{{ formatTHB(summary.remaining_for_variable) }}</strong>
        </div>
        <div class="b-card">
          <span class="b-label">ใช้จ่ายจริงเดือนนี้</span>
          <strong class="b-val text-amber tabular-nums">{{ formatTHB(summary.total_spent_variable) }}</strong>
        </div>
      </div>

      <div class="actions-row">
        <router-link to="/analytics" class="action-link">
          <i class="pi pi-chart-bar"></i> ดูกราฟวิเคราะห์รายจ่าย
        </router-link>
        <router-link to="/history" class="action-link">
          <i class="pi pi-history"></i> ดูประวัติรายจ่าย
        </router-link>
      </div>
    </template>
  </div>
</template>

<style scoped>
.summary-page {
  max-width: 780px;
  margin: 0 auto;
  display: flex;
  flex-direction: column;
  gap: 1.25rem;
  padding-bottom: 2rem;
}

.page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  flex-wrap: wrap;
  gap: 0.75rem;
}

.header-left {
  display: flex;
  align-items: center;
  gap: 0.75rem;
}

.header-icon {
  width: 44px;
  height: 44px;
  border-radius: var(--border-radius-sm);
  background: var(--primary-light);
  color: var(--primary-color);
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 1.25rem;
  flex-shrink: 0;
}

.page-title {
  margin: 0;
  font-size: 1.35rem;
  font-weight: 700;
  color: var(--primary-color);
}

.page-sub {
  margin: 0.15rem 0 0;
  font-size: 0.825rem;
  color: var(--text-muted);
}

.edit-link {
  display: inline-flex;
  align-items: center;
  gap: 0.4rem;
  padding: 0.5rem 0.9rem;
  border-radius: var(--border-radius);
  border: 1px solid var(--surface-border);
  background: var(--surface-card);
  color: var(--text-main);
  text-decoration: none;
  font-size: 0.85rem;
  font-weight: 600;
}

.edit-link:hover {
  border-color: var(--primary-color);
  color: var(--primary-color);
}

.month-switcher {
  display: flex;
  align-items: center;
  justify-content: space-between;
  background: var(--surface-card);
  border: 1px solid var(--surface-border);
  border-radius: var(--border-radius);
  padding: 0.5rem 0.75rem;
}

.nav-arrow {
  width: 40px;
  height: 40px;
  border-radius: var(--border-radius-sm);
  border: 1px solid var(--surface-border);
  background: var(--surface-ground);
  color: var(--text-main);
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
}

.nav-arrow:hover {
  background: var(--primary-light);
  border-color: var(--primary-color);
}

.month-label {
  font-size: 1rem;
  font-weight: 700;
  color: var(--text-main);
}

.error-banner {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  padding: 1rem;
  border-radius: var(--border-radius);
  background: var(--warning-coral-light);
  border: 1px solid #fecaca;
  color: var(--warning-coral);
}

.empty-card {
  background: var(--surface-card);
  border: 1px solid var(--surface-border);
  border-radius: var(--border-radius-lg);
}

.hero-card {
  background: var(--surface-card);
  border: 1px solid var(--surface-border);
  border-radius: var(--border-radius-lg);
  padding: 1.5rem;
  box-shadow: var(--shadow-sm);
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
}

.hero-card.is-over {
  border-color: #fecaca;
}

.hero-label {
  font-size: 0.85rem;
  font-weight: 600;
  color: var(--text-muted);
}

.hero-amount {
  font-size: 2rem;
  font-weight: 800;
  color: var(--primary-color);
  line-height: 1.15;
}

.hero-card.is-over .hero-amount {
  color: var(--warning-coral);
}

.hero-sub {
  margin: 0;
  font-size: 0.85rem;
  color: var(--text-muted);
}

.progress-wrap {
  margin-top: 0.75rem;
  display: flex;
  flex-direction: column;
  gap: 0.45rem;
}

.progress-meta {
  display: flex;
  justify-content: space-between;
  font-size: 0.8rem;
  font-weight: 600;
  color: var(--text-main);
}

.summary-progress {
  height: 0.85rem;
  border-radius: var(--border-radius-full);
  background: var(--surface-hover);
  overflow: hidden;
}

.summary-progress :deep(.p-progressbar-value) {
  background-color: var(--progress-color);
  border-radius: var(--border-radius-full);
  transition: transform 520ms var(--ease-out-expo), background-color 260ms ease;
  will-change: transform;
}

.breakdown-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 0.75rem;
}

@media (min-width: 640px) {
  .breakdown-grid {
    grid-template-columns: repeat(4, minmax(0, 1fr));
  }
}

.b-card {
  background: var(--surface-card);
  border: 1px solid var(--surface-border);
  border-radius: var(--border-radius);
  padding: 1rem;
  display: flex;
  flex-direction: column;
  gap: 0.25rem;
}

.b-label {
  font-size: 0.75rem;
  color: var(--text-muted);
}

.b-val {
  font-size: 1.15rem;
  font-weight: 700;
  color: var(--text-main);
}

.text-emerald {
  color: var(--primary-color);
}

.text-coral {
  color: var(--warning-coral);
}

.text-amber {
  color: var(--mango-dark);
}

.actions-row {
  display: flex;
  flex-wrap: wrap;
  gap: 0.75rem;
}

.action-link {
  flex: 1;
  min-width: 180px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 0.45rem;
  padding: 0.7rem 1rem;
  background: var(--surface-card);
  border: 1px solid var(--surface-border);
  border-radius: var(--border-radius);
  color: var(--text-main);
  text-decoration: none;
  font-size: 0.875rem;
  font-weight: 600;
}

.action-link:hover {
  border-color: var(--primary-color);
  color: var(--primary-color);
  background: var(--primary-light);
}
</style>
