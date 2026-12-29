<script setup lang="ts">
import { ref, watch } from 'vue'
import { useBudgetStore } from '@/stores/budget'
import InputNumber from 'primevue/inputnumber'
import Button from 'primevue/button'
import { useToast } from 'primevue/usetoast'

const budgetStore = useBudgetStore()
const toast = useToast()

const dailyBudget = ref<number | null>(budgetStore.summary?.daily_budget ?? 0)
const saving = ref(false)

const PRESETS = [50, 60, 80, 100, 120, 150]

watch(
  () => budgetStore.summary?.daily_budget,
  (val) => {
    if (val !== undefined && val !== null) {
      dailyBudget.value = val
    }
  },
  { immediate: true }
)

async function saveBudget() {
  if (saving.value) return
  if (dailyBudget.value === null || !Number.isFinite(dailyBudget.value) || dailyBudget.value < 0) {
    toast.add({
      severity: 'warn',
      summary: 'ข้อมูลไม่ถูกต้อง',
      detail: 'กรุณาระบุงบประมาณที่มากกว่าหรือเท่ากับ 0 บาท',
      life: 3000
    })
    return
  }

  saving.value = true
  try {
    await budgetStore.updateBudget(dailyBudget.value)
    toast.add({
      severity: 'success',
      summary: 'บันทึกสำเร็จ',
      detail: 'อัปเดตงบประมาณรายวันเรียบร้อยแล้ว',
      life: 3000
    })
  } catch (err: any) {
    toast.add({
      severity: 'error',
      summary: 'ข้อผิดพลาด',
      detail: err?.response?.data?.error?.message || 'ไม่สามารถอัปเดตงบประมาณได้',
      life: 3000
    })
  } finally {
    saving.value = false
  }
}
</script>

<template>
  <div class="budget-settings">
    <div class="settings-header">
      <span class="editorial-eyebrow">ปรับเป้าหมาย</span>
      <h3 class="settings-title">ตั้งค่างบประมาณรายวัน</h3>
      <p class="settings-sub">กำหนดเป้าหมายค่าอาหารและเครื่องดื่มต่อวัน</p>
    </div>

    <div class="presets-section">
      <span class="presets-label">เลือกด่วน</span>
      <div class="presets-row">
        <button
          v-for="amount in PRESETS"
          :key="amount"
          type="button"
          class="preset-chip tabular-nums"
          :class="{ active: dailyBudget === amount }"
          :aria-pressed="dailyBudget === amount"
          @click="dailyBudget = amount"
        >
          ฿{{ amount }}
        </button>
      </div>
    </div>

    <div class="field">
      <label for="daily-budget-input">งบประมาณรายวัน (บาท)</label>
      <InputNumber
        id="daily-budget-input"
        v-model="dailyBudget"
        :min="0"
        :step="10"
        suffix=" บาท"
        fluid
      />
    </div>

    <Button
      label="บันทึกการตั้งค่า"
      icon="pi pi-check"
      :loading="saving"
      class="save-btn"
      @click="saveBudget"
    />
  </div>
</template>

<style scoped>
.budget-settings {
  background: var(--surface-card);
  padding: 1.5rem;
  border-radius: var(--border-radius-lg);
  border: 1px solid var(--surface-border);
  box-shadow: var(--shadow-sm);
  display: flex;
  flex-direction: column;
  gap: 1.25rem;
}

.settings-header {
  display: flex;
  flex-direction: column;
  gap: 0.15rem;
}

.settings-title {
  margin: 0;
  font-size: 1.05rem;
  font-weight: 700;
  color: var(--text-main);
}

.settings-sub {
  margin: 0.1rem 0 0;
  font-size: 0.8rem;
  color: var(--text-muted);
}

.presets-section {
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
}

.presets-label {
  font-size: 0.8rem;
  font-weight: 600;
  color: var(--text-muted);
}

.presets-row {
  display: flex;
  flex-wrap: wrap;
  gap: 0.45rem;
}

.preset-chip {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-height: 38px;
  padding: 0.35rem 0.85rem;
  border-radius: var(--border-radius-full);
  border: 1px solid var(--surface-border);
  background: var(--surface-ground);
  color: var(--text-main);
  font-family: inherit;
  font-size: 0.825rem;
  font-weight: 600;
  cursor: pointer;
  transition: background-color var(--transition-fast), border-color var(--transition-fast), color var(--transition-fast), transform var(--duration-instant, 110ms) var(--ease-out-quart);
}

.preset-chip:hover {
  border-color: var(--primary-color);
  background: var(--primary-light);
}

.preset-chip:active {
  transform: scale(0.96);
}

.preset-chip.active {
  background: var(--primary-color);
  border-color: var(--primary-color);
  color: #ffffff;
}

@media (hover: none), (pointer: coarse), (max-width: 767px) {
  .preset-chip {
    min-height: 44px;
    padding: 0.5rem 0.95rem;
  }
}

.field {
  display: flex;
  flex-direction: column;
  gap: 0.45rem;
}

.field label {
  font-size: 0.875rem;
  font-weight: 600;
  color: var(--text-main);
}

.save-btn {
  width: 100%;
}
</style>
