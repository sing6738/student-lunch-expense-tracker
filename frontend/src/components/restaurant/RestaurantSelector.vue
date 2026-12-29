<script setup lang="ts">
import { onMounted } from 'vue'
import { useField } from 'vee-validate'
import { useRestaurantsStore } from '@/stores/restaurants'
import Select from 'primevue/select'

interface Props {
  modelValue: number | null
  disabled?: boolean
}

const props = withDefaults(defineProps<Props>(), {
  disabled: false,
})

const emit = defineEmits<{
  'update:modelValue': [value: number | null]
  change: [value: number | null]
}>()

const restaurantsStore = useRestaurantsStore()
const { value: field, errorMessage } = useField<number | null>('restaurant_id')

onMounted(() => {
  if (restaurantsStore.restaurants.length === 0) {
    restaurantsStore.fetchRestaurants().catch(() => {})
  }
})

function handleSelect(restaurantId: number | null): void {
  emit('update:modelValue', restaurantId)
  emit('change', restaurantId)
}

function clearSelection(): void {
  emit('update:modelValue', null)
  emit('change', null)
}
</script>

<template>
  <div class="restaurant-selector">
    <Select
      v-model="field"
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
      @change="handleSelect($event.value)"
      @clear="clearSelection"
    />
    <small v-if="errorMessage" class="form-error">{{ errorMessage }}</small>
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
