<script setup lang="ts">
import { ref, computed, onMounted, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useMonthlyBudgetStore } from '@/stores/monthlyBudget'
import { useFormat } from '@/composables/useFormat'
import { useAnimatedNumber } from '@/composables/useAnimatedNumber'
import { getBangkokYearMonth } from '@/utils/date'
import InputNumber from 'primevue/inputnumber'
import InputText from 'primevue/inputtext'
import Button from 'primevue/button'
import { useToast } from 'primevue/usetoast'
import LoadingSpinner from '@/components/common/LoadingSpinner.vue'

const route = useRoute()
const router = useRouter()
const monthlyBudgetStore = useMonthlyBudgetStore()
const { formatTHB } = useFormat()
const toast = useToast()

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

const form = ref({
  monthly_income: 0,
  fixed_rent: 0,
  fixed_water: 0,
  fixed_electric: 0,
  fixed_internet: 0,
  fixed_phone: 0,
  fixed_other: 0,
  fixed_other_note: ''
})

const saving = ref(false)

const currentMonthLabel = computed(() => {
  return `${THAI_MONTHS[selectedMonth.value - 1]} ${selectedYear.value + 543}`
})

const daysInSelectedMonth = computed(() => {
  return new Date(Date.UTC(selectedYear.value, selectedMonth.value, 0)).getUTCDate()
})

const totalFixed = computed(() => {
  return (
    (form.value.fixed_rent || 0) +
    (form.value.fixed_water || 0) +
    (form.value.fixed_electric || 0) +
    (form.value.fixed_internet || 0) +
    (form.value.fixed_phone || 0) +
    (form.value.fixed_other || 0)
  )
})

const remainingForVariable = computed(() => {
  return (form.value.monthly_income || 0) - totalFixed.value
})
const animatedRemainingForVariable = useAnimatedNumber(remainingForVariable, { duration: 360 })

const suggestedDaily = computed(() => {
  if (remainingForVariable.value <= 0) return 0
  return Math.floor(remainingForVariable.value / daysInSelectedMonth.value)
})
const animatedSuggestedDaily = useAnimatedNumber(suggestedDaily, { duration: 360 })

