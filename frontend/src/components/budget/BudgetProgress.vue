<script setup lang="ts">
import { computed } from 'vue'
import ProgressBar from 'primevue/progressbar'
import { formatTHB } from '@/utils/currency'

interface Props {
  dailyBudget: number
  spentToday: number
}

const props = defineProps<Props>()

const hasBudget = computed(() => props.dailyBudget > 0)
const remaining = computed(() => Math.max(0, props.dailyBudget - props.spentToday))
const percentage = computed(() => {
  if (!hasBudget.value) return 0
  return Math.min(100, Math.round((props.spentToday / props.dailyBudget) * 100))
})

const isOverBudget = computed(() => hasBudget.value && props.spentToday > props.dailyBudget)

const statusColor = computed(() => {
  if (!hasBudget.value) return '#858E8A'
  if (isOverBudget.value || percentage.value >= 90) return '#C8322B'
  if (percentage.value >= 65) return '#C28424'
  return '#163E32'
})
</script>

<template>
  <div class="budget-progress">
    <div class="budget-header">
      <div class="title-wrap">
        <span class="title">งบประมาณวันนี้</span>
        <span v-if="hasBudget" class="pct-badge tabular-nums" :class="{ 'pct-over': isOverBudget }">
          {{ percentage }}%
        </span>
      </div>
      <span class="spent tabular-nums">
        <strong>{{ formatTHB(spentToday) }}</strong>
        <span v-if="hasBudget"> / {{ formatTHB(dailyBudget) }}</span>
      </span>
    </div>

    <ProgressBar
      :value="percentage"
      :showValue="false"
      class="custom-progress"
      :aria-label="hasBudget ? `ใช้งบประมาณวันนี้ไปแล้ว ${percentage}%` : 'ยังไม่ได้ตั้งงบรายวัน'"
      :style="{ '--progress-color': statusColor }"
      :pt="{
        value: {
          style: {
            width: '100%',
            transform: `translate3d(${percentage - 100}%, 0, 0)`,
          },
        },
      }"
    />

    <div class="budget-footer tabular-nums">
      <span v-if="!hasBudget" class="no-budget">
        <i class="pi pi-info-circle" aria-hidden="true"></i> ยังไม่ได้ตั้งงบรายวัน
      </span>
      <span v-else-if="isOverBudget" class="over-budget">
        <i class="pi pi-exclamation-triangle" aria-hidden="true"></i> เกินงบไป {{ formatTHB(spentToday - dailyBudget) }}
      </span>
      <span v-else class="remaining">
        <i class="pi pi-check-circle" aria-hidden="true"></i> คงเหลือ {{ formatTHB(remaining) }}
      </span>
    </div>
  </div>
</template>

<style scoped>
.budget-progress {
  background: var(--surface-card);
  padding: 1.25rem;
  border-radius: var(--border-radius-lg);
  border: 1px solid var(--surface-border);
  box-shadow: var(--shadow-sm);
}

.budget-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  flex-wrap: wrap;
  gap: 0.5rem;
  margin-bottom: 0.75rem;
}

.title-wrap {
  display: flex;
  align-items: center;
  gap: 0.5rem;
}

.title {
  font-weight: 700;
  color: var(--text-main);
  font-size: 1rem;
}

.pct-badge {
  font-size: 0.72rem;
  font-weight: 700;
  padding: 0.15rem 0.5rem;
  border-radius: var(--border-radius-full);
  background: var(--primary-light);
  color: var(--primary-color);
}

.pct-badge.pct-over {
  background: var(--warning-coral-light);
  color: var(--warning-coral);
}

.spent {
  color: var(--text-muted);
  font-size: 0.9rem;
}

.spent strong {
  color: var(--text-main);
}

.custom-progress {
  height: 0.75rem;
  border-radius: var(--border-radius-full);
  background: var(--surface-hover);
  overflow: hidden;
}

.custom-progress :deep(.p-progressbar-value) {
  background-color: var(--progress-color);
  border-radius: var(--border-radius-full);
  transition: transform 520ms var(--ease-out-expo), background-color 260ms ease;
  will-change: transform;
}

.budget-footer {
  margin-top: 0.65rem;
  font-size: 0.85rem;
  display: flex;
  justify-content: flex-end;
}

.over-budget {
  color: var(--warning-coral);
  font-weight: 600;
  display: inline-flex;
  align-items: center;
  gap: 0.35rem;
}

.remaining {
  color: var(--primary-color);
  font-weight: 600;
  display: inline-flex;
  align-items: center;
  gap: 0.35rem;
}

.no-budget {
  color: var(--text-muted);
  display: inline-flex;
  align-items: center;
  gap: 0.35rem;
}
</style>
