<script setup lang="ts">
import { computed, ref } from 'vue'
import type { AnalyticsCalendar } from '@/types/analytics'
import { formatTHB } from '@/utils/currency'
import { formatDateShortTH, getBangkokTodayStr } from '@/utils/date'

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

function formatUtcIsoDate(d: Date): string {
  const y = d.getUTCFullYear()
  const m = String(d.getUTCMonth() + 1).padStart(2, '0')
  const day = String(d.getUTCDate()).padStart(2, '0')
  return `${y}-${m}-${day}`
}

const calendarCells = computed<DayCell[]>(() => {
  const todayIso = getBangkokTodayStr()
  const [ty, tm, td] = todayIso.split('-').map(Number)
  // Pure UTC calendar math so browser local timezone/DST never shifts dates
  const todayUtc = new Date(Date.UTC(ty, tm - 1, td))
  const startUtc = new Date(todayUtc)
  startUtc.setUTCDate(todayUtc.getUTCDate() - 29)

  const leadingBlanks = startUtc.getUTCDay() // 0 = Sunday
  const cells: DayCell[] = []

  for (let i = 0; i < leadingBlanks; i++) {
    cells.push({
      dateStr: `blank-lead-${i}`,
      dayNum: 0,
      amount: 0,
      level: 0,
      isToday: false,
      isPlaceholder: true
    })
  }

  for (let i = 0; i < 30; i++) {
    const d = new Date(startUtc)
    d.setUTCDate(startUtc.getUTCDate() + i)
    const iso = formatUtcIsoDate(d)
    const amount = amountMap.value.get(iso) || 0
    cells.push({
      dateStr: iso,
      dayNum: d.getUTCDate(),
      amount,
      level: getLevel(amount),
      isToday: iso === todayIso
    })
  }

  const trailingBlanks = (7 - (cells.length % 7)) % 7
  for (let i = 0; i < trailingBlanks; i++) {
    cells.push({
      dateStr: `blank-trail-${i}`,
      dayNum: 0,
      amount: 0,
      level: 0,
      isToday: false,
      isPlaceholder: true
    })
  }

  return cells
})

const calendarWeeks = computed<DayCell[][]>(() => {
  const weeks: DayCell[][] = []
  for (let i = 0; i < calendarCells.value.length; i += 7) {
    weeks.push(calendarCells.value.slice(i, i + 7))
  }
  return weeks
})

const selectedDateStr = ref<string | null>(null)

const activeDisplay = computed(() => {
  if (selectedDateStr.value) {
    const match = calendarCells.value.find(
      (c) => !c.isPlaceholder && c.dateStr === selectedDateStr.value
    )
    if (match) return match
  }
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
      <Transition name="stage-fade" mode="out-in">
        <div v-if="activeDisplay" :key="activeDisplay.dateStr" class="selected-info">
          <span class="selected-date">
            <i class="pi pi-calendar" aria-hidden="true"></i>
            {{ formatDateShortTH(activeDisplay.dateStr) }}
            <span v-if="activeDisplay.isToday" class="today-pill">วันนี้</span>
          </span>
          <span class="selected-amount tabular-nums" :class="{ 'has-spend': activeDisplay.amount > 0 }">
            {{ activeDisplay.amount > 0 ? formatTHB(activeDisplay.amount) : 'ไม่มีรายจ่าย' }}
          </span>
        </div>
      </Transition>
      <div class="summary-meta tabular-nums">
        <span>บันทึก {{ activeDaysCount }}/30 วัน</span>
        <span class="dot" aria-hidden="true">·</span>
        <span>รวม {{ formatTHB(total30Days) }}</span>
      </div>
    </div>

    <!-- 30-Day Heatmap Grid -->
    <div class="calendar-grid" role="grid" aria-label="ปฏิทินรายจ่าย 30 วันล่าสุด">
      <div class="weekday-grid" role="row">
        <div v-for="day in WEEKDAYS_TH" :key="day" class="weekday-header" role="columnheader">
          {{ day }}
        </div>
      </div>

      <div v-for="(week, wIdx) in calendarWeeks" :key="wIdx" class="days-row" role="row">
        <div
          v-for="cell in week"
          :key="cell.dateStr"
          class="grid-cell-wrap"
          role="gridcell"
          :aria-selected="!cell.isPlaceholder && activeDisplay?.dateStr === cell.dateStr"
        >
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
            :aria-pressed="activeDisplay?.dateStr === cell.dateStr"
            :aria-label="`${formatDateShortTH(cell.dateStr)}${cell.isToday ? ' วันนี้' : ''}: ${cell.amount > 0 ? formatTHB(cell.amount) : 'ไม่มีรายจ่าย'}`"
            :title="`${formatDateShortTH(cell.dateStr)}: ${formatTHB(cell.amount)}`"
            @click="selectedDateStr = cell.dateStr"
          >
            <span class="day-num tabular-nums">{{ cell.dayNum }}</span>
            <span v-if="cell.amount > 0" class="day-dot" aria-hidden="true"></span>
          </button>
        </div>
      </div>
    </div>

    <!-- Legend -->
    <div class="heatmap-legend">
      <span class="legend-hint">แตะที่วันเพื่อดูยอดใช้จ่าย</span>
      <div class="legend-scale" aria-hidden="true">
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
  min-height: 44px;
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
  background: var(--mango-light);
  color: var(--mango-dark);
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

.calendar-grid {
  display: flex;
  flex-direction: column;
  gap: 0.35rem;
}

.weekday-grid,
.days-row {
  display: grid;
  grid-template-columns: repeat(7, minmax(0, 1fr));
  gap: 0.35rem;
}

.grid-cell-wrap {
  display: flex;
  min-width: 0;
}

.weekday-header {
  text-align: center;
  font-size: 0.72rem;
  font-weight: 600;
  color: var(--text-muted);
  padding-bottom: 0.15rem;
}

.day-cell {
  width: 100%;
  aspect-ratio: 1 / 1;
  min-height: 32px;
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
  transition: transform var(--duration-instant, 110ms) var(--ease-out-quart), border-color var(--transition-fast);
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

.day-cell:not(.placeholder):active {
  transform: scale(0.95);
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
  background: #E7F0EC;
  color: #1E4638;
  border-color: #D2E2DB;
}

.level-2 {
  background: #BDD6CB;
  color: #14362B;
  border-color: #A4C5B7;
}

.level-3 {
  background: #4E856E;
  color: #FFFFFF;
  border-color: #3F705C;
}

.level-4 {
  background: var(--primary-color);
  color: #FFFFFF;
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
