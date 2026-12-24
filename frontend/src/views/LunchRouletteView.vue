<script setup lang="ts">
import { ref, computed, onMounted, onUnmounted } from 'vue'
import { useRouter } from 'vue-router'
import { useRestaurantsStore } from '@/stores/restaurants'
import { useBudgetStore } from '@/stores/budget'
import { useExpensesStore } from '@/stores/expenses'
import { useFormat } from '@/composables/useFormat'
import { CATEGORY_COLORS, inferCategoryFromName } from '@/utils/constants'
import type { Menu } from '@/types/restaurant'
import CategoryIcon from '@/components/common/CategoryIcon.vue'
import Button from 'primevue/button'
import LoadingSpinner from '@/components/common/LoadingSpinner.vue'

const router = useRouter()
const { formatTHB } = useFormat()
const restaurantsStore = useRestaurantsStore()
const budgetStore = useBudgetStore()
const expensesStore = useExpensesStore()

interface EnrichedMenu extends Menu {
  restaurantName: string
}

const loading = ref(true)
const loadError = ref<string | null>(null)
const allMenus = ref<EnrichedMenu[]>([])

const STORAGE_KEY = 'lunch_roulette_prefs'
const savedPrefs = (() => {
  try {
    const raw = localStorage.getItem(STORAGE_KEY)
    return raw ? JSON.parse(raw) : null
  } catch {
    return null
  }
})()

const selectedRestaurantId = ref<number | null>(savedPrefs?.restaurantId ?? null)
const excludeRecent = ref<boolean>(savedPrefs?.excludeRecent ?? true)
const budgetCeiling = ref<number>(savedPrefs?.budgetCeiling ?? 60)
const budgetMode = ref<'custom' | 'unlimited'>(savedPrefs?.budgetMode ?? 'custom')

// Roulette state
const isSpinning = ref(false)
const selectedResult = ref<EnrichedMenu | null>(null)
const tickerMenu = ref<EnrichedMenu | null>(null)
const tickStep = ref(0)
const totalSpinSteps = 18
const showAllMatchingModal = ref(false)

function savePrefs() {
  try {
    localStorage.setItem(
      STORAGE_KEY,
      JSON.stringify({
        restaurantId: selectedRestaurantId.value,
        excludeRecent: excludeRecent.value,
        budgetCeiling: budgetCeiling.value,
        budgetMode: budgetMode.value,
      })
    )
  } catch {
    // Ignore storage errors
  }
}

async function loadRouletteData() {
  loading.value = true
  loadError.value = null
  try {
    const results = await Promise.allSettled([
      restaurantsStore.fetchRestaurants(),
      budgetStore.fetchBudgetSummary(),
      expensesStore.fetchExpenses({ per_page: 15 }),
    ])

    if (results[0].status === 'rejected') {
      loadError.value = 'ไม่สามารถเชื่อมต่อรายชื่อร้านค้าได้ กรุณาตรวจสอบสัญญาณอินเทอร์เน็ตแล้วลองใหม่'
      return
    }

    const activeRestaurants = restaurantsStore.activeRestaurants
    if (activeRestaurants.length === 0) {
      allMenus.value = []
      return
    }

    const menuPromises = activeRestaurants.map(async (r) => {
      const list = await restaurantsStore.fetchMenus(r.id)
      return list.map((m) => ({
        ...m,
        restaurantName: r.name,
      }))
    })

    const menuResults = await Promise.allSettled(menuPromises)
    const fulfilledMenus = menuResults
      .filter((r): r is PromiseFulfilledResult<EnrichedMenu[]> => r.status === 'fulfilled')
      .flatMap((r) => r.value)

    if (fulfilledMenus.length === 0 && menuResults.some((r) => r.status === 'rejected')) {
      loadError.value = 'เกิดข้อผิดพลาดในการโหลดรายการเมนูอาหาร กรุณาลองใหม่อีกครั้ง'
      return
    }

    allMenus.value = fulfilledMenus.filter((m) => m.is_active && m.price > 0)

    const remaining = budgetStore.summary?.remaining_today
    if (remaining !== undefined && remaining > 0 && !savedPrefs?.budgetCeiling) {
      budgetCeiling.value = remaining
    }
  } catch (err: any) {
    loadError.value = err.message || 'ไม่สามารถโหลดข้อมูลเมนูอาหารได้'
  } finally {
    loading.value = false
  }
}

onMounted(() => {
  loadRouletteData()
  window.addEventListener('keydown', handleKeydown)
})

const recentMenuIds = computed(() => {
  const ids = new Set<number>()
  for (const exp of expensesStore.expenses) {
    if (exp.menu_id) ids.add(exp.menu_id)
  }
  return ids
})

const frequentMenuIds = computed(() => {
  const counts = new Map<number, number>()
  for (const exp of expensesStore.expenses) {
    if (exp.menu_id) {
      counts.set(exp.menu_id, (counts.get(exp.menu_id) || 0) + 1)
    }
  }
  return counts
})

