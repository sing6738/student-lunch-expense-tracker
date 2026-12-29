<script setup lang="ts">
import { ref, computed, watch, onMounted, onUnmounted, nextTick } from 'vue'
import { useRestaurantsStore } from '@/stores/restaurants'
import { useBudgetStore } from '@/stores/budget'
import { EXPENSE_CATEGORIES, inferCategoryFromName, normalizeCategory } from '@/utils/constants'
import { formatDateInput, formatDateShortTH, getBangkokTodayStr } from '@/utils/date'
import { formatTHB } from '@/utils/currency'
import { useAnimatedNumber } from '@/composables/useAnimatedNumber'
import type { Menu, Restaurant } from '@/types/restaurant'
import type { ExpenseCategory } from '@/types/expense'
import CategoryIcon from '@/components/common/CategoryIcon.vue'
import Button from 'primevue/button'
import InputNumber from 'primevue/inputnumber'
import InputText from 'primevue/inputtext'

interface Props {
  initialData?: any
  isEditing?: boolean
  isSubmitting?: boolean
}

const props = withDefaults(defineProps<Props>(), {
  initialData: () => ({}),
  isEditing: false,
  isSubmitting: false,
})

const emit = defineEmits<{
  submit: [data: any]
  cancel: []
}>()

const restaurantsStore = useRestaurantsStore()
const budgetStore = useBudgetStore()

// Unique prefix per form instance for accessible label/control associations
const formUid = `expense-form-${Math.random().toString(36).slice(2, 8)}`

function parsePositiveId(val: unknown): number | null {
  const n = Number(val)
  return Number.isInteger(n) && n > 0 ? n : null
}

function parseInitialAmount(data: any): number {
  const raw = data?.amount ?? data?.price
  if (raw === undefined || raw === null || raw === '') return 0
  const n = Number(raw)
  return Number.isFinite(n) && n >= 0 ? n : 0
}

function resolveInitialCategory(raw?: string | null): ExpenseCategory {
  if (!raw || !raw.trim()) return 'rice'
  return normalizeCategory(raw)
}

// State
const restaurantId = ref<number | null>(parsePositiveId(props.initialData?.restaurant_id))
const menuId = ref<number | null>(parsePositiveId(props.initialData?.menu_id))
const amount = ref<number | null>(parseInitialAmount(props.initialData))
const category = ref<ExpenseCategory>(resolveInitialCategory(props.initialData?.category))
const date = ref<string>(props.initialData?.date ? (formatDateInput(props.initialData.date) || getBangkokTodayStr()) : getBangkokTodayStr())
const note = ref<string>(typeof props.initialData?.note === 'string' ? props.initialData.note.slice(0, 200) : '')
const showExtraDetails = ref<boolean>(Boolean(props.isEditing || props.initialData?.note))

// Search filters & loading states
const restaurantSearch = ref('')
const menuSearch = ref('')
const menus = ref<Menu[]>([])
const loadingMenus = ref(false)
const restaurantsLoadError = ref<string | null>(null)
const retryingInitial = ref(false)

// Async sequence guard so stale menu fetches cannot overwrite newer selections
let menuFetchSeq = 0

// Validation shake state
const formErrors = ref<Record<string, string>>({})
const isShaking = ref(false)
const shakeSeq = ref(0)
let shakeTimer: ReturnType<typeof setTimeout> | null = null

function triggerValidationShake() {
  isShaking.value = false
  shakeSeq.value += 1
  nextTick(() => {
    isShaking.value = true
    if (shakeTimer) clearTimeout(shakeTimer)
    shakeTimer = setTimeout(() => {
      isShaking.value = false
    }, 460)
  })
}

async function loadInitialData() {
  retryingInitial.value = true
  restaurantsLoadError.value = null
  try {
    const results = await Promise.allSettled([
      restaurantsStore.fetchRestaurants(),
      budgetStore.fetchBudgetSummary()
    ])
    if (results[0].status === 'rejected') {
      restaurantsLoadError.value = 'ไม่สามารถเชื่อมต่อรายชื่อร้านค้าได้ กรุณาตรวจสอบสัญญาณเน็ตแล้วลองใหม่'
    }
  } catch {
    restaurantsLoadError.value = 'เกิดข้อผิดพลาดในการโหลดข้อมูลร้านค้า'
  } finally {
    retryingInitial.value = false
  }

  if (restaurantId.value) {
    void loadMenusForRestaurant(restaurantId.value)
  }
}

onMounted(() => {
  void loadInitialData()
})

onUnmounted(() => {
  if (shakeTimer) clearTimeout(shakeTimer)
})

