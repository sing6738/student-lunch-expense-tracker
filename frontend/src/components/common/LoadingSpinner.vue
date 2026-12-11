<script setup lang="ts">
import ProgressSpinner from 'primevue/progressspinner'

interface Props {
  size?: number
  label?: string
  fullscreen?: boolean
}

withDefaults(defineProps<Props>(), {
  size: 44,
})
</script>

<template>
  <div class="loading-container" :class="{ 'loading-fullscreen': fullscreen }" role="status" aria-live="polite">
    <ProgressSpinner
      :style="{ width: size + 'px', height: size + 'px' }"
      :strokeWidth="4"
      aria-label="กำลังโหลด"
    />
    <p v-if="label" class="loading-label">{{ label }}</p>
  </div>
</template>

<style scoped>
.loading-container {
  display: flex;
  flex-direction: column;
  justify-content: center;
  align-items: center;
  gap: 0.75rem;
  padding: 2rem 1rem;
}

.loading-fullscreen {
  min-height: 45vh;
}

.loading-label {
  margin: 0;
  font-size: 0.875rem;
  color: var(--text-muted);
  font-weight: 500;
}
</style>
