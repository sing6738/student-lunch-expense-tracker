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
      <i v-if="actionIcon" :class="actionIcon" />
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
}

.empty-icon-wrap {
  width: 68px;
  height: 68px;
  border-radius: 50%;
  background: var(--primary-light);
  color: var(--primary-color);
  display: flex;
  align-items: center;
  justify-content: center;
  margin-bottom: 1rem;
}

.empty-icon {
  font-size: 1.85rem;
}

.empty-title {
  margin: 0 0 0.4rem;
  color: var(--text-main);
  font-size: 1.075rem;
  font-weight: 600;
}

.empty-message {
  margin: 0 0 1.35rem;
  font-size: 0.875rem;
  color: var(--text-muted);
  max-width: 320px;
  line-height: 1.5;
}

.empty-action {
  padding: 0.55rem 1.15rem;
  display: inline-flex;
  align-items: center;
  gap: 0.45rem;
}
</style>