// Keep form state in sync when parent updates initialData asynchronously
watch(
  () => props.initialData,
  (data) => {
    if (!data) return
    const nextRestId = parsePositiveId(data.restaurant_id)
    const prevRestId = restaurantId.value
    restaurantId.value = nextRestId
    menuId.value = parsePositiveId(data.menu_id)
    amount.value = parseInitialAmount(data)
    category.value = resolveInitialCategory(data.category)
    date.value = data.date ? (formatDateInput(data.date) || getBangkokTodayStr()) : getBangkokTodayStr()
    note.value = typeof data.note === 'string' ? data.note.slice(0, 200) : ''
    if (props.isEditing || data.note) {
      showExtraDetails.value = true
    }
    if (nextRestId && (nextRestId !== prevRestId || menus.value.length === 0)) {
      void loadMenusForRestaurant(nextRestId)
    } else if (!nextRestId) {
      menuFetchSeq += 1
      menus.value = []
      loadingMenus.value = false
    }
  },
  { deep: true }
)

const safeAmount = computed(() => {
  const val = Number(amount.value)
  return Number.isFinite(val) && val > 0 ? val : 0
})

watch(amount, (val) => {
  if (val !== null && Number.isFinite(val) && val > 0 && formErrors.value.amount) {
    delete formErrors.value.amount
  }
})

watch(date, (val) => {
  if (val && formErrors.value.date) {
    delete formErrors.value.date
  }
})

// Filtered restaurants
const filteredRestaurants = computed(() => {
  const active = restaurantsStore.activeRestaurants
  if (!restaurantSearch.value.trim()) return active
  const q = restaurantSearch.value.toLowerCase()
  return active.filter(r => r.name.toLowerCase().includes(q))
})

// Filtered menus
const filteredMenus = computed(() => {
  if (!menuSearch.value.trim()) return menus.value
  const q = menuSearch.value.toLowerCase()
  return menus.value.filter(m => m.name.toLowerCase().includes(q))
})

// Selected restaurant & menu object
const selectedRestaurant = computed(() => {
  return restaurantsStore.restaurants.find(r => r.id === restaurantId.value) || null
})

const selectedMenu = computed(() => {
  return menus.value.find(m => m.id === menuId.value) || null
})

async function loadMenusForRestaurant(id: number) {
  const seq = ++menuFetchSeq
  loadingMenus.value = true
  try {
    const list = await restaurantsStore.fetchMenus(id)
    if (seq !== menuFetchSeq) return
    menus.value = list
    // Reset menuId if it does not belong to the newly loaded restaurant
    if (menuId.value && !list.find(m => m.id === menuId.value)) {
      menuId.value = null
    }
  } catch {
    if (seq !== menuFetchSeq) return
    menus.value = []
  } finally {
    if (seq === menuFetchSeq) {
      loadingMenus.value = false
    }
  }
}

function handleSelectRestaurant(r: Restaurant) {
  if (restaurantId.value === r.id && menus.value.length > 0) return
  restaurantId.value = r.id
  menuId.value = null
  menuSearch.value = ''
  menus.value = []
  delete formErrors.value.restaurant
  void loadMenusForRestaurant(r.id)
}

function handleSelectMenu(m: Menu) {
  menuId.value = m.id
  amount.value = m.price
  category.value = inferCategoryFromName(m.name)
  delete formErrors.value.menu
  if (m.price > 0) delete formErrors.value.amount
}

// Quick price adjustment modifiers
function addModifier(extra: number) {
  amount.value = Math.max(0, safeAmount.value + extra)
}

// Real-time remaining budget calculations (Bangkok-safe, handles edits & non-today dates)
const todayStr = computed(() => getBangkokTodayStr())
const isTodaySelected = computed(() => date.value === todayStr.value)
const hasBudgetSummary = computed(() => budgetStore.summary !== null)
const hasConfiguredBudget = computed(() => (budgetStore.summary?.daily_budget ?? 0) > 0)
const initialExpenseDateStr = computed(() =>
  props.initialData?.date ? formatDateInput(props.initialData.date) : ''
)
const isEditingTodayExpense = computed(
  () => props.isEditing && initialExpenseDateStr.value === todayStr.value
)
const originalAmountForToday = computed(() =>
  isEditingTodayExpense.value ? (Number(props.initialData?.amount) || 0) : 0
)

const currentRemaining = computed(() => budgetStore.summary?.remaining_today ?? 0)
const baselineRemaining = computed(() => currentRemaining.value + originalAmountForToday.value)
const projectedRemaining = computed(() => {
  if (!hasConfiguredBudget.value) return 0
  if (!isTodaySelected.value) return currentRemaining.value
  return baselineRemaining.value - safeAmount.value
})
const animatedProjectedRemaining = useAnimatedNumber(projectedRemaining, { duration: 280 })

const isProjectedOver = computed(() => {
  return hasConfiguredBudget.value && isTodaySelected.value && projectedRemaining.value < 0
})

const nonTodayNote = computed(() => {
  const formatted = date.value ? formatDateShortTH(date.value) : ''
  return formatted
    ? `รายการวันที่ ${formatted} · ไม่กระทบงบวันนี้`
    : 'ยังไม่ได้ระบุวันที่ · กรุณาเลือกวันที่จ่าย'
})

