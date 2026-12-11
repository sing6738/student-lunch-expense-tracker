<script setup lang="ts">
import { computed, ref } from 'vue'
import type { AnalyticsCalendar } from '@/types/analytics'
import { formatTHB } from '@/utils/currency'
import { formatDateShortTH } from '@/utils/date'

interface Props {
  data: AnalyticsCalendar[]
}

const props = defineProps<Props>()

const WEEKDAYS_TH = ['อา', 'จ', 'อ', 'พ', 'พฤ', 'ศ', 'ส']

interface DayCell {
  dateStr: string
  dayNum: number
  amount: number
  level: 0 | 1 | 2 | 3 | 4
  isToday: boolean
  isPlaceholder?: boolean
}

const amountMap = computed(() => {
  const map = new Map<string, number>()
  for (const item of props.data) {
    map.set(item.date, Number(item.amount || 0))
  }
  return map
})

const maxAmount = computed(() => {
  let max = 0
  for (const val of amountMap.value.values()) {
    if (val > max) max = val
  }
  return max
})

function getLevel(amount: number): 0 | 1 | 2 | 3 | 4 {
  if (amount <= 0) return 0
  const max = maxAmount.value
  if (max <= 0) return 1
  const ratio = amount / max
  if (ratio <= 0.25) return 1
  if (ratio <= 0.5) return 2
  if (ratio <= 0.75) return 3
  return 4
}

const calendarCells = computed<DayCell[]>(() => {
  const today = new Date()
  today.setHours(0, 0, 0, 0)
  const todayIso = formatIsoDate(today)

  // Build 30-day window ending today
  const startDate = new Date(today)
  startDate.setDate(today.getDate() - 29)

  const leadingBlanks = startDate.getDay() // 0 = Sunday
  const cells: DayCell[] = []

  for (let i = 0; i < leadingBlanks; i++) {
    cells.push({
      dateStr: `blank-${i}`,
      dayNum: 0,
      amount: 0,
      level: 0,
      isToday: false,
      isPlaceholder: true
    })
  }

  for (let i = 0; i < 30; i++) {
    const d = new Date(startDate)
    d.setDate(startDate.getDate() + i)
    const iso = formatIsoDate(d)
    const amount = amountMap.value.get(iso) || 0
    cells.push({
      dateStr: iso,
      dayNum: d.getDate(),
      amount,
      level: getLevel(amount),
      isToday: iso === todayIso
    })
  }

  return cells
})

function formatIsoDate(d: Date): string {
  const y = d.getFullYear()
  const m = String(d.getMonth() + 1).padStart(2, '0')
  const day = String(d.getDate()).padStart(2, '0')
  return `${y}-${m}-${day}`
}

const selectedDay = ref<DayCell | null>(null)

const activeDisplay = computed(() => {
  if (selectedDay.value && !selectedDay.value.isPlaceholder) {
    return selectedDay.value
  }
  // Default to today cell
  return calendarCells.value.find((c) => c.isToday) || null
})

const activeDaysCount = computed(() =>
  calendarCells.value.filter((c) => !c.isPlaceholder && c.amount > 0).length
)

const total30Days = computed(() =>
  calendarCells.value.reduce((sum, c) => sum + (c.isPlaceholder ? 0 : c.amount), 0)
)
</script>

<template>
  <div class="heatmap-wrapper">
    <!-- Selected / Today Summary Strip -->
    <div class="heatmap-summary-bar">
      <div v-if="activeDisplay" class="selected-info">
        <span class="selected-date">
          <i class="pi pi-calendar"></i>
          {{ formatDateShortTH(activeDisplay.dateStr) }}
          <span v-if="activeDisplay.isToday" class="today-pill">วันนี้</span>
        </span>
        <span class="selected-amount" :class="{ 'has-spend': activeDisplay.amount > 0 }">
          {{ activeDisplay.amount > 0 ? formatTHB(activeDisplay.amount) : 'ไม่มีรายจ่าย' }}
        </span>
      </div>
      <div class="summary-meta">
        <span>บันทึก {{ activeDaysCount }}/30 วัน</span>
        <span class="dot">•</span>
        <span>รวม {{ formatTHB(total30Days) }}</span>
      </div>
    </div>

    <!-- Weekday Headers -->
    <div class="weekday-grid">
      <div v-for="day in WEEKDAYS_TH" :key="day" class="weekday-header">
        {{ day }}
      </div>
    </div>

    <!-- 30-Day Heatmap Grid -->
    <div class="days-grid" role="grid" aria-label="ปฏิทินรายจ่าย 30 วันล่าสุด">
      <template v-for="cell in calendarCells" :key="cell.dateStr">
        <div v-if="cell.isPlaceholder" class="day-cell placeholder" aria-hidden="true"></div>
        <button
          v-else
          type="button"
          class="day-cell"
          :class="[
            `level-${cell.level}`,
            {
              'is-today': cell.isToday,
              'is-selected': activeDisplay?.dateStr === cell.dateStr
            }
          ]"
          :title="`${formatDateShortTH(cell.dateStr)}: ${formatTHB(cell.amount)}`"
          @click="selectedDay = cell"
        >
          <span class="day-num">{{ cell.dayNum }}</span>
          <span v-if="cell.amount > 0" class="day-dot" aria-hidden="true"></span>
        </button>
      </template>
    </div>

    <!-- Legend -->
    <div class="heatmap-legend">
      <span class="legend-hint">แตะที่วันเพื่อดูยอดใช้จ่าย</span>
      <div class="legend-scale">
        <span>น้อย</span>
        <span class="swatch level-0"></span>
        <span class="swatch level-1"></span>
        <span class="swatch level-2"></span>
        <span class="swatch level-3"></span>
        <span class="swatch level-4"></span>
        <span>มาก</span>
      </div>
    </div>
  </div>
