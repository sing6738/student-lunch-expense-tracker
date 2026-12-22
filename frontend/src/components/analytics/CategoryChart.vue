<script setup lang="ts">
import { computed } from 'vue'
import { Doughnut } from 'vue-chartjs'
import { Chart as ChartJS, ArcElement, Tooltip, Legend } from 'chart.js'
import { EXPENSE_CATEGORIES, CATEGORY_COLORS } from '@/utils/constants'
import { formatTHB } from '@/utils/currency'

ChartJS.register(ArcElement, Tooltip, Legend)

interface CategoryData {
  category: string
  amount: number
}

interface Props {
  data: CategoryData[]
}

const props = defineProps<Props>()

const totalAmount = computed(() => props.data.reduce((sum, item) => sum + item.amount, 0))
const hasData = computed(() => props.data.length > 0 && totalAmount.value > 0)

const chartData = computed(() => {
  const labels = props.data.map((d) => {
    const cat = EXPENSE_CATEGORIES.find((c) => c.value === d.category)
    return cat ? cat.label : 'อื่นๆ'
  })

  const colors = props.data.map((d) => CATEGORY_COLORS[d.category] || CATEGORY_COLORS['other'])

  return {
    labels,
    datasets: [
      {
        backgroundColor: colors,
        borderColor: '#ffffff',
        borderWidth: 2,
        hoverOffset: 6,
        data: props.data.map((d) => d.amount)
      }
    ]
  }
})

const chartOptions = computed(() => ({
  responsive: true,
  maintainAspectRatio: false,
  cutout: '66%',
  animation: {
    duration: 520,
    easing: 'easeOutQuart' as const
  },
  plugins: {
    legend: {
      position: 'bottom' as const,
      labels: {
        usePointStyle: true,
        pointStyle: 'circle',
        padding: 14,
        color: '#181D1B',
        font: {
          family: "'Plus Jakarta Sans', 'Noto Sans Thai', sans-serif",
          size: 12
        }
      }
    },
    tooltip: {
      backgroundColor: '#163E32',
      titleFont: {
        family: "'Plus Jakarta Sans', 'Noto Sans Thai', sans-serif",
        size: 12
      },
      bodyFont: {
        family: "'Plus Jakarta Sans', 'Noto Sans Thai', sans-serif",
        size: 13
      },
      padding: 10,
      cornerRadius: 8,
      callbacks: {
        label: (context: any) => {
          const val = Number(context.raw || 0)
          const pct = totalAmount.value > 0 ? Math.round((val / totalAmount.value) * 100) : 0
          return ` ${context.label}: ${formatTHB(val)} (${pct}%)`
        }
      }
    }
  }
}))
</script>

<template>
  <div class="chart-wrapper">
    <div v-if="!hasData" class="chart-empty">
      <i class="pi pi-chart-pie"></i>
      <p>ยังไม่มีข้อมูลหมวดหมู่รายจ่ายในเดือนนี้</p>
    </div>
    <div v-else class="chart-container">
      <Doughnut :data="chartData" :options="chartOptions" />
    </div>
  </div>
</template>

<style scoped>
.chart-wrapper {
  width: 100%;
}

.chart-container {
  position: relative;
  height: 280px;
  width: 100%;
}

@media (min-width: 640px) {
  .chart-container {
    height: 310px;
  }
}

.chart-empty {
  height: 220px;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 0.5rem;
  color: var(--text-muted);
  background: var(--surface-ground);
  border-radius: var(--border-radius);
  border: 1px dashed var(--surface-border);
  text-align: center;
  padding: 1rem;
}

.chart-empty i {
  font-size: 2rem;
  color: var(--text-light);
}

.chart-empty p {
  margin: 0;
  font-size: 0.875rem;
}
</style>