const submitButtonLabel = computed(() => {
  if (props.isSubmitting) return 'กำลังบันทึก...'
  if (props.isEditing) return 'บันทึกการแก้ไข'
  return safeAmount.value > 0 ? `บันทึกรายจ่าย ${formatTHB(safeAmount.value)}` : 'บันทึกรายจ่าย'
})

function validate(): boolean {
  formErrors.value = {}
  if (!restaurantId.value) {
    formErrors.value.restaurant = 'กรุณาเลือกร้านอาหาร'
  }
  if (!menuId.value) {
    formErrors.value.menu = 'กรุณาเลือกเมนู'
  }
  if (safeAmount.value <= 0) {
    formErrors.value.amount = 'กรุณาระบุจำนวนเงินมากกว่า 0'
  }
  if (!date.value || !date.value.trim()) {
    formErrors.value.date = 'กรุณาระบุวันที่จ่าย'
    showExtraDetails.value = true
  }
  return Object.keys(formErrors.value).length === 0
}

function handleSubmit() {
  if (props.isSubmitting) return
  if (!validate()) {
    triggerValidationShake()
    return
  }
  emit('submit', {
    restaurant_id: restaurantId.value,
    menu_id: menuId.value,
    amount: safeAmount.value,
    category: category.value,
    date: date.value,
    note: note.value.trim().slice(0, 200)
  })
}
</script>