async function loadMonthBudget() {
  try {
    const data = await monthlyBudgetStore.fetchMonthlyBudget(selectedYear.value, selectedMonth.value)
    if (data) {
      form.value = {
        monthly_income: data.monthly_income || 0,
        fixed_rent: data.fixed_rent || 0,
        fixed_water: data.fixed_water || 0,
        fixed_electric: data.fixed_electric || 0,
        fixed_internet: data.fixed_internet || 0,
        fixed_phone: data.fixed_phone || 0,
        fixed_other: data.fixed_other || 0,
        fixed_other_note: data.fixed_other_note || ''
      }
    } else {
      form.value = {
        monthly_income: 0,
        fixed_rent: 0,
        fixed_water: 0,
        fixed_electric: 0,
        fixed_internet: 0,
        fixed_phone: 0,
        fixed_other: 0,
        fixed_other_note: ''
      }
    }
  } catch {
    // Error stored in monthlyBudgetStore.error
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
  loadMonthBudget()
}

watch(
  () => [route.query.year, route.query.month],
  ([qYear, qMonth]) => {
    const next = parseValidYearMonth(qYear, qMonth)
    if (next.year === selectedYear.value && next.month === selectedMonth.value) return
    selectedYear.value = next.year
    selectedMonth.value = next.month
    loadMonthBudget()
  }
)

async function handleSave() {
  if (saving.value) return
  saving.value = true
  try {
    await monthlyBudgetStore.saveMonthlyBudget({
      year: selectedYear.value,
      month: selectedMonth.value,
      ...form.value
    })
    toast.add({
      severity: 'success',
      summary: 'บันทึกสำเร็จ',
      detail: `บันทึกงบประมาณเดือน ${currentMonthLabel.value} เรียบร้อยแล้ว`,
      life: 3000
    })
  } catch (err: any) {
    toast.add({
      severity: 'error',
      summary: 'ข้อผิดพลาด',
      detail: err?.response?.data?.error?.message || 'ไม่สามารถบันทึกงบประมาณรายเดือนได้',
      life: 3000
    })
  } finally {
    saving.value = false
  }
}

onMounted(() => {
  loadMonthBudget()
})
</script>

<template>
  <div class="monthly-budget-page">
    <div class="page-header">
      <div class="header-left">
        <span class="editorial-eyebrow">วางแผนรายเดือน</span>
        <h1 class="page-title">งบประมาณรายเดือน</h1>
        <p class="page-sub">วางแผนรายรับและค่าใช้จ่ายคงที่ประจำเดือน</p>
      </div>

      <router-link
        :to="{ path: '/monthly-budget/summary', query: { year: selectedYear, month: selectedMonth } }"
        class="summary-link"
      >
        <i class="pi pi-chart-pie" aria-hidden="true"></i>
        ดูสรุปเดือนนี้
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
      <Button label="ลองใหม่" size="small" outlined @click="loadMonthBudget" />
    </div>

    <LoadingSpinner v-else-if="monthlyBudgetStore.loading" />

    <template v-else>
      <!-- Live Calculation Preview -->
      <div class="preview-card stagger-enter" style="--stagger: 0">
        <div class="preview-row">
          <div class="preview-item">
            <span class="p-label">รายรับเดือนนี้</span>
            <strong class="p-val tabular-nums">{{ formatTHB(form.monthly_income || 0) }}</strong>
          </div>
          <div class="preview-item">
            <span class="p-label">ค่าใช้จ่ายคงที่</span>
            <strong class="p-val text-coral tabular-nums">- {{ formatTHB(totalFixed) }}</strong>
          </div>
          <div class="preview-item highlight" :class="{ 'is-deficit': remainingForVariable < 0 }">
            <span class="p-label">งบกินอยู่คงเหลือ</span>
            <strong class="p-val tabular-nums" :class="remainingForVariable < 0 ? 'text-coral' : 'text-emerald'">
              {{ formatTHB(animatedRemainingForVariable) }}
            </strong>
          </div>
        </div>
        <div class="daily-suggestion">
          <i class="pi pi-info-circle" aria-hidden="true"></i>
          <span>
            เฉลี่ยงบกินอยู่ได้ประมาณ <strong class="tabular-nums">{{ formatTHB(animatedSuggestedDaily) }} / วัน</strong>
            ({{ daysInSelectedMonth }} วัน)
          </span>
        </div>
      </div>

      <!-- Form -->
      <form class="budget-form stagger-enter" style="--stagger: 1" @submit.prevent="handleSave">
        <div class="form-section">
          <h2 class="section-title">1. รายรับประจำเดือน</h2>
          <div class="field">
            <label for="monthly-income">รายรับ / เงินค่าขนมทั้งหมด (บาท)</label>
            <InputNumber
              id="monthly-income"
              v-model="form.monthly_income"
              :min="0"
              :step="500"
              suffix=" บาท"
              fluid
            />
          </div>
        </div>

        <div class="form-section">
          <h2 class="section-title">2. ค่าใช้จ่ายคงที่ (Fixed Costs)</h2>
          <div class="fixed-grid">
            <div class="field">
              <label for="fixed-rent">ค่าหอพัก / ค่าเช่า</label>
              <InputNumber id="fixed-rent" v-model="form.fixed_rent" :min="0" suffix=" บาท" fluid />
            </div>
            <div class="field">
              <label for="fixed-electric">ค่าไฟฟ้า</label>
              <InputNumber id="fixed-electric" v-model="form.fixed_electric" :min="0" suffix=" บาท" fluid />
            </div>
            <div class="field">
              <label for="fixed-water">ค่าน้ำประปา</label>
              <InputNumber id="fixed-water" v-model="form.fixed_water" :min="0" suffix=" บาท" fluid />
            </div>
            <div class="field">
              <label for="fixed-internet">ค่าอินเทอร์เน็ต / Wi-Fi</label>
              <InputNumber id="fixed-internet" v-model="form.fixed_internet" :min="0" suffix=" บาท" fluid />
            </div>
            <div class="field">
              <label for="fixed-phone">ค่าโทรศัพท์</label>
              <InputNumber id="fixed-phone" v-model="form.fixed_phone" :min="0" suffix=" บาท" fluid />
            </div>
            <div class="field">
              <label for="fixed-other">ค่าใช้จ่ายคงที่อื่นๆ</label>
              <InputNumber id="fixed-other" v-model="form.fixed_other" :min="0" suffix=" บาท" fluid />
            </div>
          </div>

          <div class="field mt-note">
            <div class="label-row">
              <label for="fixed-other-note">หมายเหตุค่าใช้จ่ายอื่นๆ (ถ้ามี)</label>
              <span class="char-count tabular-nums">{{ (form.fixed_other_note || '').length }}/200</span>
            </div>
            <InputText
              id="fixed-other-note"
              v-model="form.fixed_other_note"
              maxlength="200"
              placeholder="เช่น ค่าเดินทางรายเดือน, ค่าฟิตเนส"
              fluid
            />
          </div>
        </div>

        <Button
          type="submit"
          label="บันทึกงบประมาณรายเดือน"
          icon="pi pi-save"
          :loading="saving"
          class="submit-btn"
        />
      </form>
    </template>
  </div>
</template>

<style scoped>
.monthly-budget-page {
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

.summary-link {
  display: inline-flex;
  align-items: center;
  gap: 0.4rem;
  padding: 0.55rem 0.95rem;
  min-height: 44px;
  border-radius: var(--border-radius);
  border: 1px solid var(--primary-color);
  color: var(--primary-color);
  text-decoration: none;
  font-size: 0.85rem;
  font-weight: 600;
  background: var(--surface-card);
  transition: background-color var(--transition-fast), color var(--transition-fast), transform var(--duration-instant, 110ms) var(--ease-out-quart);
}

.summary-link:hover {
  background: var(--primary-light);
}

.summary-link:active {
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

.preview-card {
  background: var(--surface-card);
  border: 1px solid var(--surface-border);
  border-radius: var(--border-radius-lg);
  padding: 1.25rem;
  box-shadow: var(--shadow-sm);
  display: flex;
  flex-direction: column;
  gap: 0.85rem;
}

.preview-row {
  display: grid;
  grid-template-columns: repeat(1, minmax(0, 1fr));
  gap: 0.75rem;
}

@media (min-width: 640px) {
  .preview-row {
    grid-template-columns: repeat(3, minmax(0, 1fr));
  }
}

.preview-item {
  background: var(--surface-ground);
  padding: 0.85rem 1rem;
  border-radius: var(--border-radius);
  display: flex;
  flex-direction: column;
  gap: 0.2rem;
}

.preview-item.highlight {
  background: var(--primary-light);
  border: 1px solid rgba(22, 62, 50, 0.18);
}

.preview-item.highlight.is-deficit {
  background: var(--warning-coral-light);
  border-color: #fecaca;
}

.p-label {
  font-size: 0.78rem;
  color: var(--text-muted);
}

.p-val {
  font-size: 1.2rem;
  font-weight: 800;
  color: var(--text-main);
}

.text-emerald {
  color: var(--primary-color);
}

.text-coral {
  color: var(--warning-coral);
}

.label-row {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 0.5rem;
}

.char-count {
  font-size: 0.75rem;
  color: var(--text-light);
}

.daily-suggestion {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  font-size: 0.85rem;
  color: var(--mango-dark);
  background: var(--mango-light);
  padding: 0.65rem 0.9rem;
  border-radius: var(--border-radius-sm);
}

.budget-form {
  display: flex;
  flex-direction: column;
  gap: 1.25rem;
}

.form-section {
  background: var(--surface-card);
  border: 1px solid var(--surface-border);
  border-radius: var(--border-radius-lg);
  padding: 1.25rem;
  display: flex;
  flex-direction: column;
  gap: 1rem;
}

.section-title {
  margin: 0;
  font-size: 1rem;
  font-weight: 700;
  color: var(--primary-color);
  border-bottom: 1px solid var(--surface-border);
  padding-bottom: 0.5rem;
}

.fixed-grid {
  display: grid;
  grid-template-columns: repeat(1, minmax(0, 1fr));
  gap: 0.9rem;
}

@media (min-width: 640px) {
  .fixed-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}

.field {
  display: flex;
  flex-direction: column;
  gap: 0.4rem;
}

.field label {
  font-size: 0.85rem;
  font-weight: 600;
  color: var(--text-main);
}

.mt-note {
  margin-top: 0.25rem;
}

.submit-btn {
  width: 100%;
  min-height: 48px;
  font-size: 1rem;
  font-weight: 700;
}
</style>
