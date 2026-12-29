<script setup lang="ts">
import { ref, computed, onMounted, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useMonthlyBudgetStore } from '@/stores/monthlyBudget'
import { useFormat } from '@/composables/useFormat'
import { useAnimatedNumber } from '@/composables/useAnimatedNumber'
import { getBangkokYearMonth } from '@/utils/date'
import LoadingSpinner from '@/components/common/LoadingSpinner.vue'
import EmptyState from '@/components/common/EmptyState.vue'
import ProgressBar from 'primevue/progressbar'
import Button from 'primevue/button'

const route = useRoute()
const router = useRouter()
const monthlyBudgetStore = useMonthlyBudgetStore()
const { formatTHB } = useFormat()

const THAI_MONTHS = [
  'มกราคม', 'กุมภาพันธ์', 'มีนาคม', 'เมษายน', 'พฤษภาคม', 'มิถุนายน',
  'กรกฎาคม', 'สิงหาคม', 'กันยายน', 'ตุลาคม', 'พฤศจิกายน', 'ธันวาคม'
]

function parseValidYearMonth(queryYear: unknown, queryMonth: unknown): { year: number; month: number } {
  const yRaw = Array.isArray(queryYear) ? queryYear[0] : queryYear
  const mRaw = Array.isArray(queryMonth) ? queryMonth[0] : queryMonth
  const y = Number(yRaw)
  const m = Number(mRaw)
  if (
    yRaw !== undefined &&
    mRaw !== undefined &&
    Number.isInteger(y) &&
    y >= 1900 &&
    y <= 2100 &&
    Number.isInteger(m) &&
    m >= 1 &&
    m <= 12
  ) {
    return { year: y, month: m }
  }
  return getBangkokYearMonth()
}

const initialYM = parseValidYearMonth(route.query.year, route.query.month)
const selectedYear = ref(initialYM.year)
const selectedMonth = ref(initialYM.month)

const currentMonthLabel = computed(() => {
  return `${THAI_MONTHS[selectedMonth.value - 1]} ${selectedYear.value + 543}`
})

const summary = computed(() => monthlyBudgetStore.summary)
const animatedRemainingBalance = useAnimatedNumber(
  () => summary.value?.remaining_balance ?? 0,
  { duration: 420 }
)
const animatedTotalIncome = useAnimatedNumber(
  () => summary.value?.total_income ?? 0,
  { duration: 400 }
)
const animatedTotalFixed = useAnimatedNumber(
  () => summary.value?.total_fixed ?? 0,
  { duration: 400 }
)
const animatedRemainingForVariable = useAnimatedNumber(
  () => summary.value?.remaining_for_variable ?? 0,
  { duration: 400 }
)
const animatedTotalSpentVariable = useAnimatedNumber(
  () => summary.value?.total_spent_variable ?? 0,
  { duration: 400 }
)

const isFixedDeficit = computed(
  () => !!summary.value && summary.value.total_fixed > summary.value.total_income
)

const fixedDeficitAmount = computed(() =>
  summary.value ? Math.max(0, summary.value.total_fixed - summary.value.total_income) : 0
)

const variableUsedPercent = computed(() => {
  if (!summary.value) return 0
  if (summary.value.remaining_for_variable <= 0) {
    if (
      summary.value.total_spent_variable > 0 ||
      summary.value.total_fixed > summary.value.total_income
    ) {
      return 100
    }
    return 0
  }
  return Math.min(
    100,
    Math.round((summary.value.total_spent_variable / summary.value.remaining_for_variable) * 100)
  )
})

const isOver = computed(
  () => (summary.value?.remaining_balance ?? 0) < 0 || isFixedDeficit.value
)

const displayOverAmount = computed(() => {
  if (!summary.value) return 0
  const netAfterFixed = summary.value.total_income - summary.value.total_fixed
  const computedRemaining = netAfterFixed - summary.value.total_spent_variable
  return Math.abs(Math.min(summary.value.remaining_balance, computedRemaining))
})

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
  if (y < 1900 || y > 2100) return
  selectedMonth.value = m
  selectedYear.value = y
  void router.replace({
    path: route.path,
    query: { ...route.query, year: String(y), month: String(m) }
  })
  loadSummary()
}