<template>
  <form @submit.prevent="handleSubmit" class="quick-expense-form">
    <!-- Step 1: Restaurant Selection Chips -->
    <section class="form-section">
      <div class="section-label-row">
        <span class="section-heading">
          <span class="step-num">1</span>
          เลือกร้านอาหาร <span class="required">*</span>
        </span>
        <span v-if="selectedRestaurant" class="selected-badge">
          {{ selectedRestaurant.name }}
        </span>
      </div>

      <!-- Localized Error State with Retry for Restaurant Load -->
      <div v-if="restaurantsLoadError" class="load-error-banner">
        <i class="pi pi-exclamation-triangle text-coral" aria-hidden="true"></i>
        <div class="error-banner-body">
          <span class="error-banner-text">{{ restaurantsLoadError }}</span>
        </div>
        <button
          type="button"
          class="retry-inline-btn"
          :disabled="retryingInitial"
          @click="loadInitialData"
        >
          <i v-if="retryingInitial" class="pi pi-spin pi-spinner" aria-hidden="true"></i>
          <span v-else>ลองใหม่</span>
        </button>
      </div>

      <!-- Restaurant search or quick chips -->
      <template v-else>
        <div class="search-input-wrap">
          <i class="pi pi-search search-icon" aria-hidden="true"></i>
          <input
            v-model="restaurantSearch"
            type="text"
            placeholder="ค้นหาร้านอาหารในโรงเรียน..."
            aria-label="ค้นหาร้านอาหาร"
            class="custom-search-input"
          />
          <button
            v-if="restaurantSearch"
            type="button"
            class="clear-btn"
            aria-label="ล้างคำค้นหาร้านอาหาร"
            @click="restaurantSearch = ''"
          >
            <i class="pi pi-times" aria-hidden="true"></i>
          </button>
        </div>

        <div v-if="filteredRestaurants.length === 0" class="hint-card">
          <i class="pi pi-search" aria-hidden="true"></i>
          <span>ไม่พบร้านอาหารที่ตรงกับ "{{ restaurantSearch }}"</span>
        </div>

        <div v-else class="chips-container" role="radiogroup" aria-label="รายชื่อร้านอาหาร">
          <button
            v-for="r in filteredRestaurants"
            :key="r.id"
            type="button"
            role="radio"
            class="chip-item"
            :class="{ 'chip-selected': restaurantId === r.id }"
            :aria-checked="restaurantId === r.id"
            @click="handleSelectRestaurant(r)"
          >
            <i v-if="restaurantId === r.id" class="pi pi-check chip-check" aria-hidden="true"></i>
            <span class="chip-text">{{ r.name }}</span>
          </button>
        </div>
      </template>
      <small v-if="formErrors.restaurant" :key="`err-r-${shakeSeq}`" class="p-error" :class="{ 'shake-error': isShaking }">
        {{ formErrors.restaurant }}
      </small>
    </section>

    <!-- Step 2: Menu Selection Cards/Chips -->
    <section class="form-section">
      <div class="section-label-row">
        <span class="section-heading">
          <span class="step-num">2</span>
          เลือกเมนูอาหาร <span class="required">*</span>
        </span>
        <span v-if="selectedMenu" class="selected-badge tabular-nums">
          {{ selectedMenu.name }} ({{ formatTHB(selectedMenu.price) }})
        </span>
      </div>

      <div v-if="!restaurantId" class="hint-card">
        <i class="pi pi-info-circle" aria-hidden="true"></i>
        <span>แตะเลือกร้านอาหารด้านบนก่อนเพื่อดูเมนู</span>
      </div>

      <div v-else-if="loadingMenus" class="hint-card">
        <i class="pi pi-spin pi-spinner" aria-hidden="true"></i>
        <span>กำลังโหลดรายการเมนู...</span>
      </div>

      <div v-else-if="menus.length === 0" class="hint-card">
        <i class="pi pi-exclamation-circle" aria-hidden="true"></i>
        <div>
          <p class="hint-title">ร้านนี้ยังไม่มีเมนูในระบบ</p>
          <router-link to="/manage-menus" class="hint-link">
            เพิ่มเมนูของร้านนี้
          </router-link>
        </div>
      </div>

      <div v-else>
        <!-- Menu search if more than 4 items -->
        <div v-if="menus.length > 4" class="search-input-wrap menu-search-wrap">
          <i class="pi pi-search search-icon" aria-hidden="true"></i>
          <input
            v-model="menuSearch"
            type="text"
            placeholder="ค้นหาชื่อเมนู..."
            aria-label="ค้นหาชื่อเมนู"
            class="custom-search-input"
          />
          <button
            v-if="menuSearch"
            type="button"
            class="clear-btn"
            aria-label="ล้างคำค้นหาเมนู"
            @click="menuSearch = ''"
          >
            <i class="pi pi-times" aria-hidden="true"></i>
          </button>
        </div>

        <div v-if="filteredMenus.length === 0" class="hint-card">
          <i class="pi pi-search" aria-hidden="true"></i>
          <span>ไม่พบเมนูที่ตรงกับ "{{ menuSearch }}"</span>
        </div>

        <TransitionGroup v-else name="list-motion" tag="div" class="menu-grid" role="radiogroup" aria-label="รายการเมนู">
          <button
            v-for="m in filteredMenus"
            :key="m.id"
            type="button"
            role="radio"
            class="menu-chip-card"
            :class="{ 'menu-selected': menuId === m.id }"
            :aria-checked="menuId === m.id"
            @click="handleSelectMenu(m)"
          >
            <span class="menu-chip-name">{{ m.name }}</span>
            <span class="menu-chip-price tabular-nums">{{ formatTHB(m.price) }}</span>
          </button>
        </TransitionGroup>
      </div>
      <small v-if="formErrors.menu" :key="`err-m-${shakeSeq}`" class="p-error" :class="{ 'shake-error': isShaking }">
        {{ formErrors.menu }}
      </small>
    </section>

    <!-- Step 3: Amount & Quick Modifiers -->
    <section class="form-section">
      <div class="section-label-row">
        <label :for="`${formUid}-amount`" class="section-heading">
          <span class="step-num">3</span>
          จำนวนเงินที่จ่าย (บาท) <span class="required">*</span>
        </label>
      </div>

      <div class="amount-entry-box">
        <div class="amount-display-row">
          <span class="currency-symbol" aria-hidden="true">฿</span>
          <InputNumber
            :inputId="`${formUid}-amount`"
            v-model="amount"
            :min="0"
            :max="10000"
            :step="1"
            class="amount-input"
            inputClass="amount-number-input tabular-nums"
            placeholder="0"
          />
        </div>

        <!-- Quick Modifier Chips for students: พิเศษ, ไข่ดาว, เพิ่มข้าว -->
        <div class="modifiers-row">
          <span class="modifier-hint">กดปรับยอด:</span>
          <button type="button" class="modifier-btn" @click="addModifier(5)">+5 บ.</button>
          <button type="button" class="modifier-btn" @click="addModifier(10)">+10 บ. (พิเศษ/ไข่ดาว)</button>
          <button type="button" class="modifier-btn" @click="addModifier(-5)">-5 บ.</button>
        </div>
      </div>
      <small v-if="formErrors.amount" :key="`err-a-${shakeSeq}`" class="p-error" :class="{ 'shake-error': isShaking }">
        {{ formErrors.amount }}
      </small>

      <!-- REAL-TIME BUDGET SIMULATION -->
      <Transition name="stage-fade" mode="out-in">
        <div
          v-if="!hasBudgetSummary && !budgetStore.loading"
          key="sim-unavailable"
          class="budget-simulator-card sim-neutral"
        >
          <div class="sim-note">
            <i class="pi pi-info-circle" aria-hidden="true"></i>
            <span>ไม่สามารถโหลดข้อมูลงบวันนี้ได้ · บันทึกรายการได้ตามปกติ</span>
          </div>
        </div>

        <div
          v-else-if="hasBudgetSummary && !hasConfiguredBudget"
          key="sim-unset"
          class="budget-simulator-card sim-neutral"
        >
          <div class="sim-note">
            <i class="pi pi-info-circle" aria-hidden="true"></i>
            <span>ยังไม่ได้ตั้งงบรายวัน ·</span>
            <router-link to="/budget" class="hint-link">ตั้งงบที่หน้าตั้งงบประมาณ</router-link>
          </div>
        </div>

        <div
          v-else-if="hasConfiguredBudget && !isTodaySelected"
          key="sim-other-day"
          class="budget-simulator-card sim-neutral"
        >
          <div class="sim-note">
            <i class="pi pi-calendar" aria-hidden="true"></i>
            <span>{{ nonTodayNote }}</span>
          </div>
          <div class="sim-row">
            <span class="sim-label">งบที่เหลือวันนี้ (ไม่เปลี่ยนแปลง):</span>
            <span class="sim-value tabular-nums text-primary">{{ formatTHB(currentRemaining) }}</span>
          </div>
        </div>

        <div
          v-else-if="hasConfiguredBudget"
          key="sim-today"
          class="budget-simulator-card"
          :class="{ 'sim-over': isProjectedOver }"
        >
          <div class="sim-row">
            <span class="sim-label">
              {{ isEditingTodayExpense ? 'งบคงเหลือก่อนมื้อนี้:' : 'งบที่เหลือปัจจุบัน:' }}
            </span>
            <span class="sim-value tabular-nums">{{ formatTHB(baselineRemaining) }}</span>
          </div>
          <div class="sim-row">
            <span class="sim-label">
              {{ isEditingTodayExpense ? 'หักค่ามื้อนี้ (ยอดใหม่):' : 'หักค่ามื้อนี้:' }}
            </span>
            <span class="sim-value text-coral tabular-nums">-{{ formatTHB(safeAmount) }}</span>
          </div>
          <div class="sim-divider"></div>
          <div class="sim-row sim-row-total">
            <span class="sim-label">หลังมื้อนี้จะเหลือ:</span>
            <span class="sim-value tabular-nums" :class="isProjectedOver ? 'text-coral' : 'text-primary'">
              {{ formatTHB(animatedProjectedRemaining) }}
            </span>
          </div>
          <div v-if="isProjectedOver" class="sim-warning">
            <i class="pi pi-info-circle" aria-hidden="true"></i>
            <span>มื้อนี้จะเกินงบรายวันไป {{ formatTHB(Math.abs(projectedRemaining)) }}</span>
          </div>
        </div>
      </Transition>
    </section>

    <!-- Step 4: Category & Note (Animated collapsible disclosure) -->
    <div class="extra-details-accordion">
      <button
        type="button"
        class="accordion-summary"
        :aria-expanded="showExtraDetails"
        @click="showExtraDetails = !showExtraDetails"
      >
        <span>ข้อมูลเพิ่มเติม (หมวดหมู่, วันที่, บันทึกช่วยจำ)</span>
        <i class="pi pi-angle-down chevron-icon" :class="{ 'is-open': showExtraDetails }" aria-hidden="true"></i>
      </button>

      <div
        class="collapse-wrapper"
        :class="{ 'is-open': showExtraDetails }"
        :aria-hidden="!showExtraDetails"
        :inert="!showExtraDetails"
      >
        <div class="collapse-inner">
          <div class="accordion-content">
            <div class="form-field">
              <span class="field-label">หมวดหมู่</span>
              <div class="category-chips" role="radiogroup" aria-label="หมวดหมู่อาหาร">
                <button
                  v-for="cat in EXPENSE_CATEGORIES"
                  :key="cat.value"
                  type="button"
                  role="radio"
                  class="cat-chip"
                  :class="{ 'cat-active': category === cat.value }"
                  :aria-checked="category === cat.value"
                  @click="category = cat.value as ExpenseCategory"
                >
                  <CategoryIcon :name="cat.value" :size="15" />
                  <span>{{ cat.label }}</span>
                </button>
              </div>
            </div>

            <div class="form-field field-spacing">
              <label :for="`${formUid}-date`" class="field-label">วันที่จ่าย</label>
              <input :id="`${formUid}-date`" v-model="date" type="date" class="custom-date-input" />
              <small v-if="formErrors.date" :key="`err-d-${shakeSeq}`" class="p-error" :class="{ 'shake-error': isShaking }">
                {{ formErrors.date }}
              </small>
            </div>

            <div class="form-field field-spacing">
              <div class="field-label-row">
                <label :for="`${formUid}-note`" class="field-label">โน้ตช่วยจำ (ถ้ามี)</label>
                <span class="char-counter tabular-nums" :class="{ 'char-counter-limit': note.length >= 200 }">
                  {{ note.length }}/200
                </span>
              </div>
              <InputText
                :id="`${formUid}-note`"
                v-model="note"
                maxlength="200"
                placeholder="เช่น กินกับเพื่อน, จ่ายพร้อมเป๊ปซี่"
                class="full-width-input"
              />
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- STICKY BOTTOM SAVE ACTION BAR FOR MOBILE -->
    <div class="sticky-action-bar">
      <div class="bar-inner">
        <button
          type="button"
          class="cancel-btn"
          :disabled="isSubmitting"
          @click="emit('cancel')"
        >
          ยกเลิก
        </button>
        <Button
          type="submit"
          icon="pi pi-check"
          :label="submitButtonLabel"
          :loading="isSubmitting"
          :disabled="isSubmitting"
          class="submit-btn"
          :class="{ 'shake-error': isShaking }"
        />
      </div>
    </div>
  </form>