</template>

<style scoped>
.heatmap-wrapper {
  display: flex;
  flex-direction: column;
  gap: 0.75rem;
}

.heatmap-summary-bar {
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  align-items: center;
  gap: 0.5rem;
  padding: 0.65rem 0.85rem;
  background: var(--surface-ground);
  border-radius: var(--border-radius);
  border: 1px solid var(--surface-border);
}

.selected-info {
  display: flex;
  align-items: center;
  gap: 0.6rem;
  flex-wrap: wrap;
}

.selected-date {
  font-size: 0.825rem;
  font-weight: 600;
  color: var(--text-main);
  display: inline-flex;
  align-items: center;
  gap: 0.35rem;
}

.selected-date i {
  color: var(--primary-color);
  font-size: 0.85rem;
}

.today-pill {
  background: var(--primary-light);
  color: var(--primary-color);
  font-size: 0.7rem;
  font-weight: 700;
  padding: 0.1rem 0.45rem;
  border-radius: var(--border-radius-full);
}

.selected-amount {
  font-size: 0.875rem;
  font-weight: 700;
  color: var(--text-muted);
}

.selected-amount.has-spend {
  color: var(--primary-color);
}

.summary-meta {
  display: flex;
  align-items: center;
  gap: 0.4rem;
  font-size: 0.75rem;
  color: var(--text-muted);
}

.weekday-grid,
.days-grid {
  display: grid;
  grid-template-columns: repeat(7, minmax(0, 1fr));
  gap: 0.35rem;
}

.weekday-header {
  text-align: center;
  font-size: 0.72rem;
  font-weight: 600;
  color: var(--text-muted);
  padding-bottom: 0.15rem;
}

.day-cell {
  aspect-ratio: 1 / 1;
  min-height: 36px;
  border-radius: var(--border-radius-sm);
  border: 1px solid var(--surface-border);
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 2px;
  cursor: pointer;
  font-family: inherit;
  font-size: 0.78rem;
  font-weight: 600;
  padding: 0;
  transition: transform 0.12s ease, border-color 0.15s ease;
}

.day-cell.placeholder {
  border: none;
  background: transparent;
  cursor: default;
  pointer-events: none;
}

.day-cell:not(.placeholder):hover {
  transform: translateY(-1px);
  border-color: var(--primary-color);
}

.day-cell.is-today {
  border: 2px solid var(--mango-accent);
}

.day-cell.is-selected {
  outline: 2px solid var(--primary-color);
  outline-offset: 1px;
}

.level-0 {
  background: var(--surface-ground);
  color: var(--text-muted);
}

.level-1 {
  background: #DCFCE7;
  color: #166534;
  border-color: #BBF7D0;
}

.level-2 {
  background: #86EFAC;
  color: #14532D;
  border-color: #4ADE80;
}

.level-3 {
  background: #22C55E;
  color: #ffffff;
  border-color: #16A34A;
}

.level-4 {
  background: var(--primary-color);
  color: #ffffff;
  border-color: var(--primary-color);
}

.day-dot {
  width: 4px;
  height: 4px;
  border-radius: 50%;
  background: currentColor;
  opacity: 0.75;
}

.heatmap-legend {
  display: flex;
  justify-content: space-between;
  align-items: center;
  flex-wrap: wrap;
  gap: 0.5rem;
  font-size: 0.72rem;
  color: var(--text-muted);
  padding-top: 0.25rem;
}

.legend-scale {
  display: flex;
  align-items: center;
  gap: 0.25rem;
}

.swatch {
  width: 12px;
  height: 12px;
  border-radius: 3px;
  display: inline-block;
  border: 1px solid var(--surface-border);
}
</style>
