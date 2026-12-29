<script setup lang="ts">
import { computed, onMounted } from 'vue'
import { useRestaurantsStore } from '@/stores/restaurants'
import Select from 'primevue/select'

interface Props {
  modelValue: number | null
  disabled?: boolean
  errorMessage?: string
}

const props = withDefaults(defineProps<Props>(), {
  disabled: false,
  errorMessage: undefined,
})

const emit = defineEmits<{
  'update:modelValue': [value: number | null]
  change: [value: number | null]
}>()

const restaurantsStore = useRestaurantsStore()

const selectedRestaurantId = computed<number | null>({
  get: () => props.modelValue,
  set: (value) => {
    const normalized = value ?? null
    emit('update:modelValue', normalized)
    emit('change', normalized)
  },
})

onMounted(() => {
  if (restaurantsStore.restaurants.length === 0) {
    restaurantsStore.fetchRestaurants().catch(() => {})
  }
})
</script>

<template>
  <div class="restaurant-selector">
    <Select
      v-model="selectedRestaurantId"
      :options="restaurantsStore.activeRestaurants"
      optionLabel="name"
      optionValue="id"
      placeholder="เลือกร้านอาหาร"
      :disabled="props.disabled"
      :loading="restaurantsStore.loading"
      :filter="true"
      filterBy="name"
      :showClear="!props.disabled"
      aria-label="เลือกร้านอาหาร"
      class="selector-control"
    />
    <small v-if="props.errorMessage" class="form-error">{{ props.errorMessage }}</small>
  </div>
</template>

<style scoped>
.restaurant-selector {
  width: 100%;
  display: flex;
  flex-direction: column;
  gap: 0.25rem;
}

.selector-control {
  width: 100%;
}
</style>