</template>

<style scoped>
.quick-expense-form {
  display: flex;
  flex-direction: column;
  gap: 1.25rem;
  padding-bottom: 84px; /* Space for sticky bar */
}

.form-section {
  display: flex;
  flex-direction: column;
  gap: 0.6rem;
}

.section-label-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 0.5rem;
  flex-wrap: wrap;
}

.section-heading {
  font-size: 0.95rem;
  font-weight: 700;
  color: var(--text-main);
  display: flex;
  align-items: center;
  gap: 0.4rem;
}

.step-num {
  width: 22px;
  height: 22px;
  border-radius: 50%;
  background: var(--primary-color);
  color: var(--primary-text);
  font-size: 0.75rem;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  font-weight: 700;
  flex-shrink: 0;
}

.required {
  color: var(--warning-coral);
}

.selected-badge {
  font-size: 0.75rem;
  font-weight: 600;
  color: var(--primary-color);
  background: var(--primary-light);
  padding: 0.2rem 0.6rem;
  border-radius: var(--border-radius-full);
}

/* Load error banner */
.load-error-banner {
  display: flex;
  align-items: center;
  gap: 0.6rem;
  background: var(--warning-coral-light);
  border: 1px solid rgba(200, 50, 43, 0.25);
  padding: 0.65rem 0.85rem;
  border-radius: var(--border-radius-sm);
}