const eligibleMenus = computed(() => {
  return allMenus.value.filter((menu) => {
    if (selectedRestaurantId.value !== null && menu.restaurant_id !== selectedRestaurantId.value) {
      return false
    }
    if (budgetMode.value === 'custom' && menu.price > budgetCeiling.value) {
      return false
    }
    if (excludeRecent.value && recentMenuIds.value.has(menu.id)) {
      return false
    }
    return true
  })
})

const recommendationReason = computed(() => {
  if (!selectedResult.value) return { label: '', icon: 'pi pi-compass' }
  const remaining = budgetStore.summary?.remaining_today || 0
  const freq = frequentMenuIds.value.get(selectedResult.value.id) || 0

  if (freq >= 2) {
    return { label: 'เมนูประจำที่คุณสั่งบ่อย', icon: 'pi pi-star' }
  }
  if (remaining > 0 && selectedResult.value.price <= remaining) {
    return { label: 'อยู่ในงบคงเหลือของวันนี้', icon: 'pi pi-check-circle' }
  }
  if (selectedResult.value.price <= 50) {
    return { label: 'เมนูราคาประหยัดคุ้มค่า', icon: 'pi pi-wallet' }
  }
  return { label: 'คัดเลือกจากร้านในโรงอาหาร', icon: 'pi pi-compass' }
})

const budgetFitStatus = computed(() => {
  if (!selectedResult.value) return { fits: true, label: '' }
  const remaining = budgetStore.summary?.remaining_today || 0
  const daily = budgetStore.summary?.daily_budget || 0

  if (daily <= 0) {
    return {
      fits: true,
      label: 'ยังไม่ได้ตั้งงบประมาณรายวัน',
    }
  }

  if (selectedResult.value.price <= remaining) {
    const leftAfter = remaining - selectedResult.value.price
    return {
      fits: true,
      label: `อยู่ในงบวันนี้ (คงเหลือหลังมื้อนี้ ${formatTHB(leftAfter)})`,
    }
  }

  const over = selectedResult.value.price - remaining
  return {
    fits: false,
    label: `เกินงบคงเหลือ ${formatTHB(over)}`,
  }
})

const stageKey = computed(() => {
  if (isSpinning.value) return 'spinning'
  if (selectedResult.value) return 'result'
  return 'idle'
})

const spinProgressPercent = computed(() => {
  return Math.min(100, Math.round((tickStep.value / totalSpinSteps) * 100))
})

const prefersReducedMotion = () => {
  return window.matchMedia('(prefers-reduced-motion: reduce)').matches
}

let spinTimeout: ReturnType<typeof setTimeout> | null = null

function clearSpinTimer() {
  if (spinTimeout) {
    clearTimeout(spinTimeout)
    spinTimeout = null
  }
}

function handleKeydown(e: KeyboardEvent) {
  if (e.key === 'Escape' && showAllMatchingModal.value) {
    showAllMatchingModal.value = false
  }
}

onUnmounted(() => {
  window.removeEventListener('keydown', handleKeydown)
  clearSpinTimer()
})

function spinRoulette() {
  if (eligibleMenus.value.length === 0 || isSpinning.value) return
  savePrefs()

  const pool = eligibleMenus.value

  if (prefersReducedMotion() || pool.length === 1) {
    selectedResult.value = pool[Math.floor(Math.random() * pool.length)]
    return
  }

  clearSpinTimer()
  isSpinning.value = true
  selectedResult.value = null
  tickStep.value = 0

  let lastIndex = -1

  const pickNextIndex = () => {
    if (pool.length <= 1) return 0
    let idx = Math.floor(Math.random() * pool.length)
    if (idx === lastIndex) {
      idx = (idx + 1) % pool.length
    }
    lastIndex = idx
    return idx
  }

  const runTick = () => {
    tickStep.value += 1
    const nextIdx = pickNextIndex()
    tickerMenu.value = pool[nextIdx]

    if (tickStep.value >= totalSpinSteps) {
      const winner = pool[nextIdx]
      spinTimeout = setTimeout(() => {
        isSpinning.value = false
        selectedResult.value = winner
        tickerMenu.value = null
        spinTimeout = null
      }, 240)
      return
    }

    const ratio = tickStep.value / totalSpinSteps
    const delay = Math.round(45 + 190 * Math.pow(ratio, 2.2))
    spinTimeout = setTimeout(runTick, delay)
  }

  runTick()
}

function acceptMenu(menu: EnrichedMenu) {
  router.push({
    path: '/expenses/add',
    query: {
      restaurant_id: menu.restaurant_id,
      menu_id: menu.id,
      price: menu.price,
    },
  })
}

function raiseBudget(amount: number) {
  budgetMode.value = 'custom'
  budgetCeiling.value += amount
  savePrefs()
}

function clearFilters() {
  selectedRestaurantId.value = null
  excludeRecent.value = false
  budgetMode.value = 'unlimited'
  savePrefs()
}

function getCategoryStyle(name: string) {
  const cat = inferCategoryFromName(name)
  const color = CATEGORY_COLORS[cat] || CATEGORY_COLORS.other
  return {
    category: cat,
    style: {
      backgroundColor: color + '14',
      color,
    },
  }
}

function toggleExcludeRecent() {
  excludeRecent.value = !excludeRecent.value
  savePrefs()
}
</script>

