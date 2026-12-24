<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { useAnalyticsStore } from '@/stores/analytics'
import { useFormat } from '@/composables/useFormat'
import { getCategoryMeta } from '@/utils/constants'
import ExpenseChart from '@/components/analytics/ExpenseChart.vue'
import CategoryChart from '@/components/analytics/CategoryChart.vue'
import CalendarHeatmap from '@/components/analytics/CalendarHeatmap.vue'
import LoadingSpinner from '@/components/common/LoadingSpinner.vue'
import Button from 'primevue/button'

type RangeKey = '7d' | '30d' | 'month'

const analyticsStore = useAnalyticsStore()
const { formatTHB, formatNumberTH } = useFormat()

const selectedRange = ref<RangeKey>('7d')

const rangeOptions: { key: RangeKey; label: string }[] = [
  { key: '7d', label: '7 วัน' },
  { key: '30d', label: '30 วัน' },
  { key: 'month', label: 'เดือนนี้' },
]

function buildRangeParams(key: RangeKey) {
  const now = new Date()
  if (key === '7d') return { days: 7 }
  if (key === '30d') return { days: 30 }
  return { year: now.getFullYear(), month: now.getMonth() + 1 }
}

async function loadData(key: RangeKey = selectedRange.value) {
  selectedRange.value = key
  try {
    await analyticsStore.fetchAll(buildRangeParams(key))
  } catch {
    // Error is stored in analyticsStore.error
  }
}

onMounted(() => {
  loadData()
})

const rangeLabel = computed(() => {
  if (selectedRange.value === '7d') return '7 วันล่าสุด'
  if (selectedRange.value === '30d') return '30 วันล่าสุด'
  return 'เดือนนี้'
})

const categoryBreakdown = computed(() => {
  const total = analyticsStore.categories.reduce((sum, c) => sum + c.amount, 0)
  return [...analyticsStore.categories]
    .sort((a, b) => b.amount - a.amount)
    .map((c) => {
      const meta = getCategoryMeta(c.category)
      return {
        category: meta.key,
        label: meta.label,
        color: meta.color,
        amount: c.amount,
        percent: total > 0 ? Math.round((c.amount / total) * 100) : 0
      }
    })
})

const averagePerDay = computed(() => {
  const amounts = analyticsStore.trend?.amounts || []
  if (amounts.length === 0) return 0
  const total = amounts.reduce((sum, v) => sum + v, 0)
  return Math.round(total / amounts.length)
})

const momChangeText = computed(() => {
  const pct = analyticsStore.insights?.mom_change_percent
  if (pct === null || pct === undefined) return 'ยังไม่มีข้อมูลเดือนก่อน'
  if (pct > 0) return `เพิ่มขึ้น ${pct}% จากเดือนก่อน`
  if (pct < 0) return `ลดลง ${Math.abs(pct)}% จากเดือนก่อน`
  return 'เท่ากับเดือนก่อน'
})

const momChangeClass = computed(() => {
  const pct = analyticsStore.insights?.mom_change_percent
  if (pct === null || pct === undefined || pct === 0) return 'neutral'
  return pct > 0 ? 'up' : 'down'
})
</script>

