<script setup lang="ts">
import { onMounted } from 'vue'
import { useBudgetStore } from '@/stores/budget'
import { useFormat } from '@/composables/useFormat'
import BudgetProgress from '@/components/budget/BudgetProgress.vue'
import BudgetSettings from '@/components/budget/BudgetSettings.vue'
import LoadingSpinner from '@/components/common/LoadingSpinner.vue'
import Button from 'primevue/button'

const budgetStore = useBudgetStore()
const { formatTHB } = useFormat()

async function loadBudget() {
  try {
    await budgetStore.fetchBudgetSummary()
  } catch {
    // Handled by budgetStore.error
  }
}

onMounted(() => {
  loadBudget()
})
</script>

<template>
  <div class="budget-page">
    <div class="page-header">
      <div class="header-icon">
        <i class="pi pi-wallet"></i>
      </div>
      <div>
        <h1 class="page-title">งบประมาณรายวัน</h1>
        <p class="page-sub">ติดตามและตั้งเป้าหมายค่าอาหารต่อวันของคุณ</p>
      </div>
    </div>

    <div v-if="budgetStore.error" class="error-banner">
      <i class="pi pi-exclamation-triangle"></i>
      <div class="error-text">
        <strong>ไม่สามารถโหลดข้อมูลงบประมาณได้</strong>
        <span>{{ budgetStore.error }}</span>
      </div>
      <Button label="ลองใหม่" icon="pi pi-refresh" size="small" outlined @click="loadBudget" />
    </div>

    <LoadingSpinner v-else-if="budgetStore.loading && !budgetStore.summary" />

    <template v-else>
      <BudgetProgress
        :dailyBudget="budgetStore.summary?.daily_budget ?? 0"
        :spentToday="budgetStore.summary?.spent_today ?? 0"
      />

      <!-- Quick Summary Stats -->
      <div v-if="budgetStore.summary" class="stats-row">
        <div class="stat-pill">
          <span class="stat-label">ตั้งงบไว้</span>
          <strong class="stat-val">{{ formatTHB(budgetStore.summary.daily_budget) }}</strong>
        </div>
        <div class="stat-pill">
          <span class="stat-label">ใช้ไปวันนี้</span>
          <strong class="stat-val">{{ formatTHB(budgetStore.summary.spent_today) }}</strong>
        </div>
        <div class="stat-pill">
          <span class="stat-label">คงเหลือ</span>
          <strong
            class="stat-val"
            :class="budgetStore.summary.is_over_budget ? 'text-coral' : 'text-emerald'"
          >
            {{ formatTHB(budgetStore.summary.remaining_today) }}
          </strong>
        </div>
      </div>

      <BudgetSettings />

      <!-- Related Monthly Budget Links -->
      <div class="related-card">
        <div class="related-info">
          <h3 class="related-title">วางแผนงบประมาณรายเดือน</h3>
          <p class="related-desc">จัดการรายรับและค่าใช้จ่ายคงที่ (ค่าหอ ค่าน้ำ ค่าไฟ ค่าเน็ต) เพื่อคำนวณงบกินอยู่ทั้งเดือน</p>
        </div>
        <div class="related-actions">
          <router-link to="/monthly-budget" class="link-btn primary">
            <i class="pi pi-calendar"></i> ตั้งค่างบรายเดือน
          </router-link>
          <router-link to="/monthly-budget/summary" class="link-btn secondary">
            <i class="pi pi-chart-pie"></i> ดูสรุปเดือนนี้
          </router-link>
        </div>
      </div>
    </template>
  </div>
</template>

<style scoped>
.budget-page {
  max-width: 680px;
  margin: 0 auto;
  display: flex;
  flex-direction: column;
  gap: 1.25rem;
  padding-bottom: 2rem;
}

.page-header {
  display: flex;
  align-items: center;
  gap: 0.75rem;
}

.header-icon {
  width: 44px;
  height: 44px;
  border-radius: var(--border-radius-sm);
  background: var(--mango-light);
  color: var(--mango-dark);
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
  font-size: 0.85rem;
}

.stats-row {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 0.65rem;
}

.stat-pill {
  background: var(--surface-card);
  border: 1px solid var(--surface-border);
  border-radius: var(--border-radius);
  padding: 0.85rem 0.75rem;
  text-align: center;
  display: flex;
  flex-direction: column;
  gap: 0.2rem;
}

.stat-label {
  font-size: 0.75rem;
  color: var(--text-muted);
}

.stat-val {
  font-size: 1.05rem;
  font-weight: 700;
  color: var(--text-main);
}

.text-emerald {
  color: var(--primary-color);
}

.text-coral {
  color: var(--warning-coral);
}

.related-card {
  background: var(--surface-card);
  border: 1px solid var(--surface-border);
  border-radius: var(--border-radius-lg);
  padding: 1.25rem;
  display: flex;
  flex-direction: column;
  gap: 1rem;
}

.related-title {
  margin: 0;
  font-size: 1rem;
  font-weight: 700;
  color: var(--text-main);
}

.related-desc {
  margin: 0.25rem 0 0;
  font-size: 0.825rem;
  color: var(--text-muted);
  line-height: 1.45;
}

.related-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 0.65rem;
}

.link-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 0.45rem;
  padding: 0.6rem 1rem;
  border-radius: var(--border-radius);
  font-size: 0.875rem;
  font-weight: 600;
  text-decoration: none;
  flex: 1;
  min-width: 160px;
  transition: background-color var(--transition-fast), border-color var(--transition-fast), color var(--transition-fast), transform var(--duration-instant, 90ms) var(--ease-out-quart);
}

.link-btn.primary {
  background: var(--primary-light);
  color: var(--primary-color);
  border: 1px solid var(--primary-color);
}

.link-btn.primary:hover {
  background: var(--primary-color);
  color: #ffffff;
}

.link-btn.secondary {
  background: var(--surface-ground);
  color: var(--text-main);
  border: 1px solid var(--surface-border);
}

.link-btn.secondary:hover {
  background: var(--surface-hover);
}
</style>