<template>
  <div class="roulette-page">
    <!-- Header -->
    <div class="roulette-header stagger-enter" style="--stagger: 0">
      <div class="header-icon-badge" aria-hidden="true">
        <CategoryIcon name="shuffle" :size="20" />
      </div>
      <div>
        <h1 class="page-title">สุ่มเมนูอาหาร</h1>
        <p class="page-sub">คัดเลือกเมนูจากร้านในโรงอาหารตามงบประมาณและเงื่อนไขของคุณ</p>
      </div>
    </div>

    <!-- Error State -->
    <div v-if="loadError" class="state-banner error-banner">
      <i class="pi pi-exclamation-triangle" aria-hidden="true"></i>
      <div class="flex-1">
        <p class="error-title">ไม่สามารถโหลดข้อมูลเมนูอาหารได้</p>
        <p class="error-sub">{{ loadError }}</p>
      </div>
      <Button label="ลองใหม่อีกครั้ง" icon="pi pi-refresh" size="small" class="p-button-outlined" @click="loadRouletteData" />
    </div>

    <!-- Loading State -->
    <LoadingSpinner v-else-if="loading" label="กำลังเตรียมรายการเมนูอาหาร..." />

    <!-- Empty State -->
    <div v-else-if="allMenus.length === 0" class="empty-state-card">
      <div class="empty-icon-square" aria-hidden="true">
        <CategoryIcon name="utensils" :size="24" />
      </div>
      <h2 class="empty-title">ยังไม่มีเมนูในระบบ</h2>
      <p class="empty-desc">
        ยังไม่มีร้านอาหารหรือเมนูที่บันทึกไว้ เพิ่มร้านและเมนูก่อนเพื่อเริ่มต้นใช้งานระบบสุ่มเมนู
      </p>
      <router-link to="/manage-menus" class="add-menu-cta-btn">
        <i class="pi pi-plus" aria-hidden="true"></i>
        <span>เพิ่มร้านและเมนู</span>
      </router-link>
    </div>

    <!-- Main Roulette Content -->
    <template v-else>
      <!-- Filter Panel -->
      <section class="filter-panel stagger-enter" style="--stagger: 1" aria-label="ตัวกรองการสุ่มเมนู">
        <div class="panel-header">
          <span class="panel-title">
            <i class="pi pi-sliders-h" aria-hidden="true"></i>
            <span>ตัวกรองเงื่อนไข</span>
          </span>
          <span class="matching-count tabular-nums">
            {{ eligibleMenus.length }} เมนูที่ตรงเงื่อนไข
          </span>
        </div>

        <div class="filter-item">
          <div class="filter-label-row">
            <label class="filter-label">เพดานงบประมาณ</label>
            <span class="budget-tag tabular-nums" v-if="budgetMode === 'custom'">
              ไม่เกิน {{ formatTHB(budgetCeiling) }}
            </span>
            <span class="budget-tag" v-else>ไม่จำกัดงบ</span>
          </div>

          <div class="budget-presets">
            <button
              type="button"
              class="preset-btn tabular-nums"
              :class="{ 'btn-active': budgetMode === 'custom' && budgetCeiling === 40 }"
              @click="budgetMode = 'custom'; budgetCeiling = 40; savePrefs()"
            >
              ฿40
            </button>
            <button
              type="button"
              class="preset-btn tabular-nums"
              :class="{ 'btn-active': budgetMode === 'custom' && budgetCeiling === 50 }"
              @click="budgetMode = 'custom'; budgetCeiling = 50; savePrefs()"
            >
              ฿50
            </button>
            <button
              type="button"
              class="preset-btn tabular-nums"
              :class="{ 'btn-active': budgetMode === 'custom' && budgetCeiling === 60 }"
              @click="budgetMode = 'custom'; budgetCeiling = 60; savePrefs()"
            >
              ฿60
            </button>
            <button
              v-if="(budgetStore.summary?.remaining_today || 0) > 0"
              type="button"
              class="preset-btn btn-remaining tabular-nums"
              :class="{ 'btn-active': budgetMode === 'custom' && budgetCeiling === budgetStore.summary?.remaining_today }"
              @click="budgetMode = 'custom'; budgetCeiling = budgetStore.summary?.remaining_today || 50; savePrefs()"
            >
              ตามงบคงเหลือ (฿{{ budgetStore.summary?.remaining_today }})
            </button>
            <button
              type="button"
              class="preset-btn"
              :class="{ 'btn-active': budgetMode === 'unlimited' }"
              @click="budgetMode = 'unlimited'; savePrefs()"
            >
              ไม่จำกัด
            </button>
          </div>
        </div>

        <div class="filter-item">
          <label class="filter-label">ร้านอาหาร</label>
          <div class="restaurant-filter-chips">
            <button
              type="button"
              class="rf-chip"
              :class="{ 'rf-active': selectedRestaurantId === null }"
              @click="selectedRestaurantId = null; savePrefs()"
            >
              ทุกร้าน
            </button>
            <button
              v-for="r in restaurantsStore.activeRestaurants"
              :key="r.id"
              type="button"
              class="rf-chip"
              :class="{ 'rf-active': selectedRestaurantId === r.id }"
              @click="selectedRestaurantId = r.id; savePrefs()"
            >
              {{ r.name }}
            </button>
          </div>
        </div>

        <div class="filter-item toggle-row">
          <div class="toggle-text">
            <span class="toggle-title">ยกเว้นเมนูที่เพิ่งรับประทาน</span>
            <span class="toggle-sub">ไม่นำเมนูที่เพิ่งบันทึกในช่วงที่ผ่านมาเข้ามารวมในการสุ่ม</span>
          </div>
          <button
            type="button"
            role="switch"
            :aria-checked="excludeRecent"
            aria-label="ยกเว้นเมนูที่เพิ่งรับประทาน"
            class="toggle-switch"
            :class="{ 'is-checked': excludeRecent }"
            @click="toggleExcludeRecent"
          >
            <span class="toggle-thumb"></span>
          </button>
        </div>
      </section>

      <!-- Empty Filter Results -->
      <section v-if="eligibleMenus.length === 0" class="no-match-card stagger-enter" style="--stagger: 2">
        <div class="no-match-icon" aria-hidden="true">
          <i class="pi pi-search"></i>
        </div>
        <h3 class="no-match-title">ไม่พบเมนูที่ตรงกับเงื่อนไข</h3>
        <p class="no-match-sub">
          เพดานงบประมาณ {{ formatTHB(budgetCeiling) }} อาจต่ำกว่าราคาเมนูของร้านที่เลือก
        </p>

        <div class="quick-fix-row">
          <button type="button" class="fix-btn tabular-nums" @click="raiseBudget(10)">
            + เพิ่มงบ ฿10
          </button>
          <button type="button" class="fix-btn tabular-nums" @click="raiseBudget(20)">
            + เพิ่มงบ ฿20
          </button>
          <button type="button" class="fix-btn fix-clear" @click="clearFilters">
            ล้างตัวกรองทั้งหมด
          </button>
        </div>
      </section>

      <!-- Roulette Stage -->
      <section v-else class="roulette-stage stagger-enter" style="--stagger: 2">
        <Transition name="stage-fade" mode="out-in">
          <!-- Spinning state with quadratic ease-out ticker -->
          <div v-if="stageKey === 'spinning'" key="spinning" class="spinning-box" aria-live="polite">
            <div class="spinning-card">
              <Transition name="ticker-flip" mode="out-in">
                <div :key="tickStep" class="ticker-inner">
                  <span
                    class="stage-icon-square"
                    :style="getCategoryStyle(tickerMenu?.name || '').style"
                  >
                    <CategoryIcon :name="getCategoryStyle(tickerMenu?.name || '').category" :size="24" />
                  </span>
                  <span class="spinning-menu-name">{{ tickerMenu?.name || 'กำลังสุ่ม...' }}</span>
                  <span class="spinning-restaurant">{{ tickerMenu?.restaurantName || '' }}</span>
                </div>
              </Transition>
            </div>
            <div class="spin-progress-track" aria-hidden="true">
              <div
                class="spin-progress-fill"
                :style="{ transform: `translate3d(${spinProgressPercent - 100}%, 0, 0)` }"
              ></div>
            </div>
            <span class="spinning-hint">กำลังคัดเลือกเมนูจาก {{ eligibleMenus.length }} รายการ...</span>
          </div>

          <!-- Winner Result Card -->
          <div v-else-if="stageKey === 'result' && selectedResult" key="result" class="result-card" role="region" aria-label="ผลการสุ่มอาหาร">
            <div class="result-badge-top">
              <span class="result-reason">
                <i :class="recommendationReason.icon" aria-hidden="true"></i>
                <span>{{ recommendationReason.label }}</span>
              </span>
            </div>

            <div class="result-body">
              <div
                class="result-food-icon"
                :style="getCategoryStyle(selectedResult.name).style"
              >
                <CategoryIcon :name="getCategoryStyle(selectedResult.name).category" :size="28" />
              </div>
              <h2 class="result-menu-name">{{ selectedResult.name }}</h2>
              <p class="result-restaurant-name">
                <CategoryIcon name="store" :size="15" />
                <span>{{ selectedResult.restaurantName }}</span>
              </p>
              <div class="result-price-tag tabular-nums">
                {{ formatTHB(selectedResult.price) }}
              </div>
            </div>

            <div class="budget-fit-pill" :class="budgetFitStatus.fits ? 'fit-good' : 'fit-warning'">
              <i :class="budgetFitStatus.fits ? 'pi pi-check-circle' : 'pi pi-exclamation-circle'" aria-hidden="true"></i>
              <span>{{ budgetFitStatus.label }}</span>
            </div>

            <div class="result-actions-stack">
              <button
                type="button"
                class="action-btn-primary"
                @click="acceptMenu(selectedResult)"
              >
                <i class="pi pi-check" aria-hidden="true"></i>
                <span>เลือกเมนูนี้และบันทึกรายจ่าย</span>
              </button>

              <div class="secondary-actions-row">
                <button type="button" class="action-btn-reroll" @click="spinRoulette">
                  <i class="pi pi-refresh" aria-hidden="true"></i>
                  <span>สุ่มใหม่</span>
                </button>
                <button type="button" class="action-btn-browse" @click="showAllMatchingModal = true">
                  <i class="pi pi-list" aria-hidden="true"></i>
                  <span>ดูทั้งหมด ({{ eligibleMenus.length }})</span>
                </button>
              </div>
            </div>
          </div>

          <!-- Initial Pre-Spin Card -->
          <div v-else key="idle" class="pre-spin-card">
            <div class="pre-spin-graphic" aria-hidden="true">
              <CategoryIcon name="shuffle" :size="28" />
            </div>
            <h2 class="pre-spin-heading">พร้อมสุ่มมื้อกลางวัน</h2>
            <p class="pre-spin-sub">
              ระบบจะคัดเลือก 1 รายการจาก {{ eligibleMenus.length }} เมนูที่ตรงกับงบและตัวกรองของคุณ
            </p>
            <button type="button" class="big-spin-btn" @click="spinRoulette">
              <CategoryIcon name="shuffle" :size="18" />
              <span>เริ่มสุ่มเมนู</span>
            </button>
          </div>
        </Transition>
      </section>

      <!-- All Matching Menus Drawer -->
      <Transition name="sheet-slide">
        <div
          v-if="showAllMatchingModal"
          class="modal-overlay"
          @click="showAllMatchingModal = false"
          role="dialog"
          aria-modal="true"
          aria-label="เมนูที่เข้าเกณฑ์ทั้งหมด"
        >
          <div class="modal-sheet sheet-panel" @click.stop>
            <div class="sheet-top">
              <div>
                <h3 class="sheet-title">เมนูที่เข้าเกณฑ์ทั้งหมด</h3>
                <p class="sheet-sub tabular-nums">พบทั้งหมด {{ eligibleMenus.length }} รายการ</p>
              </div>
              <button
                type="button"
                class="close-btn"
                aria-label="ปิดหน้าต่าง"
                @click="showAllMatchingModal = false"
              >
                <i class="pi pi-times" aria-hidden="true"></i>
              </button>
            </div>

            <div class="menus-scroll-list">
              <button
                v-for="m in eligibleMenus"
                :key="m.id"
                type="button"
                class="modal-menu-row"
                @click="acceptMenu(m)"
              >
                <div class="modal-row-left">
                  <span
                    class="modal-icon-square"
                    :style="getCategoryStyle(m.name).style"
                  >
                    <CategoryIcon :name="getCategoryStyle(m.name).category" :size="17" />
                  </span>
                  <div class="modal-row-text">
                    <span class="modal-menu-name">{{ m.name }}</span>
                    <span class="modal-shop-name">{{ m.restaurantName }}</span>
                  </div>
                </div>
                <div class="modal-row-right">
                  <span class="modal-price tabular-nums">{{ formatTHB(m.price) }}</span>
                  <i class="pi pi-chevron-right" aria-hidden="true"></i>
                </div>
              </button>
            </div>
          </div>
        </div>
      </Transition>
    </template>
  </div>