<template>
  <div class="analytics-page">
    <div class="page-header">
      <div class="header-title-wrap">
        <div class="header-icon">
          <i class="pi pi-chart-bar"></i>
        </div>
        <div>
          <h1 class="page-title">วิเคราะห์รายจ่าย</h1>
          <p class="page-sub">ภาพรวมพฤติกรรมการใช้จ่ายค่าอาหารและเครื่องดื่ม</p>
        </div>
      </div>

      <div class="header-controls">
        <div class="range-pills" role="tablist" aria-label="ช่วงเวลาวิเคราะห์">
          <button
            v-for="opt in rangeOptions"
            :key="opt.key"
            type="button"
            class="range-pill"
            :class="{ active: selectedRange === opt.key }"
            @click="loadData(opt.key)"
          >
            {{ opt.label }}
          </button>
        </div>
        <Button
          label="รีเฟรช"
          icon="pi pi-refresh"
          size="small"
          outlined
          :loading="analyticsStore.loading"
          @click="loadData()"
        />
      </div>
    </div>

    <!-- Error State -->
    <div v-if="analyticsStore.error" class="error-banner">
      <i class="pi pi-exclamation-triangle"></i>
      <div class="error-text">
        <strong>ไม่สามารถโหลดข้อมูลวิเคราะห์ได้</strong>
        <span>{{ analyticsStore.error }}</span>
      </div>
      <Button label="ลองใหม่" icon="pi pi-refresh" size="small" outlined @click="loadData()" />
    </div>

    <!-- Loading State -->
    <LoadingSpinner v-else-if="analyticsStore.loading && !analyticsStore.summary" />

    <!-- Main Content -->
    <template v-else>
      <!-- KPI Cards -->
      <section class="kpi-grid stagger-enter" style="--stagger: 0" aria-label="สรุปยอดใช้จ่าย">
        <div class="kpi-card">
          <span class="kpi-label">ใช้จ่ายวันนี้</span>
          <strong class="kpi-value primary tabular-nums">
            {{ formatTHB(analyticsStore.summary?.spent_today ?? 0) }}
          </strong>
          <span class="kpi-hint">ยอดรวมเฉพาะวันนี้ (เวลาไทย)</span>
        </div>

        <div class="kpi-card">
          <span class="kpi-label">ใช้จ่ายเดือนนี้</span>
          <strong class="kpi-value tabular-nums">
            {{ formatTHB(analyticsStore.summary?.spent_month ?? 0) }}
          </strong>
          <span class="kpi-hint" :class="['mom-pill', momChangeClass]">{{ momChangeText }}</span>
        </div>

        <div class="kpi-card">
          <span class="kpi-label">เฉลี่ยต่อวัน ({{ rangeLabel }})</span>
          <strong class="kpi-value accent tabular-nums">
            {{ formatTHB(averagePerDay) }}
          </strong>
          <span class="kpi-hint">ทั้งหมด {{ formatNumberTH(analyticsStore.summary?.total_expenses ?? 0) }} รายการ</span>
        </div>
      </section>

      <!-- Charts Grid -->
      <section class="charts-grid stagger-enter" style="--stagger: 1">
        <div class="panel-card">
          <div class="panel-header">
            <div>
              <h2 class="panel-title">แนวโน้ม {{ rangeLabel }}</h2>
              <p class="panel-sub">ยอดใช้จ่ายรายวันในช่วงเวลาที่เลือก</p>
            </div>
          </div>
          <ExpenseChart
            :labels="analyticsStore.trend?.dates ?? []"
            :data="analyticsStore.trend?.amounts ?? []"
          />
        </div>

        <div class="panel-card">
          <div class="panel-header">
            <div>
              <h2 class="panel-title">สัดส่วนตามหมวดหมู่</h2>
              <p class="panel-sub">จำแนกตามประเภทในช่วง {{ rangeLabel }}</p>
            </div>
          </div>
          <CategoryChart :data="analyticsStore.categories" />

          <div v-if="categoryBreakdown.length > 0" class="category-list">
            <div v-for="item in categoryBreakdown" :key="item.category" class="category-row">
              <div class="cat-left">
                <span class="cat-dot" :style="{ backgroundColor: item.color }"></span>
                <span class="cat-name">{{ item.label }}</span>
              </div>
              <div class="cat-right">
                <span class="cat-pct tabular-nums">{{ item.percent }}%</span>
                <strong class="cat-amt tabular-nums">{{ formatTHB(item.amount) }}</strong>
              </div>
            </div>
          </div>
        </div>
      </section>

      <!-- Insights: Top Menus & Top Restaurants -->
      <section
        v-if="analyticsStore.insights && (analyticsStore.insights.top_menus.length > 0 || analyticsStore.insights.top_restaurants.length > 0)"
        class="charts-grid stagger-enter"
        style="--stagger: 2"
      >
        <div class="panel-card">
          <div class="panel-header">
            <div>
              <h2 class="panel-title">เมนูยอดนิยม ({{ rangeLabel }})</h2>
              <p class="panel-sub">เรียงตามจำนวนครั้งที่กินบ่อยที่สุด</p>
            </div>
          </div>
          <div v-if="analyticsStore.insights.top_menus.length === 0" class="empty-inline">
            ยังไม่มีข้อมูลในช่วงเวลานี้
          </div>
          <ul v-else class="rank-list">
            <li v-for="(item, idx) in analyticsStore.insights.top_menus" :key="`${item.restaurant}-${item.name}`" class="rank-row">
              <span class="rank-badge">{{ idx + 1 }}</span>
              <div class="rank-info">
                <span class="rank-title">{{ item.name }}</span>
                <span class="rank-sub">{{ item.restaurant }} · {{ item.count }} ครั้ง</span>
              </div>
              <strong class="rank-amount tabular-nums">{{ formatTHB(item.total) }}</strong>
            </li>
          </ul>
        </div>

        <div class="panel-card">
          <div class="panel-header">
            <div>
              <h2 class="panel-title">ร้านที่จ่ายสูงสุด ({{ rangeLabel }})</h2>
              <p class="panel-sub">เรียงตามยอดเงินรวมในช่วงเวลาที่เลือก</p>
            </div>
          </div>
          <div v-if="analyticsStore.insights.top_restaurants.length === 0" class="empty-inline">
            ยังไม่มีข้อมูลในช่วงเวลานี้
          </div>
          <ul v-else class="rank-list">
            <li v-for="(shop, idx) in analyticsStore.insights.top_restaurants" :key="shop.id" class="rank-row">
              <span class="rank-badge">{{ idx + 1 }}</span>
              <div class="rank-info">
                <span class="rank-title">{{ shop.name }}</span>
                <span class="rank-sub">{{ shop.count }} รายการ</span>
              </div>
              <strong class="rank-amount tabular-nums">{{ formatTHB(shop.total) }}</strong>
            </li>
          </ul>
        </div>
      </section>

      <!-- Calendar Heatmap -->
      <section class="panel-card stagger-enter" style="--stagger: 3">
        <div class="panel-header">
          <div>
            <h2 class="panel-title">ปฏิทินรายจ่าย 30 วันล่าสุด</h2>
            <p class="panel-sub">ความถี่และระดับการใช้จ่ายในแต่ละวัน</p>
          </div>
        </div>
        <CalendarHeatmap :data="analyticsStore.calendar" />
      </section>
    </template>
  </div>