.retry-inline-btn {
  background: var(--surface-card);
  border: 1px solid rgba(200, 50, 43, 0.4);
  color: var(--warning-coral);
  border-radius: var(--border-radius-sm);
  padding: 0.35rem 0.75rem;
  font-size: 0.78rem;
  font-weight: 600;
  cursor: pointer;
  font-family: inherit;
  min-height: 44px;
  display: flex;
  align-items: center;
  gap: 0.3rem;
  flex-shrink: 0;
  transition: background-color var(--transition-fast);
}

.retry-inline-btn:hover:not(:disabled) {
  background: var(--warning-coral-light);
}

/* Search bar */
.search-input-wrap {
  position: relative;
  display: flex;
  align-items: center;
}

.search-icon {
  position: absolute;
  left: 0.75rem;
  color: var(--text-light);
  font-size: 0.85rem;
  pointer-events: none;
}

.custom-search-input {
  width: 100%;
  padding: 0.65rem 2.75rem 0.65rem 2.2rem;
  border: 1px solid var(--surface-border);
  border-radius: var(--border-radius-sm);
  font-family: inherit;
  font-size: 0.85rem;
  color: var(--text-main);
  background: var(--surface-card);
  min-height: 44px;
  transition: border-color var(--transition-fast);
}

.custom-search-input:focus {
  outline: none;
  border-color: var(--primary-color);
  box-shadow: 0 0 0 3px rgba(22, 62, 50, 0.12);
}

.clear-btn {
  position: absolute;
  right: 0.15rem;
  background: transparent;
  border: none;
  color: var(--text-muted);
  font-size: 0.9rem;
  cursor: pointer;
  min-width: 44px;
  min-height: 44px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  border-radius: var(--border-radius-sm);
}

.clear-btn:hover {
  color: var(--text-main);
  background: var(--surface-hover);
}

/* Chips container */
.chips-container {
  display: flex;
  gap: 0.5rem;
  overflow-x: auto;
  padding-bottom: 0.25rem;
  -webkit-overflow-scrolling: touch;
}

.chip-item {
  display: flex;
  align-items: center;
  gap: 0.4rem;
  background: var(--surface-card);
  border: 1.5px solid var(--surface-border);
  border-radius: var(--border-radius-full);
  padding: 0.45rem 0.85rem;
  font-size: 0.85rem;
  font-weight: 500;
  color: var(--text-main);
  white-space: nowrap;
  cursor: pointer;
  transition:
    background-color var(--transition-fast),
    border-color var(--transition-fast),
    color var(--transition-fast),
    transform var(--duration-instant, 110ms) var(--ease-spring, cubic-bezier(0.22, 1.18, 0.36, 1));
  min-height: 44px;
  font-family: inherit;
}

.chip-item:hover {
  border-color: var(--primary-color);
  background: var(--surface-hover);
}

.chip-item:active {
  transform: scale(0.95);
}

.chip-selected {
  background: var(--primary-color) !important;
  border-color: var(--primary-color) !important;
  color: var(--primary-text) !important;
  font-weight: 600;
}

.chip-check {
  font-size: 0.78rem;
  animation: chipCheckPop 260ms var(--ease-spring, cubic-bezier(0.22, 1.18, 0.36, 1)) both;
}