</template>

<style scoped>
.roulette-page {
  max-width: 640px;
  margin: 0 auto;
  display: flex;
  flex-direction: column;
  gap: 1.2rem;
  padding-bottom: 2rem;
}

.roulette-header {
  display: flex;
  align-items: center;
  gap: 0.85rem;
}

.header-icon-badge {
  width: 44px;
  height: 44px;
  border-radius: 10px;
  background: var(--primary-light);
  color: var(--primary-color);
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

.page-title {
  font-size: 1.35rem;
  font-weight: 700;
  color: var(--text-main);
  margin: 0;
  letter-spacing: 0;
}

.page-sub {
  font-size: 0.84rem;
  color: var(--text-muted);
  margin: 0.15rem 0 0;
}

/* State banners */
.state-banner {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.75rem;
  padding: 1rem;
  border-radius: var(--border-radius);
  background: var(--surface-card);
}

.error-banner {
  background: var(--warning-coral-light);
  border: 1px solid rgba(200, 50, 43, 0.25);
  color: var(--warning-coral);
}

.flex-1 {
  flex: 1;
  min-width: 180px;
}

.error-title {
  margin: 0;
  font-weight: 700;
  font-size: 0.9rem;
}

.error-sub {
  margin: 0.15rem 0 0;
  font-size: 0.8rem;
  color: var(--text-muted);
}

/* Empty state */
.empty-state-card {
  background: var(--surface-card);
  border: 1px dashed var(--surface-border-strong);
  border-radius: var(--border-radius-lg);
  padding: 2.5rem 1.5rem;
  text-align: center;
  display: flex;
  flex-direction: column;
  align-items: center;
}

.empty-icon-square {
  width: 56px;
  height: 56px;
  border-radius: 14px;
  background: var(--primary-light);
  color: var(--primary-color);
  display: flex;
  align-items: center;
  justify-content: center;
  margin-bottom: 0.9rem;
}

.empty-title {
  font-size: 1.15rem;
  font-weight: 700;
  color: var(--text-main);
  margin: 0 0 0.4rem;
}

.empty-desc {
  font-size: 0.85rem;
  color: var(--text-muted);
  margin: 0 0 1.4rem;
  max-width: 340px;
  line-height: 1.5;
}

.add-menu-cta-btn {
  background: var(--primary-color);
  color: #ffffff;
  border-radius: var(--border-radius-sm);
  padding: 0.7rem 1.4rem;
  text-decoration: none;
  font-weight: 600;
  font-size: 0.9rem;
  display: inline-flex;
  align-items: center;
  gap: 0.45rem;
  min-height: 44px;
  transition: background-color var(--transition-fast);
}

.add-menu-cta-btn:hover {
  background: var(--primary-color-hover);
}

/* Filter panel */
.filter-panel {
  background: var(--surface-card);
  border: 1px solid var(--surface-border);
  border-radius: var(--border-radius-lg);
  padding: 1.25rem;
  display: flex;
  flex-direction: column;
  gap: 1rem;
  box-shadow: var(--shadow-sm);
}

.panel-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  border-bottom: 1px solid var(--surface-border);
  padding-bottom: 0.65rem;
}