</template>

<style scoped>
.analytics-page {
  max-width: 1040px;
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

.header-title-wrap {
  display: flex;
  align-items: center;
  gap: 0.75rem;
}

.header-controls {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  flex-wrap: wrap;
}

.range-pills {
  display: inline-flex;
  background: var(--surface-card);
  border: 1px solid var(--surface-border);
  border-radius: var(--border-radius-full);
  padding: 0.2rem;
  gap: 0.15rem;
}

.range-pill {
  border: none;
  background: transparent;
  color: var(--text-muted);
  font-family: inherit;
  font-size: 0.8rem;
  font-weight: 600;
  padding: 0.35rem 0.75rem;
  border-radius: var(--border-radius-full);
  cursor: pointer;
}

.range-pill.active {
  background: var(--primary-color);
  color: #ffffff;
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

.error-text {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 0.15rem;
  font-size: 0.85rem;
}

.kpi-grid {
  display: grid;
  grid-template-columns: repeat(1, minmax(0, 1fr));
  gap: 0.85rem;
}

@media (min-width: 640px) {
  .kpi-grid {
    grid-template-columns: repeat(3, minmax(0, 1fr));
  }
}

.kpi-card {
  background: var(--surface-card);
  border: 1px solid var(--surface-border);
  border-radius: var(--border-radius-lg);
  padding: 1.15rem 1.25rem;
  box-shadow: var(--shadow-sm);
  display: flex;
  flex-direction: column;
  gap: 0.25rem;
}

.kpi-label {
  font-size: 0.8rem;
  font-weight: 600;
  color: var(--text-muted);
}

.kpi-value {
  font-size: 1.5rem;
  font-weight: 800;
  color: var(--text-main);
  line-height: 1.2;
}

.kpi-value.primary {
  color: var(--primary-color);
}

.kpi-value.accent {
  color: var(--mango-dark);
}

.kpi-hint {
  font-size: 0.75rem;
  color: var(--text-light);
}

.mom-pill.up {
  color: var(--warning-coral);
  font-weight: 600;
}

.mom-pill.down {
  color: #2e7d4f;
  font-weight: 600;
}

.charts-grid {
  display: grid;
  grid-template-columns: repeat(1, minmax(0, 1fr));
  gap: 1.25rem;
}

@media (min-width: 900px) {
  .charts-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}

.panel-card {
  background: var(--surface-card);
  border: 1px solid var(--surface-border);
  border-radius: var(--border-radius-lg);
  padding: 1.25rem;
  box-shadow: var(--shadow-sm);
  display: flex;
  flex-direction: column;
  gap: 1rem;
}

.panel-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 0.5rem;
}

.panel-title {
  margin: 0;
  font-size: 1.05rem;
  font-weight: 700;
  color: var(--text-main);
}

.panel-sub {
  margin: 0.15rem 0 0;
  font-size: 0.78rem;
  color: var(--text-muted);
}

.category-list {
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
  border-top: 1px solid var(--surface-border);
  padding-top: 0.85rem;
}

.category-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-size: 0.85rem;
}

