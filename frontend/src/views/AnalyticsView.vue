<script setup lang="ts">
import { computed, onMounted } from 'vue'
import { useAnalyticsStore } from '@/stores/analytics'
import { useFormat } from '@/composables/useFormat'
import { EXPENSE_CATEGORIES, CATEGORY_COLORS } from '@/utils/constants'
import ExpenseChart from '@/components/analytics/ExpenseChart.vue'
import CategoryChart from '@/components/analytics/CategoryChart.vue'
import CalendarHeatmap from '@/components/analytics/CalendarHeatmap.vue'
import LoadingSpinner from '@/components/common/LoadingSpinner.vue'
import Button from 'primevue/button'

const analyticsStore = useAnalyticsStore()
const { formatTHB, formatNumberTH } = useFormat()

async function loadData() {
  try {
    await analyticsStore.fetchAll()
  } catch {
    // Error is stored in analyticsStore.error
  }
}

onMounted(() => {
  loadData()
})

const categoryBreakdown = computed(() => {
  const total = analyticsStore.categories.reduce((sum, c) => sum + c.amount, 0)
  return [...analyticsStore.categories]
    .sort((a, b) => b.amount - a.amount)
    .map((c) => {
      const meta = EXPENSE_CATEGORIES.find((item) => item.value === c.category)
      return {
        category: c.category,
        label: meta ? meta.label : 'อื่นๆ',
        color: CATEGORY_COLORS[c.category] || CATEGORY_COLORS['other'],
        amount: c.amount,
        percent: total > 0 ? Math.round((c.amount / total) * 100) : 0
      }
    })
})

const averagePerDay7d = computed(() => {
  const amounts = analyticsStore.trend?.amounts || []
  if (amounts.length === 0) return 0
  const total = amounts.reduce((sum, v) => sum + v, 0)
  return Math.round(total / amounts.length)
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
      <Button
        label="รีเฟรช"
        icon="pi pi-refresh"
        size="small"
        outlined
        :loading="analyticsStore.loading"
        @click="loadData"
      />
    </div>

    <!-- Error State -->
    <div v-if="analyticsStore.error" class="error-banner">
      <i class="pi pi-exclamation-triangle"></i>
      <div class="error-text">
        <strong>ไม่สามารถโหลดข้อมูลวิเคราะห์ได้</strong>
        <span>{{ analyticsStore.error }}</span>
      </div>
      <Button label="ลองใหม่" icon="pi pi-refresh" size="small" outlined @click="loadData" />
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
          <span class="kpi-hint">ยอดรวมเฉพาะวันนี้</span>
        </div>

        <div class="kpi-card">
          <span class="kpi-label">ใช้จ่ายเดือนนี้</span>
          <strong class="kpi-value tabular-nums">
            {{ formatTHB(analyticsStore.summary?.spent_month ?? 0) }}
          </strong>
          <span class="kpi-hint">ตั้งแต่ต้นเดือนจนถึงวันนี้</span>
        </div>

        <div class="kpi-card">
          <span class="kpi-label">เฉลี่ย 7 วันล่าสุด</span>
          <strong class="kpi-value accent tabular-nums">
            {{ formatTHB(averagePerDay7d) }}
          </strong>
          <span class="kpi-hint">ทั้งหมด {{ formatNumberTH(analyticsStore.summary?.total_expenses ?? 0) }} รายการ</span>
        </div>
      </section>

      <!-- Charts Grid -->
      <section class="charts-grid stagger-enter" style="--stagger: 1">
        <div class="panel-card">
          <div class="panel-header">
            <div>
              <h2 class="panel-title">แนวโน้ม 7 วันล่าสุด</h2>
              <p class="panel-sub">ยอดใช้จ่ายรายวันย้อนหลัง 7 วัน</p>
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
              <p class="panel-sub">จำแนกตามประเภทอาหารในเดือนนี้</p>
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

      <!-- 30-Day Calendar Heatmap -->
      <section class="panel-card stagger-enter" style="--stagger: 2">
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
</style>