watch(
  () => [route.query.year, route.query.month],
  ([qYear, qMonth]) => {
    const next = parseValidYearMonth(qYear, qMonth)
    if (next.year === selectedYear.value && next.month === selectedMonth.value) return
    selectedYear.value = next.year
    selectedMonth.value = next.month
    loadSummary()
  }
)

onMounted(() => {
  loadSummary()
})
</script>

<template>
  <div class="summary-page">
    <div class="page-header">
      <div class="header-left">
        <span class="editorial-eyebrow">สรุปรายเดือน</span>
        <h1 class="page-title">สรุปงบประมาณรายเดือน</h1>
        <p class="page-sub">เปรียบเทียบงบกินอยู่ที่ตั้งไว้กับยอดใช้จ่ายจริง</p>
      </div>

      <router-link
        :to="{ path: '/monthly-budget', query: { year: selectedYear, month: selectedMonth } }"
        class="edit-link"
      >
        <i class="pi pi-pencil" aria-hidden="true"></i>
        แก้ไขงบเดือนนี้
      </router-link>
    </div>

    <!-- Month Switcher -->
    <div class="month-switcher">
      <button type="button" class="nav-arrow" aria-label="เดือนก่อนหน้า" @click="changeMonth(-1)">
        <i class="pi pi-chevron-left" aria-hidden="true"></i>
      </button>
      <span class="month-label">{{ currentMonthLabel }}</span>
      <button type="button" class="nav-arrow" aria-label="เดือนถัดไป" @click="changeMonth(1)">
        <i class="pi pi-chevron-right" aria-hidden="true"></i>
      </button>
    </div>

    <div v-if="monthlyBudgetStore.error" class="error-banner" role="alert">
      <i class="pi pi-exclamation-triangle" aria-hidden="true"></i>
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
        :onAction="() => router.push({ path: '/monthly-budget', query: { year: selectedYear, month: selectedMonth } })"
      />
    </div>

    <!-- Summary Dashboard -->
    <template v-else>
      <!-- Deficit Alert Banner -->
      <div v-if="isFixedDeficit" class="deficit-banner stagger-enter" style="--stagger: 0" role="alert">
        <i class="pi pi-exclamation-triangle" aria-hidden="true"></i>
        <div class="deficit-text">
          <strong class="tabular-nums">ค่าใช้จ่ายคงที่สูงกว่ารายรับ {{ formatTHB(fixedDeficitAmount) }}</strong>
          <span>ไม่มีงบกินอยู่ผันแปรคงเหลือสำหรับเดือนนี้ กรุณาปรับรายรับหรือค่าใช้จ่ายคงที่</span>
        </div>
      </div>

      <!-- Hero Balance Card -->
      <div class="hero-card stagger-enter" :class="{ 'is-over': isOver }" style="--stagger: 1">
        <span class="hero-label">ยอดเงินคงเหลือสุทธิเดือนนี้</span>
        <strong class="hero-amount tabular-nums">{{ formatTHB(animatedRemainingBalance) }}</strong>
        <p class="hero-sub">
          <template v-if="isOver">
            ใช้จ่ายเกินงบไปแล้ว <span class="tabular-nums">{{ formatTHB(displayOverAmount) }}</span>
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
            :aria-label="`ใช้จ่ายผันแปรไปแล้ว ${variableUsedPercent}%`"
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
      <div class="breakdown-grid stagger-enter" style="--stagger: 2">
        <div class="b-card">
          <span class="b-label">รายรับทั้งหมด</span>
          <strong class="b-val tabular-nums">{{ formatTHB(animatedTotalIncome) }}</strong>
        </div>
        <div class="b-card">
          <span class="b-label">ค่าใช้จ่ายคงที่</span>
          <strong class="b-val text-coral tabular-nums">- {{ formatTHB(animatedTotalFixed) }}</strong>
        </div>
        <div class="b-card">
          <span class="b-label">งบกินอยู่ (ผันแปร)</span>
          <strong class="b-val text-emerald tabular-nums">{{ formatTHB(animatedRemainingForVariable) }}</strong>
        </div>
        <div class="b-card">
          <span class="b-label">ใช้จ่ายจริงเดือนนี้</span>
          <strong class="b-val text-amber tabular-nums">{{ formatTHB(animatedTotalSpentVariable) }}</strong>
        </div>
      </div>

      <div class="actions-row stagger-enter" style="--stagger: 3">
        <router-link to="/analytics" class="action-link">
          <i class="pi pi-chart-bar" aria-hidden="true"></i> ดูกราฟวิเคราะห์รายจ่าย
        </router-link>
        <router-link to="/history" class="action-link">
          <i class="pi pi-history" aria-hidden="true"></i> ดูประวัติรายจ่าย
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
  align-items: flex-end;
  flex-wrap: wrap;
  gap: 0.75rem;
}

