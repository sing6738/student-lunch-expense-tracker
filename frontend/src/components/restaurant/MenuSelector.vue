<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { useRestaurantsStore } from '@/stores/restaurants'
import type { Menu } from '@/types/restaurant'
import Select from 'primevue/select'
import { formatTHB } from '@/utils/currency'

interface Props {
  modelValue: number | null
  restaurantId: number | null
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

const selectedMenuId = computed<number | null>({
  get: () => props.modelValue,
  set: (value) => {
    const normalized = value ?? null
    emit('update:modelValue', normalized)
    emit('change', normalized)
  },
})

const menus = ref<Menu[]>([])
const loading = ref(false)
let fetchSeq = 0

watch(
  () => props.restaurantId,
  async (restaurantId) => {
    const seq = ++fetchSeq
    menus.value = []

    if (restaurantId) {
      loading.value = true
      try {
        const list = await restaurantsStore.fetchMenus(restaurantId)
        if (seq !== fetchSeq) return
        menus.value = list
      } catch {
        if (seq !== fetchSeq) return
        menus.value = []
      } finally {
        if (seq === fetchSeq) {
          loading.value = false
        }
      }
    } else {
      loading.value = false
    }

    if (props.modelValue && !menus.value.find(m => m.id === props.modelValue)) {
      emit('update:modelValue', null)
      emit('change', null)
    }
  },
  { immediate: true }
)
</script>

<template>
  <div class="menu-selector">
    <Select
      v-model="selectedMenuId"
      :options="menus"
      optionLabel="name"
      optionValue="id"
      :optionDisabled="menu => !menu.is_active"
      :placeholder="props.restaurantId ? 'เลือกเมนูอาหาร' : 'กรุณาเลือกร้านอาหารก่อน'"
      :disabled="props.disabled || loading || !props.restaurantId"
      :filter="true"
      filterBy="name"
      :showClear="!props.disabled"
      :loading="loading"
      aria-label="เลือกเมนูอาหาร"
      class="selector-control"
    >
      <template #option="{ option }">
        <div class="menu-option">
          <span class="menu-name">{{ option.name }}</span>
          <span class="menu-price tabular-nums">{{ formatTHB(option.price) }}</span>
        </div>
      </template>
    </Select>
    <small v-if="props.errorMessage" class="form-error">{{ props.errorMessage }}</small>
    <small v-else-if="!props.restaurantId" class="form-hint">กรุณาเลือกร้านอาหารก่อน</small>
  </div>
</template>

<style scoped>
.menu-selector {
  width: 100%;
  display: flex;
  flex-direction: column;
  gap: 0.25rem;
}

.selector-control {
  width: 100%;
}

.menu-option {
  display: flex;
  justify-content: space-between;
  align-items: center;
  width: 100%;
  gap: 0.75rem;
}

.menu-name {
  color: var(--text-main);
  font-weight: 500;
}

.menu-price {
  color: var(--primary-color);
  font-weight: 700;
  flex-shrink: 0;
}
</style>