.panel-title {
  font-size: 0.88rem;
  font-weight: 700;
  color: var(--text-main);
  display: inline-flex;
  align-items: center;
  gap: 0.45rem;
}

.panel-title i {
  color: var(--primary-color);
}

.matching-count {
  font-size: 0.78rem;
  font-weight: 600;
  color: var(--primary-color);
  background: var(--primary-light);
  padding: 0.2rem 0.6rem;
  border-radius: var(--border-radius-full);
}

.filter-item {
  display: flex;
  flex-direction: column;
  gap: 0.45rem;
}

.filter-label-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.filter-label {
  font-size: 0.8rem;
  font-weight: 600;
  color: var(--text-muted);
}

.budget-tag {
  font-size: 0.78rem;
  font-weight: 700;
  color: var(--primary-color);
}

.budget-presets,
.restaurant-filter-chips {
  display: flex;
  gap: 0.45rem;
  overflow-x: auto;
  padding-bottom: 0.2rem;
}

.preset-btn,
.rf-chip {
  background: var(--surface-subtle);
  border: 1px solid var(--surface-border);
  border-radius: var(--border-radius-full);
  padding: 0.35rem 0.8rem;
  font-size: 0.8rem;
  font-weight: 600;
  color: var(--text-main);
  cursor: pointer;
  white-space: nowrap;
  font-family: inherit;
  min-height: 38px;
  transition:
    background-color var(--transition-fast),
    border-color var(--transition-fast),
    color var(--transition-fast);
}