@keyframes chipCheckPop {
  from {
    opacity: 0;
    transform: scale(0.4);
  }
  to {
    opacity: 1;
    transform: scale(1);
  }
}

/* Menu Grid */
.menu-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(130px, 1fr));
  gap: 0.6rem;
}

.menu-chip-card {
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  background: var(--surface-card);
  border: 1.5px solid var(--surface-border);
  border-radius: var(--border-radius);
  padding: 0.75rem;
  cursor: pointer;
  min-height: 64px;
  text-align: left;
  font-family: inherit;
  transition:
    background-color var(--transition-fast),
    border-color var(--transition-fast),
    color var(--transition-fast),
    box-shadow var(--transition-fast),
    transform var(--duration-instant, 110ms) var(--ease-spring, cubic-bezier(0.22, 1.18, 0.36, 1));
}

.menu-chip-card:hover {
  border-color: var(--primary-color);
  background: var(--surface-hover);
}

.menu-chip-card:active {
  transform: scale(0.96);
}

.menu-selected {
  border-color: var(--primary-color) !important;
  background: var(--primary-light) !important;
  box-shadow: 0 0 0 1px var(--primary-color);
}

.menu-chip-name {
  font-size: 0.85rem;
  font-weight: 600;
  color: var(--text-main);
  line-height: 1.25;
}

.menu-chip-price {
  font-size: 0.85rem;
  font-weight: 700;
  color: var(--primary-color);
  margin-top: 0.35rem;
}

.hint-card {
  display: flex;
  align-items: center;
  gap: 0.6rem;
  background: var(--surface-hover);
  padding: 1rem;
  border-radius: var(--border-radius);
  font-size: 0.85rem;
  color: var(--text-muted);
}

/* Amount Box */
.amount-entry-box {
  background: var(--surface-card);
  border: 1px solid var(--surface-border);
  border-radius: var(--border-radius);
  padding: 1rem;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 0.75rem;
}

.amount-display-row {
  display: flex;
  align-items: center;
  gap: 0.4rem;
  width: 100%;
  max-width: 240px;
}

.currency-symbol {
  font-size: 1.75rem;
  font-weight: 700;
  color: var(--primary-color);
}

.amount-input {
  width: 100%;
}

.modifiers-row {
  display: flex;
  align-items: center;
  gap: 0.4rem;
  flex-wrap: wrap;
  justify-content: center;
}

.modifier-hint {
  font-size: 0.75rem;
  color: var(--text-muted);
}

.modifier-btn {
  background: var(--surface-hover);
  border: 1px solid var(--surface-border);
  border-radius: var(--border-radius-full);
  padding: 0.35rem 0.75rem;
  font-size: 0.78rem;
  font-weight: 600;
  color: var(--text-main);
  cursor: pointer;
  min-height: 44px;
  font-family: inherit;
  transition:
    background-color var(--transition-fast),
    border-color var(--transition-fast),
    color var(--transition-fast),
    transform var(--duration-instant, 110ms) var(--ease-spring, cubic-bezier(0.22, 1.18, 0.36, 1));
}

.modifier-btn:hover {
  background: var(--primary-light);
  border-color: var(--primary-color);
  color: var(--primary-color);
}

.modifier-btn:active {
  transform: scale(0.95);
}

/* Simulator Card */
.budget-simulator-card {
  background: var(--surface-card);
  border: 1px solid var(--surface-border);
  border-radius: var(--border-radius);
  padding: 0.85rem 1rem;
  font-size: 0.85rem;
  display: flex;
  flex-direction: column;
  gap: 0.4rem;
  transition: background-color var(--transition-fast), border-color var(--transition-fast);
}

.sim-neutral {
  background: var(--surface-subtle);
  border-color: var(--surface-border);
}

.sim-over {
  background: var(--warning-coral-light);
  border-color: rgba(200, 50, 43, 0.28);
}

.sim-note {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 0.35rem;
  font-size: 0.82rem;
  color: var(--text-muted);
}

.sim-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 0.5rem;
}

.sim-label {
  color: var(--text-muted);
}

.sim-value {
  font-weight: 600;
}

.sim-divider {
  height: 1px;
  background-color: var(--surface-border);
  margin: 0.15rem 0;
}

.sim-warning {
  display: flex;
  align-items: center;
  gap: 0.4rem;
  font-size: 0.775rem;
  color: var(--warning-coral);
  margin-top: 0.25rem;
}

/* Accordion */
.extra-details-accordion {
  background: var(--surface-card);
  border: 1px solid var(--surface-border);
  border-radius: var(--border-radius);
  overflow: hidden;
}

.accordion-summary {
  width: 100%;
  background: transparent;
  border: none;
  padding: 0.85rem 1rem;
  font-size: 0.85rem;
  font-weight: 600;
  color: var(--text-muted);
  cursor: pointer;
  display: flex;
  justify-content: space-between;
  align-items: center;
  user-select: none;
  min-height: 44px;
  font-family: inherit;
  text-align: left;
  transition: color var(--transition-fast), background-color var(--transition-fast);
}

