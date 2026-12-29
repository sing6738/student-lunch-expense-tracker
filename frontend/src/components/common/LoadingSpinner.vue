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
    <div class="spinner-ring" :style="{ width: size + 'px', height: size + 'px' }">
      <ProgressSpinner
        :style="{ width: size + 'px', height: size + 'px' }"
        strokeWidth="3.5"
        animationDuration="1.4s"
        fill="transparent"
        aria-label="กำลังโหลด"
      />
    </div>
    <p v-if="label" class="loading-label">{{ label }}</p>
  </div>
</template>

<style scoped>
.loading-container {
  --p-progressspinner-color-one: var(--primary-color);
  --p-progressspinner-color-two: #25634F;
  --p-progressspinner-color-three: var(--primary-color);
  --p-progressspinner-color-four: #45826D;

  display: flex;
  flex-direction: column;
  justify-content: center;
  align-items: center;
  gap: 0.85rem;
  padding: 2.25rem 1rem;
  animation: loadingFadeIn 220ms var(--ease-out-quart) both;
}

@keyframes loadingFadeIn {
  from {
    opacity: 0;
    transform: translate3d(0, 4px, 0);
  }
  to {
    opacity: 1;
    transform: translate3d(0, 0, 0);
  }
}

.loading-fullscreen {
  min-height: 45vh;
}

.spinner-ring {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  border-radius: 50%;
}

.spinner-ring :deep(.p-progressspinner-circle) {
  stroke: var(--primary-color);
}

.loading-label {
  margin: 0;
  font-size: 0.875rem;
  color: var(--text-muted);
  font-weight: 500;
  letter-spacing: 0;
}
</style>