.preset-btn:hover,
.rf-chip:hover {
  background: var(--primary-light);
  border-color: var(--primary-color);
  color: var(--primary-color);
}

.btn-remaining {
  border-color: rgba(194, 132, 36, 0.45);
  background: var(--mango-light);
  color: var(--mango-dark);
}

.btn-active,
.rf-active {
  background: var(--primary-color) !important;
  border-color: var(--primary-color) !important;
  color: #ffffff !important;
}

/* Custom accessible pill switch */
.toggle-row {
  flex-direction: row;
  justify-content: space-between;
  align-items: center;
  gap: 1rem;
  padding-top: 0.75rem;
  border-top: 1px solid var(--surface-border);
}

.toggle-text {
  display: flex;
  flex-direction: column;
}

.toggle-title {
  font-size: 0.88rem;
  font-weight: 600;
  color: var(--text-main);
}

.toggle-sub {
  font-size: 0.76rem;
  color: var(--text-muted);
}

.toggle-switch {
  width: 44px;
  height: 26px;
  border-radius: var(--border-radius-full);
  border: 1px solid var(--surface-border-strong);
  background: var(--surface-subtle);
  padding: 2px;
  cursor: pointer;
  position: relative;
  flex-shrink: 0;
  transition: background-color var(--transition-fast), border-color var(--transition-fast);
}

.toggle-switch.is-checked {
  background: var(--primary-color);
  border-color: var(--primary-color);
}

.toggle-thumb {
  display: block;
  width: 20px;
  height: 20px;
  border-radius: 50%;
  background: #ffffff;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.16);
  transition: transform var(--duration-fast) var(--ease-out-expo);
}

.toggle-switch.is-checked .toggle-thumb {
  transform: translateX(18px);
}

/* No match state */
.no-match-card {
  background: var(--surface-card);
  border: 1px solid var(--surface-border);
  border-radius: var(--border-radius-lg);
  padding: 2.25rem 1.25rem;
  text-align: center;
  display: flex;
  flex-direction: column;
  align-items: center;
}

.no-match-icon {
  width: 52px;
  height: 52px;
  border-radius: 12px;
  background: var(--surface-subtle);
  color: var(--text-muted);
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 1.35rem;
  margin-bottom: 0.75rem;
}

.no-match-title {
  font-size: 1.05rem;
  font-weight: 700;
  color: var(--text-main);
  margin: 0 0 0.3rem;
}

.no-match-sub {
  font-size: 0.84rem;
  color: var(--text-muted);
  max-width: 310px;
  margin: 0 0 1.25rem;
}

.quick-fix-row {
  display: flex;
  gap: 0.5rem;
  flex-wrap: wrap;
  justify-content: center;
}

