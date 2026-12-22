<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { useMonthlyBudgetStore } from '@/stores/monthlyBudget'
import { useFormat } from '@/composables/useFormat'
import { useAnimatedNumber } from '@/composables/useAnimatedNumber'
import InputNumber from 'primevue/inputnumber'
import InputText from 'primevue/inputtext'
import Button from 'primevue/button'
import { useToast } from 'primevue/usetoast'
import LoadingSpinner from '@/components/common/LoadingSpinner.vue'

const monthlyBudgetStore = useMonthlyBudgetStore()
const { formatTHB } = useFormat()
const toast = useToast()

const THAI_MONTHS = [
  'มกราคม', 'กุมภาพันธ์', 'มีนาคม', 'เมษายน', 'พฤษภาคม', 'มิถุนายน',
  'กรกฎาคม', 'สิงหาคม', 'กันยายน', 'ตุลาคม', 'พฤศจิกายน', 'ธันวาคม'
]

const now = new Date()
const selectedYear = ref(now.getFullYear())
const selectedMonth = ref(now.getMonth() + 1)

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
  return new Date(selectedYear.value, selectedMonth.value, 0).getDate()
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
  selectedMonth.value = m
  selectedYear.value = y
  loadMonthBudget()
}

async function handleSave() {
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
        <div class="header-icon">
          <i class="pi pi-calendar-plus"></i>
        </div>
        <div>
          <h1 class="page-title">งบประมาณรายเดือน</h1>
          <p class="page-sub">วางแผนรายรับและค่าใช้จ่ายคงที่ประจำเดือน</p>
        </div>
      </div>

      <router-link to="/monthly-budget/summary" class="summary-link">
        <i class="pi pi-chart-pie"></i>
        ดูสรุปเดือนนี้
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
      <Button label="ลองใหม่" size="small" outlined @click="loadMonthBudget" />
    </div>

    <LoadingSpinner v-else-if="monthlyBudgetStore.loading" />

    <template v-else>
      <!-- Live Calculation Preview -->
      <div class="preview-card">
        <div class="preview-row">
          <div class="preview-item">
            <span class="p-label">รายรับเดือนนี้</span>
            <strong class="p-val">{{ formatTHB(form.monthly_income || 0) }}</strong>
          </div>
          <div class="preview-item">
            <span class="p-label">ค่าใช้จ่ายคงที่</span>
            <strong class="p-val text-coral">- {{ formatTHB(totalFixed) }}</strong>
          </div>
          <div class="preview-item highlight">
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
      <form class="budget-form" @submit.prevent="handleSave">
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
            <label for="fixed-other-note">หมายเหตุค่าใช้จ่ายอื่นๆ (ถ้ามี)</label>
            <InputText
              id="fixed-other-note"
              v-model="form.fixed_other_note"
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

.summary-link {
  display: inline-flex;
  align-items: center;
  gap: 0.4rem;
  padding: 0.5rem 0.9rem;
  border-radius: var(--border-radius);
  border: 1px solid var(--primary-color);
  color: var(--primary-color);
  text-decoration: none;
  font-size: 0.85rem;
  font-weight: 600;
  background: var(--surface-card);
}

.summary-link:hover {
  background: var(--primary-light);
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
  border: 1px solid rgba(27, 77, 62, 0.2);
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
