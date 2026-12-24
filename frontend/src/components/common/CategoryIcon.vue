<script setup lang="ts">
export type CategoryIconName =
  | 'rice'
  | 'noodle'
  | 'snack'
  | 'drink'
  | 'fruit'
  | 'online'
  | 'other'
  | 'shuffle'
  | 'store'
  | 'check-draw'
  | 'utensils'

interface Props {
  name: CategoryIconName | string
  size?: number
}

withDefaults(defineProps<Props>(), {
  size: 20,
})
</script>

<template>
  <svg
    :width="size"
    :height="size"
    viewBox="0 0 24 24"
    fill="none"
    stroke="currentColor"
    stroke-width="1.75"
    stroke-linecap="round"
    stroke-linejoin="round"
    aria-hidden="true"
    class="category-svg-icon"
  >
    <!-- Rice / Single dish bowl -->
    <template v-if="name === 'rice'">
      <path d="M4 12h16a8 8 0 0 1-16 0Z" />
      <path d="M9 20h6" />
      <path d="M6 12a6 4 0 0 1 12 0" />
      <path d="M10 5v2" />
      <path d="M14 4v3" />
    </template>

    <!-- Noodle bowl with chopsticks -->
    <template v-else-if="name === 'noodle'">
      <path d="M4 13h16a8 8 0 0 1-16 0Z" />
      <path d="M9 21h6" />
      <path d="M7 6l11-2" />
      <path d="M7 9l11-1" />
      <path d="M9 9v4" />
      <path d="M12 8.5v4.5" />
    </template>

    <!-- Snack / Pastry / Sandwich -->
    <template v-else-if="name === 'snack'">
      <path d="M4 15l8-9 8 9H4Z" />
      <path d="M6.5 12h11" />
      <path d="M4 18h16" />
    </template>

    <!-- Drink cup with straw -->
    <template v-else-if="name === 'drink'">
      <path d="M7 9h10l-1.2 11H8.2L7 9Z" />
      <path d="M6 9h12" />
      <path d="M13 9l2-5h2" />
    </template>

    <!-- Fruit -->
    <template v-else-if="name === 'fruit'">
      <path d="M12 7c-3.5 0-6 2.5-6 6.2C6 17.5 8.8 20 12 20s6-2.5 6-6.8C18 9.5 15.5 7 12 7Z" />
      <path d="M12 7V4" />
      <path d="M12 5c1.5-1.5 3.5-1.5 4.5-.5-1 1.5-2.5 2-4.5 1.5" />
    </template>

    <!-- Online Shopping Bag -->
    <template v-else-if="name === 'online'">
      <path d="M6 7h12l1 13H5L6 7Z" />
      <path d="M9 7a3 3 0 0 1 6 0" />
    </template>

    <!-- Shuffle arrows (replaces dice & sparkles) -->
    <template v-else-if="name === 'shuffle'">
      <path d="M16 3h5v5" />
      <path d="M4 20L21 3" />
      <path d="M21 16v5h-5" />
      <path d="M15 15l6 6" />
      <path d="M4 4l5 5" />
    </template>

    <!-- Storefront -->
    <template v-else-if="name === 'store'">
      <path d="M3 9l1.5-5h15L21 9" />
      <path d="M3 9a3 3 0 0 0 6 0 3 3 0 0 0 6 0 3 3 0 0 0 6 0" />
      <path d="M5 12v8h14v-8" />
      <path d="M10 20v-5h4v5" />
    </template>

    <!-- Animated confirmation checkmark -->
    <template v-else-if="name === 'check-draw'">
      <circle cx="12" cy="12" r="9" class="check-circle" />
      <path d="M8.2 12.3l2.6 2.6 5.2-5.4" class="check-mark" />
    </template>

    <!-- Utensils / Other default -->
    <template v-else>
      <path d="M7 4v6a2 2 0 0 0 4 0V4" />
      <path d="M9 4v16" />
      <path d="M16 4a2.5 3.5 0 0 1 0 7v9" />
    </template>
  </svg>
</template>

<style scoped>
.category-svg-icon {
  display: block;
  flex-shrink: 0;
}

.check-circle {
  stroke-dasharray: 57;
  stroke-dashoffset: 57;
  animation: drawStroke 420ms var(--ease-out-expo) forwards;
}

.check-mark {
  stroke-dasharray: 18;
  stroke-dashoffset: 18;
  animation: drawStroke 320ms var(--ease-out-expo) 180ms forwards;
}

@keyframes drawStroke {
  to {
    stroke-dashoffset: 0;
  }
}

@media (prefers-reduced-motion: reduce) {
  .check-circle,
  .check-mark {
    stroke-dashoffset: 0;
    animation: none;
  }
}
</style>