.fix-btn {
  background: var(--primary-light);
  border: 1px solid rgba(22, 62, 50, 0.3);
  color: var(--primary-color);
  border-radius: var(--border-radius-full);
  padding: 0.45rem 0.9rem;
  font-size: 0.82rem;
  font-weight: 600;
  cursor: pointer;
  min-height: 40px;
  font-family: inherit;
  transition: background-color var(--transition-fast);
}

.fix-btn:hover {
  background: rgba(22, 62, 50, 0.14);
}

.fix-clear {
  background: var(--surface-subtle);
  border-color: var(--surface-border);
  color: var(--text-muted);
}

/* Roulette stage */
.roulette-stage {
  display: flex;
  flex-direction: column;
}

.pre-spin-card,
.spinning-box,
.result-card {
  background: var(--surface-card);
  border: 1px solid var(--surface-border);
  border-radius: var(--border-radius-lg);
  padding: 2.25rem 1.5rem;
  text-align: center;
  display: flex;
  flex-direction: column;
  align-items: center;
  box-shadow: var(--shadow-sm);
}

.pre-spin-graphic {
  width: 64px;
  height: 64px;
  border-radius: 16px;
  background: var(--primary-light);
  color: var(--primary-color);
  display: flex;
  align-items: center;
  justify-content: center;
  margin-bottom: 1rem;
}

.pre-spin-heading {
  font-size: 1.2rem;
  font-weight: 700;
  color: var(--text-main);
  margin: 0 0 0.35rem;
}

.pre-spin-sub {
  font-size: 0.85rem;
  color: var(--text-muted);
  max-width: 320px;
  margin: 0 0 1.5rem;
}

.big-spin-btn {
  background-color: var(--primary-color);
  color: #ffffff;
  border: none;
  border-radius: var(--border-radius-sm);
  padding: 0.85rem 1.85rem;
  font-size: 1rem;
  font-weight: 700;
  cursor: pointer;
  display: inline-flex;
  align-items: center;
  gap: 0.55rem;
  font-family: inherit;
  box-shadow: var(--shadow-sm);
  min-height: 48px;
  transition:
    background-color var(--transition-fast),
    box-shadow var(--transition-fast),
    transform var(--duration-instant) var(--ease-out-quart);
}

.big-spin-btn:hover {
  background-color: var(--primary-color-hover);
  box-shadow: var(--shadow-md);
}

.big-spin-btn:active {
  transform: scale(0.98);
}

/* Spinning box */
.spinning-card {
  background: var(--surface-ground);
  border: 1px solid var(--surface-border);
  border-radius: var(--border-radius);
  padding: 1.5rem 1.25rem;
  width: 100%;
  max-width: 300px;
  min-height: 152px;
  display: flex;
  align-items: center;
  justify-content: center;
  overflow: hidden;
}

.ticker-inner {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 0.45rem;
  width: 100%;
}

.stage-icon-square {
  width: 48px;
  height: 48px;
  border-radius: 12px;
  display: flex;
  align-items: center;
  justify-content: center;
}

.spinning-menu-name {
  font-size: 1.15rem;
  font-weight: 700;
  color: var(--text-main);
}

.spinning-restaurant {
  font-size: 0.8rem;
  color: var(--text-muted);
}

.spin-progress-track {
  width: 100%;
  max-width: 300px;
  height: 4px;
  background: var(--surface-subtle);
  border-radius: var(--border-radius-full);
  overflow: hidden;
  margin-top: 1.15rem;
}

.spin-progress-fill {
  width: 100%;
  height: 100%;
  background: var(--primary-color);
  border-radius: var(--border-radius-full);
  transition: transform 120ms linear;
  will-change: transform;
}

.spinning-hint {
  font-size: 0.82rem;
  color: var(--text-muted);
  margin-top: 0.7rem;
}

/* Result card */
.result-card {
  border-color: rgba(22, 62, 50, 0.25);
  box-shadow: var(--shadow-md);
  padding: 1.75rem 1.5rem;
}

.result-badge-top {
  margin-bottom: 1rem;
}

.result-reason {
  display: inline-flex;
  align-items: center;
  gap: 0.4rem;
  background: var(--primary-light);
  color: var(--primary-color);
  font-size: 0.78rem;
  font-weight: 600;
  padding: 0.3rem 0.8rem;
  border-radius: var(--border-radius-full);
}

.result-body {
  display: flex;
  flex-direction: column;
  align-items: center;
  margin-bottom: 1rem;
}

.result-food-icon {
  width: 60px;
  height: 60px;
  border-radius: 14px;
  display: flex;
  align-items: center;
  justify-content: center;
  margin-bottom: 0.8rem;
}

.result-menu-name {
  font-size: 1.45rem;
  font-weight: 700;
  color: var(--text-main);
  margin: 0;
  line-height: 1.3;
}

.result-restaurant-name {
  font-size: 0.88rem;
  color: var(--text-muted);
  margin: 0.3rem 0 0.75rem;
  display: inline-flex;
  align-items: center;
  gap: 0.35rem;
}