.accordion-summary:hover {
  color: var(--text-main);
  background: var(--surface-ground);
}

.chevron-icon {
  transition: transform var(--duration-fast) var(--ease-out-expo);
}

.chevron-icon.is-open {
  transform: rotate(180deg);
}

.accordion-content {
  padding: 0.85rem 1rem 1rem;
  border-top: 1px solid var(--surface-border);
}

.category-chips {
  display: flex;
  gap: 0.4rem;
  flex-wrap: wrap;
  margin-top: 0.35rem;
}

.cat-chip {
  display: inline-flex;
  align-items: center;
  gap: 0.35rem;
  background: var(--surface-subtle);
  border: 1px solid var(--surface-border);
  border-radius: var(--border-radius-full);
  padding: 0.4rem 0.78rem;
  font-size: 0.78rem;
  font-weight: 500;
  color: var(--text-main);
  cursor: pointer;
  font-family: inherit;
  min-height: 40px;
  transition:
    background-color var(--transition-fast),
    border-color var(--transition-fast),
    color var(--transition-fast),
    transform var(--duration-instant, 110ms) var(--ease-spring, cubic-bezier(0.22, 1.18, 0.36, 1));
}

.cat-chip:hover {
  border-color: var(--primary-color);
  background: var(--primary-light);
}

.cat-chip:active {
  transform: scale(0.95);
}

.cat-active {
  background: var(--primary-color);
  border-color: var(--primary-color);
  color: var(--primary-text);
  font-weight: 600;
}

.error-banner-body {
  flex: 1;
}

.error-banner-text {
  font-size: 0.8rem;
  font-weight: 600;
  color: var(--warning-coral);
  display: block;
}

.text-coral {
  color: var(--warning-coral);
}

.text-primary {
  color: var(--primary-color);
}

.hint-title {
  margin: 0;
}

.hint-link {
  font-size: 0.8rem;
  font-weight: 600;
  color: var(--primary-color);
  text-decoration: underline;
}

.menu-search-wrap {
  margin-bottom: 0.5rem;
}

:deep(.amount-number-input) {
  font-size: 1.5rem;
  font-weight: 700;
  text-align: center;
  width: 100%;
}

.sim-row-total {
  font-weight: 700;
}

.form-field {
  display: flex;
  flex-direction: column;
  gap: 0.35rem;
}

.field-label-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 0.5rem;
}

.char-counter {
  font-size: 0.75rem;
  color: var(--text-light);
}

.char-counter-limit {
  color: var(--warning-coral);
  font-weight: 600;
}

.field-spacing {
  margin-top: 0.85rem;
}

.field-label {
  font-size: 0.8rem;
  font-weight: 600;
  color: var(--text-muted);
}

.full-width-input {
  width: 100%;
}

.custom-date-input {
  width: 100%;
  padding: 0.5rem 0.75rem;
  border: 1px solid var(--surface-border-strong);
  border-radius: var(--border-radius-sm);
  font-family: inherit;
  font-size: 0.875rem;
  min-height: 44px;
  background: var(--surface-card);
  color: var(--text-main);
}

/* Sticky Action Bar */
.sticky-action-bar {
  position: fixed;
  bottom: calc(var(--mobile-nav-height, 64px) + var(--safe-bottom, 0px));
  left: 0;
  right: 0;
  z-index: 35;
  background: rgba(255, 255, 255, 0.96);
  backdrop-filter: blur(8px);
  border-top: 1px solid var(--surface-border);
  padding: 0.65rem 1rem;
  box-shadow: 0 -4px 14px rgba(22, 62, 50, 0.08);
}

@media (min-width: 768px) {
  .sticky-action-bar {
    position: static;
    background: transparent;
    border: none;
    padding: 1rem 0 0;
    box-shadow: none;
  }
}

.bar-inner {
  max-width: 600px;
  margin: 0 auto;
  display: flex;
  gap: 0.75rem;
}

.cancel-btn {
  background: var(--surface-card);
  border: 1px solid var(--surface-border-strong);
  color: var(--text-muted);
  border-radius: var(--border-radius);
  padding: 0.75rem 1rem;
  font-weight: 600;
  cursor: pointer;
  font-family: inherit;
  min-height: 48px;
  transition: background-color var(--transition-fast), transform var(--duration-instant) var(--ease-out-quart);
}

.cancel-btn:hover:not(:disabled) {
  background: var(--surface-hover);
}

.cancel-btn:disabled {
  opacity: 0.55;
  cursor: not-allowed;
}

.submit-btn {
  flex: 1;
  min-height: 48px;
  border-radius: var(--border-radius);
  font-weight: 700;
  font-size: 1rem;
  justify-content: center;
  box-shadow: 0 4px 12px rgba(22, 62, 50, 0.22);
}

.submit-btn:disabled {
  opacity: 0.65;
  cursor: not-allowed;
}
</style>
