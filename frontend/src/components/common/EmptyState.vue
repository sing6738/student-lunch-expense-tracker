<script setup lang="ts">
interface Props {
  icon?: string
  title: string
  message?: string
  actionLabel?: string
  actionIcon?: string
  onAction?: () => void
}

withDefaults(defineProps<Props>(), {
  icon: 'pi pi-inbox',
})
</script>

<template>
  <div class="empty-state">
    <div class="empty-icon-wrap" aria-hidden="true">
      <i :class="['empty-icon', icon]" />
    </div>
    <h3 class="empty-title">{{ title }}</h3>
    <p v-if="message" class="empty-message">{{ message }}</p>
    <button
      v-if="actionLabel && onAction"
      type="button"
      class="p-button p-button-outlined empty-action"
      @click="onAction"
    >
      <i v-if="actionIcon" :class="actionIcon" aria-hidden="true" />
      <span>{{ actionLabel }}</span>
    </button>
    <slot />
  </div>
</template>

<style scoped>
.empty-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 2.75rem 1.5rem;
  text-align: center;
  color: var(--text-muted);
  animation: emptyFadeUp 280ms var(--ease-out-expo) both;
}

@keyframes emptyFadeUp {
  from {
    opacity: 0;
    transform: translate3d(0, 6px, 0);
  }
  to {
    opacity: 1;
    transform: translate3d(0, 0, 0);
  }
}

.empty-icon-wrap {
  width: 64px;
  height: 64px;
  border-radius: 50%;
  background: var(--primary-light);
  border: 1px solid rgba(22, 62, 50, 0.12);
  box-shadow: 0 0 0 6px var(--surface-subtle);
  color: var(--primary-color);
  display: flex;
  align-items: center;
  justify-content: center;
  margin-bottom: 1.25rem;
}

.empty-icon {
  font-size: 1.65rem;
}

.empty-title {
  margin: 0 0 0.4rem;
  color: var(--text-main);
  font-size: 1.05rem;
  font-weight: 700;
  letter-spacing: 0;
}

.empty-message {
  margin: 0 0 1.35rem;
  font-size: 0.875rem;
  color: var(--text-muted);
  max-width: 340px;
  line-height: 1.55;
}

.empty-action {
  min-height: 44px;
  padding: 0.55rem 1.2rem;
  display: inline-flex;
  align-items: center;
  gap: 0.45rem;
}
</style>