.result-price-tag {
  font-size: 1.85rem;
  font-weight: 700;
  color: var(--primary-color);
}

.budget-fit-pill {
  display: inline-flex;
  align-items: center;
  gap: 0.4rem;
  padding: 0.45rem 0.85rem;
  border-radius: var(--border-radius-full);
  font-size: 0.82rem;
  font-weight: 600;
  margin-bottom: 1.4rem;
}

.fit-good {
  background: var(--success-light);
  color: var(--success-color);
  border: 1px solid rgba(30, 122, 76, 0.2);
}

.fit-warning {
  background: var(--mango-light);
  color: var(--mango-dark);
  border: 1px solid rgba(194, 132, 36, 0.25);
}

.result-actions-stack {
  width: 100%;
  display: flex;
  flex-direction: column;
  gap: 0.65rem;
}

.action-btn-primary {
  width: 100%;
  background: var(--primary-color);
  color: #ffffff;
  border: none;
  border-radius: var(--border-radius-sm);
  padding: 0.8rem;
  font-size: 0.96rem;
  font-weight: 700;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 0.5rem;
  font-family: inherit;
  min-height: 48px;
  transition: background-color var(--transition-fast), transform var(--duration-instant) var(--ease-out-quart);
}

.action-btn-primary:hover {
  background: var(--primary-color-hover);
}

.action-btn-primary:active {
  transform: scale(0.985);
}

.secondary-actions-row {
  display: flex;
  gap: 0.6rem;
  width: 100%;
}

.action-btn-reroll,
.action-btn-browse {
  flex: 1;
  background: var(--surface-card);
  border: 1px solid var(--surface-border);
  color: var(--text-main);
  border-radius: var(--border-radius-sm);
  padding: 0.65rem;
  font-size: 0.86rem;
  font-weight: 600;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 0.4rem;
  font-family: inherit;
  min-height: 44px;
  transition: background-color var(--transition-fast), border-color var(--transition-fast);
}

.action-btn-reroll {
  border-color: rgba(22, 62, 50, 0.28);
  background: var(--primary-light);
  color: var(--primary-color);
}

.action-btn-reroll:hover {
  background: rgba(22, 62, 50, 0.14);
}

.action-btn-browse:hover {
  background: var(--surface-hover);
  border-color: var(--surface-border-strong);
}

/* All matching modal / drawer */
.modal-overlay {
  position: fixed;
  inset: 0;
  background: rgba(18, 28, 24, 0.42);
  backdrop-filter: blur(3px);
  z-index: 100;
  display: flex;
  align-items: flex-end;
  justify-content: center;
}

.modal-sheet {
  background: var(--surface-card);
  width: 100%;
  max-width: 540px;
  max-height: 80vh;
  border-radius: 20px 20px 0 0;
  padding: 1.25rem;
  padding-bottom: max(1.5rem, env(safe-area-inset-bottom, 1.5rem));
  display: flex;
  flex-direction: column;
  box-shadow: var(--shadow-lg);
}

@media (min-width: 640px) {
  .modal-overlay {
    align-items: center;
    padding: 1rem;
  }

  .modal-sheet {
    border-radius: var(--border-radius-lg);
    padding-bottom: 1.25rem;
  }
}

.sheet-top {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 1rem;
}

.sheet-title {
  font-size: 1.08rem;
  font-weight: 700;
  color: var(--text-main);
  margin: 0;
}

.sheet-sub {
  font-size: 0.78rem;
  color: var(--text-muted);
  margin: 0.15rem 0 0;
}

.close-btn {
  background: var(--surface-subtle);
  border: 1px solid var(--surface-border);
  border-radius: 50%;
  width: 34px;
  height: 34px;
  cursor: pointer;
  color: var(--text-muted);
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 0.85rem;
  transition: background-color var(--transition-fast), color var(--transition-fast);
}

.close-btn:hover {
  background: var(--surface-hover);
  color: var(--text-main);
}

.menus-scroll-list {
  overflow-y: auto;
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
  max-height: 60vh;
}

.modal-menu-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  width: 100%;
  padding: 0.7rem 0.8rem;
  background: var(--surface-card);
  border: 1px solid var(--surface-border);
  border-radius: var(--border-radius);
  cursor: pointer;
  min-height: 54px;
  font-family: inherit;
  text-align: left;
  transition: background-color var(--transition-fast), border-color var(--transition-fast);
}

.modal-menu-row:hover {
  background: var(--surface-hover);
  border-color: var(--primary-color);
}

.modal-row-left {
  display: flex;
  align-items: center;
  gap: 0.7rem;
  min-width: 0;
}

.modal-icon-square {
  width: 36px;
  height: 36px;
  border-radius: 9px;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

.modal-row-text {
  display: flex;
  flex-direction: column;
  min-width: 0;
}

.modal-menu-name {
  font-size: 0.9rem;
  font-weight: 600;
  color: var(--text-main);
}

.modal-shop-name {
  font-size: 0.75rem;
  color: var(--text-muted);
}

.modal-row-right {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  color: var(--text-light);
  flex-shrink: 0;
}

.modal-price {
  font-size: 0.92rem;
  font-weight: 700;
  color: var(--primary-color);
}
</style>
