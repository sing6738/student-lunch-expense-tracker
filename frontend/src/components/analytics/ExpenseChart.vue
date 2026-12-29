<script setup lang="ts">
import { computed } from 'vue'
import { Line } from 'vue-chartjs'
import {
  Chart as ChartJS,
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  Title,
  Tooltip,
  Legend,
  Filler
} from 'chart.js'
import { formatTHB } from '@/utils/currency'
import { formatDateShortTH } from '@/utils/date'

ChartJS.register(
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  Title,
  Tooltip,
  Legend,
  Filler
)

interface Props {
  labels: string[]
  data: number[]
  rangeLabel?: string
}

const props = defineProps<Props>()

const hasData = computed(() => props.data.length > 0 && props.data.some((v) => v > 0))

const chartData = computed(() => ({
  labels: props.labels.map((d) => formatDateShortTH(d)),
  datasets: [
    {
      label: 'รายจ่าย (บาท)',
      backgroundColor: 'rgba(22, 62, 50, 0.1)',
      borderColor: '#163E32',
      borderWidth: 2.25,
      pointBackgroundColor: '#163E32',
      pointBorderColor: '#ffffff',
      pointBorderWidth: 2,
      pointRadius: 3.5,
      pointHoverRadius: 6,
      fill: true,
      data: props.data,
      tension: 0.32
    }
  ]
}))

const chartOptions = {
  responsive: true,
  maintainAspectRatio: false,
  animation: {
    duration: 520,
    easing: 'easeOutQuart' as const
  },
  interaction: {
    mode: 'index' as const,
    intersect: false
  },
  scales: {
    x: {
      grid: {
        display: false
      },
      ticks: {
        color: '#57605C',
        font: {
          family: "'Plus Jakarta Sans', 'Noto Sans Thai', sans-serif",
          size: 11
        }
      }
    },
    y: {
      beginAtZero: true,
      grid: {
        color: 'rgba(229, 226, 218, 0.85)'
      },
      border: {
        display: false
      },
      ticks: {
        color: '#57605C',
        font: {
          family: "'Plus Jakarta Sans', 'Noto Sans Thai', sans-serif",
          size: 11
        },
        callback: (value: any) => '฿' + value
      }
    }
  },
  plugins: {
    legend: {
      display: false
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
      displayColors: false,
      callbacks: {
        label: (context: any) => `ยอดใช้จ่าย: ${formatTHB(context.raw)}`
      }
    }
  }
}
</script>

<template>
  <div class="chart-wrapper">
    <div v-if="!hasData" class="chart-empty">
      <i class="pi pi-chart-line" aria-hidden="true"></i>
      <p>{{ rangeLabel ? `ยังไม่มีข้อมูลรายจ่าย (${rangeLabel})` : 'ยังไม่มีข้อมูลรายจ่ายในช่วงเวลานี้' }}</p>
    </div>
    <div v-else class="chart-container">
      <Line :data="chartData" :options="chartOptions" />
    </div>
  </div>
</template>

<style scoped>
.chart-wrapper {
  width: 100%;
}

.chart-container {
  position: relative;
  height: 260px;
  width: 100%;
}

@media (min-width: 640px) {
  .chart-container {
    height: 300px;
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
