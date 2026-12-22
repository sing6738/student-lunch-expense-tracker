<script setup lang="ts">
interface Props {
  size?: number
}

withDefaults(defineProps<Props>(), {
  size: 24,
})
</script>

<template>
  <svg
    :width="size"
    :height="size"
    viewBox="0 0 24 24"
    fill="none"
    stroke="currentColor"
    stroke-width="1.85"
    stroke-linecap="round"
    stroke-linejoin="round"
    aria-hidden="true"
  >
    <path d="M4 11h16a8 8 0 0 1-16 0Z" />
    <path d="M8.5 19.5h7" />
    <path d="M9.5 7.5c0-1.2.8-1.8.8-3" />
    <path d="M14 7.5c0-1.2.8-1.8.8-3" />
  </svg>
</template>
