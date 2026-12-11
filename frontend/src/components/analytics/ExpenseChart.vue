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
}

const props = defineProps<Props>()

const hasData = computed(() => props.data.length > 0 && props.data.some((v) => v > 0))

const chartData = computed(() => ({
  labels: props.labels.map((d) => formatDateShortTH(d)),
  datasets: [
    {
      label: 'รายจ่าย (บาท)',
      backgroundColor: 'rgba(27, 77, 62, 0.12)',
      borderColor: '#1B4D3E',
      borderWidth: 2.5,
      pointBackgroundColor: '#1B4D3E',
      pointBorderColor: '#ffffff',
      pointBorderWidth: 2,
      pointRadius: 4,
      pointHoverRadius: 6,
      fill: true,
      data: props.data,
      tension: 0.35
    }
  ]
}))

const chartOptions = {
  responsive: true,
  maintainAspectRatio: false,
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
        color: '#64748B',
        font: {
          family: 'Prompt, Sarabun, sans-serif',
          size: 11
        }
      }
    },
    y: {
      beginAtZero: true,
      grid: {
        color: 'rgba(234, 230, 223, 0.8)'
      },
      border: {
        display: false
      },
      ticks: {
        color: '#64748B',
        font: {
          family: 'Prompt, Sarabun, sans-serif',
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
      backgroundColor: '#1B4D3E',
      titleFont: {
        family: 'Prompt, Sarabun, sans-serif',
        size: 12
      },
      bodyFont: {
        family: 'Prompt, Sarabun, sans-serif',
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
      <i class="pi pi-chart-line"></i>
      <p>ยังไม่มีข้อมูลรายจ่ายในช่วง 7 วันที่ผ่านมา</p>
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