.header-left {
  display: flex;
  flex-direction: column;
  gap: 0.15rem;
}

.page-title {
  margin: 0;
  font-size: 1.45rem;
  font-weight: 800;
  color: var(--primary-color);
}

.page-sub {
  margin: 0.1rem 0 0;
  font-size: 0.85rem;
  color: var(--text-muted);
}

.edit-link {
  display: inline-flex;
  align-items: center;
  gap: 0.4rem;
  padding: 0.55rem 0.95rem;
  min-height: 44px;
  border-radius: var(--border-radius);
  border: 1px solid var(--surface-border);
  background: var(--surface-card);
  color: var(--text-main);
  text-decoration: none;
  font-size: 0.85rem;
  font-weight: 600;
  transition: background-color var(--transition-fast), border-color var(--transition-fast), color var(--transition-fast), transform var(--duration-instant, 110ms) var(--ease-out-quart);
}

.edit-link:hover {
  border-color: var(--primary-color);
  color: var(--primary-color);
}

.edit-link:active {
  transform: scale(0.985);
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
  width: 44px;
  height: 44px;
  border-radius: var(--border-radius-sm);
  border: 1px solid var(--surface-border);
  background: var(--surface-ground);
  color: var(--text-main);
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  transition: background-color var(--transition-fast), border-color var(--transition-fast), transform var(--duration-instant, 110ms) var(--ease-out-quart);
}

.nav-arrow:hover {
  background: var(--primary-light);
  border-color: var(--primary-color);
}

.nav-arrow:active {
  transform: scale(0.95);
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
  flex-wrap: wrap;
}

.deficit-banner {
  display: flex;
  align-items: flex-start;
  gap: 0.75rem;
  padding: 1rem 1.15rem;
  border-radius: var(--border-radius);
  background: var(--warning-coral-light);
  border: 1px solid #f5c2bf;
  color: var(--warning-coral);
}

.deficit-banner i {
  margin-top: 0.15rem;
  font-size: 1.1rem;
  flex-shrink: 0;
}

.deficit-text {
  display: flex;
  flex-direction: column;
  gap: 0.15rem;
  font-size: 0.875rem;
}

.deficit-text span {
  font-size: 0.8rem;
  color: #8f231e;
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
  border-color: #f5c2bf;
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
  flex-wrap: wrap;
  justify-content: space-between;
  gap: 0.25rem 0.75rem;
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

@media (max-width: 359px) {
  .breakdown-grid {
    grid-template-columns: 1fr;
  }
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
  min-width: 0;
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
  flex: 1 1 180px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 0.45rem;
  padding: 0.7rem 1rem;
  min-height: 44px;
  background: var(--surface-card);
  border: 1px solid var(--surface-border);
  border-radius: var(--border-radius);
  color: var(--text-main);
  text-decoration: none;
  font-size: 0.875rem;
  font-weight: 600;
  transition: background-color var(--transition-fast), border-color var(--transition-fast), color var(--transition-fast), transform var(--duration-instant, 110ms) var(--ease-out-quart);
}

.action-link:hover {
  border-color: var(--primary-color);
  color: var(--primary-color);
  background: var(--primary-light);
}

.action-link:active {
  transform: scale(0.985);
}
</style>