.cat-left {
  display: flex;
  align-items: center;
  gap: 0.5rem;
}

.cat-dot {
  width: 10px;
  height: 10px;
  border-radius: 50%;
  flex-shrink: 0;
}

.cat-name {
  color: var(--text-main);
  font-weight: 500;
}

.cat-right {
  display: flex;
  align-items: center;
  gap: 0.75rem;
}

.cat-pct {
  font-size: 0.75rem;
  color: var(--text-muted);
  background: var(--surface-ground);
  padding: 0.1rem 0.45rem;
  border-radius: var(--border-radius-full);
}

.cat-amt {
  color: var(--text-main);
  min-width: 68px;
  text-align: right;
}

.empty-inline {
  padding: 1rem;
  text-align: center;
  color: var(--text-muted);
  font-size: 0.85rem;
}

.rank-list {
  list-style: none;
  margin: 0;
  padding: 0;
  display: flex;
  flex-direction: column;
  gap: 0.55rem;
}

.rank-row {
  display: flex;
  align-items: center;
  gap: 0.7rem;
  padding: 0.6rem 0.75rem;
  border-radius: var(--border-radius-sm);
  background: var(--surface-ground);
}

.rank-badge {
  width: 24px;
  height: 24px;
  border-radius: 50%;
  background: var(--primary-light);
  color: var(--primary-color);
  font-size: 0.75rem;
  font-weight: 800;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

.rank-info {
  flex: 1;
  display: flex;
  flex-direction: column;
  min-width: 0;
}

.rank-title {
  font-size: 0.88rem;
  font-weight: 700;
  color: var(--text-main);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.rank-sub {
  font-size: 0.75rem;
  color: var(--text-muted);
}

.rank-amount {
  font-size: 0.9rem;
  color: var(--primary-color);
  white-space: nowrap;
}
</style>
