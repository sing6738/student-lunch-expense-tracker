<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { useToast } from 'primevue/usetoast'
import { useAuthStore } from '@/stores/auth'
import { useBudgetStore } from '@/stores/budget'
import { useExpensesStore } from '@/stores/expenses'
import { useAnalyticsStore } from '@/stores/analytics'
import { useFormat } from '@/composables/useFormat'
import { useAnimatedNumber } from '@/composables/useAnimatedNumber'
import { getCategoryMeta } from '@/utils/constants'
import { getBangkokHour } from '@/utils/date'
import CategoryIcon from '@/components/common/CategoryIcon.vue'
import Button from 'primevue/button'

const DASHBOARD_FETCH_COUNT = 20
const SYSTEM_RESTAURANT_NAMES = new Set(['สั่งของออนไลน์', 'Telegram Bot'])

const router = useRouter()
const toast = useToast()
const { formatTHB, formatNumberTH, formatDateTH, formatDateShortTH } = useFormat()
const authStore = useAuthStore()
const budgetStore = useBudgetStore()
const expensesStore = useExpensesStore()
const analyticsStore = useAnalyticsStore()

const loading = ref(true)
const budgetFailed = ref(false)
const expensesFailed = ref(false)
const analyticsFailed = ref(false)
const weeklyTrendLoaded = ref(false)
const settingBudget = ref(false)

const retryingBudget = ref(false)
const retryingExpenses = ref(false)
const retryingAnalytics = ref(false)
const syncingOffline = ref(false)

async function handleSyncOffline() {
  if (syncingOffline.value) return
  syncingOffline.value = true
  try {
    const result = await expensesStore.syncQueue()
    const synced = result?.synced ?? 0
    const remaining = result?.remaining ?? 0
    const dropped = (result as { dropped?: number })?.dropped ?? 0

    if (synced > 0 && remaining === 0 && dropped === 0) {
      toast.add({
        severity: 'success',
        summary: 'ซิงค์ข้อมูลสำเร็จ',
        detail: `ส่งรายการออฟไลน์ ${synced} รายการขึ้นระบบแล้ว`,
        life: 3500,
      })
    } else if (dropped > 0 && remaining === 0) {
      toast.add({
        severity: 'warn',
        summary: synced > 0 ? 'ซิงค์เสร็จสิ้นบางรายการ' : 'ไม่สามารถซิงค์รายการได้',
        detail:
          synced > 0
            ? `ส่งแล้ว ${synced} รายการ และนำรายการที่ไม่ถูกต้องออก ${dropped} รายการ`
            : `นำรายการที่ไม่ถูกต้องออก ${dropped} รายการ กรุณาตรวจสอบและบันทึกใหม่`,
        life: 4500,
      })
    } else if (remaining > 0) {
      toast.add({
        severity: 'warn',
        summary: 'ซิงค์ได้บางส่วน',
        detail:
          dropped > 0
            ? `ส่งแล้ว ${synced} รายการ, นำออก ${dropped} รายการ, เหลือรอส่ง ${remaining} รายการ`
            : `ส่งแล้ว ${synced} รายการ เหลือรอส่งอีก ${remaining} รายการ`,
        life: 4500,
      })
    } else {
      toast.add({
        severity: 'info',
        summary: 'ไม่มีรายการรอซิงค์',
        detail: 'ข้อมูลทั้งหมดเป็นปัจจุบันแล้ว',
        life: 2500,
      })
    }

    if (synced > 0 || dropped > 0) {
      await loadDashboardData()
    }
  } catch {
    toast.add({
      severity: 'error',
      summary: 'ซิงค์ข้อมูลไม่สำเร็จ',
      detail: 'กรุณาตรวจสอบสัญญาณอินเทอร์เน็ตแล้วลองใหม่อีกครั้ง',
      life: 3500,
    })
  } finally {
    syncingOffline.value = false
  }
}

const todayDateStr = computed(() => formatDateTH(new Date()))

const greeting = computed(() => {
  const hour = getBangkokHour()
  const name = authStore.user?.username || 'ผู้ใช้งาน'
  if (hour < 11) return `สวัสดีตอนเช้า, ${name}`
  if (hour < 14) return `ได้เวลามื้อเที่ยง, ${name}`
  if (hour < 17) return `สวัสดีตอนบ่าย, ${name}`
  return `สวัสดีตอนเย็น, ${name}`
})

async function loadDashboardData() {
  loading.value = true
  budgetFailed.value = false
  expensesFailed.value = false
  analyticsFailed.value = false

  const results = await Promise.allSettled([
    budgetStore.fetchBudgetSummary(),
    expensesStore.fetchExpenses({ per_page: DASHBOARD_FETCH_COUNT }),
    analyticsStore.fetchSummary(),
    analyticsStore.fetchTrend({ days: 7 }),
    expensesStore.refreshOfflineQueueCount(),
  ])

  if (results[0].status === 'rejected') budgetFailed.value = true
  if (results[1].status === 'rejected') expensesFailed.value = true
  if (results[2].status === 'rejected') analyticsFailed.value = true
  weeklyTrendLoaded.value = results[3].status === 'fulfilled'

  loading.value = false
}

async function retryBudget() {
  retryingBudget.value = true
  try {
    await budgetStore.fetchBudgetSummary()
    budgetFailed.value = false
  } catch {
    budgetFailed.value = true
  } finally {
    retryingBudget.value = false
  }
}

async function retryExpenses() {
  retryingExpenses.value = true
  try {
    await expensesStore.fetchExpenses({ per_page: DASHBOARD_FETCH_COUNT })
    expensesFailed.value = false
  } catch {
    expensesFailed.value = true
  } finally {
    retryingExpenses.value = false
  }
}

async function retryAnalytics() {
  if (retryingAnalytics.value) return
  retryingAnalytics.value = true
  try {
    const results = await Promise.allSettled([
      analyticsStore.fetchSummary(),
      analyticsStore.fetchTrend({ days: 7 }),
    ])
    analyticsFailed.value = results[0].status === 'rejected'
    weeklyTrendLoaded.value = results[1].status === 'fulfilled'
  } finally {
    retryingAnalytics.value = false
  }
}

onMounted(() => {
  loadDashboardData()
})

const dailyBudget = computed(() => budgetStore.summary?.daily_budget || 0)
const spentToday = computed(() => budgetStore.summary?.spent_today || 0)
const remainingToday = computed(() => {
  if (!budgetStore.summary) return 0
  return budgetStore.summary.remaining_today
})

const isOverBudget = computed(() => {
  return dailyBudget.value > 0 && spentToday.value > dailyBudget.value
})

const heroAmountTarget = computed(() => {
  if (dailyBudget.value <= 0) return spentToday.value
  return isOverBudget.value ? spentToday.value - dailyBudget.value : remainingToday.value
})

const animatedHeroAmount = useAnimatedNumber(heroAmountTarget, { duration: 460 })
const animatedSpentToday = useAnimatedNumber(spentToday, { duration: 420 })

const spentMonthTarget = computed(() => analyticsStore.summary?.spent_month ?? 0)
const totalExpensesTarget = computed(() => analyticsStore.summary?.total_expenses ?? 0)
const spentWeekTarget = computed(() => {
  if (!weeklyTrendLoaded.value || !analyticsStore.trend?.amounts) return 0
  return analyticsStore.trend.amounts.reduce((sum, val) => sum + (Number(val) || 0), 0)
})

const animatedSpentMonth = useAnimatedNumber(spentMonthTarget, { duration: 480 })
const animatedSpentWeek = useAnimatedNumber(spentWeekTarget, { duration: 440 })
const animatedTotalExpenses = useAnimatedNumber(totalExpensesTarget, { duration: 400 })

const budgetUsagePercent = computed(() => {
  if (dailyBudget.value <= 0) return 0
  return Math.min(Math.round((spentToday.value / dailyBudget.value) * 100), 100)
})

const budgetRawPercent = computed(() => {
  if (dailyBudget.value <= 0) return 0
  return Math.round((spentToday.value / dailyBudget.value) * 100)
})

const isNearLimit = computed(() => {
  return budgetRawPercent.value >= 80 && budgetRawPercent.value < 100
})

const statusLabel = computed(() => {
  if (dailyBudget.value <= 0) return 'ยังไม่กำหนดงบ'
  if (isOverBudget.value) return 'เกินงบ'
  if (isNearLimit.value) return 'ใกล้เต็มงบ'
  return 'ปกติ'
})

const statusBadgeClass = computed(() => {
  if (dailyBudget.value <= 0) return 'badge-neutral'
  if (isOverBudget.value) return 'badge-danger'
  if (isNearLimit.value) return 'badge-mango'
  return 'badge-success'
})

const budgetFeedback = computed(() => {
  if (dailyBudget.value <= 0) {
    return 'ยังไม่ได้กำหนดงบประมาณรายวัน เลือกเป้าหมายเริ่มต้นด้านล่าง'
  }
  if (isOverBudget.value) {
    const overAmount = spentToday.value - dailyBudget.value
    return `ใช้จ่ายเกินงบรายวัน ${formatTHB(overAmount)}`
  }
  if (isNearLimit.value) {
    return `ใช้ไป ${budgetRawPercent.value}% ของงบรายวัน ควรเลือกเมนูประหยัดสำหรับมื้อถัดไป`
  }
  return `คงเหลือใช้ได้อีก ${formatTHB(remainingToday.value)} อยู่ในเกณฑ์ตามแผน`
})

const wishlistName = computed(() => authStore.user?.wishlist_name?.trim() || '')
const wishlistPrice = computed(() => {
  const price = Number(authStore.user?.wishlist_price)
  return Number.isFinite(price) && price > 0 ? price : 0
})
const hasWishlist = computed(() => Boolean(wishlistName.value && wishlistPrice.value > 0))
const todaySavings = computed(() => {
  if (dailyBudget.value <= 0) return 0
  return Math.max(0, remainingToday.value)
})
const animatedTodaySavings = useAnimatedNumber(todaySavings, { duration: 420 })
const wishlistPercent = computed(() => {
  if (!hasWishlist.value || wishlistPrice.value <= 0) return 0
  return Math.min(100, (todaySavings.value / wishlistPrice.value) * 100)
})
const wishlistPercentLabel = computed(() => {
  if (wishlistPercent.value <= 0) return '0%'
  if (wishlistPercent.value < 1) return `${wishlistPercent.value.toFixed(1)}%`
  return `${Math.round(wishlistPercent.value)}%`
})
const wishlistRemaining = computed(() => Math.max(0, wishlistPrice.value - todaySavings.value))

function getCategoryColor(cat?: string): string {
  const meta = getCategoryMeta(cat)
  // Keep Dashboard strictly inside the Warm Alabaster / Deep Forest / Mango / Coral / Slate palette
  if (meta.key === 'online') return '#8C5B10'
  return meta.color
}

async function handleQuickSetBudget(amount: number) {
  if (settingBudget.value) return
  settingBudget.value = true
  try {
    // budgetStore.updateBudget already refetches the summary once
    await budgetStore.updateBudget(amount)
    budgetFailed.value = false
    toast.add({
      severity: 'success',
      summary: 'ตั้งงบประมาณเรียบร้อย',
      detail: `กำหนดงบรายวันเป็น ${formatTHB(amount)} แล้ว`,
      life: 2800,
    })
  } catch {
    toast.add({
      severity: 'error',
      summary: 'ตั้งงบประมาณไม่สำเร็จ',
      detail: budgetStore.error || 'กรุณาลองใหม่อีกครั้ง',
      life: 3500,
    })
  } finally {
    settingBudget.value = false
  }
}

const recentExpenses = computed(() => expensesStore.expenses.slice(0, 6))

const quickReorderItems = computed(() => {
  const map = new Map<
    string,
    {
      key: string
      menuName: string
      restaurantName: string
      restaurantId: number
      menuId: number
      price: number
      category: string
      count: number
      latestIndex: number
    }
  >()

  expensesStore.expenses.forEach((exp, index) => {
    if (!exp.menu || !exp.menu_id) return
    if (exp.amount <= 0) return
    const categoryKey = getCategoryMeta(exp.category).key
    if (exp.category === 'online' || categoryKey === 'online') return
    const restaurantName = exp.restaurant?.name?.trim() || ''
    if (SYSTEM_RESTAURANT_NAMES.has(restaurantName)) return

    const key = `${exp.restaurant_id}-${exp.menu_id}`
    const existing = map.get(key)
    if (existing) {
      existing.count += 1
    } else {
      map.set(key, {
        key,
        menuName: exp.menu.name,
        restaurantName: restaurantName || 'ร้านประจำ',
        restaurantId: exp.restaurant_id,
        menuId: exp.menu_id,
        price: exp.amount,
        category: categoryKey,
        count: 1,
        latestIndex: index,
      })
    }
  })

  return Array.from(map.values())
    .sort((a, b) => b.count - a.count || a.latestIndex - b.latestIndex)
    .slice(0, 3)
})

function quickAdd(item: { restaurantId: number; menuId: number; price: number; category: string }) {
  router.push({
    path: '/expenses/add',
    query: {
      restaurant_id: item.restaurantId,
      menu_id: item.menuId,
      price: item.price,
      category: item.category,
    },
  })
}
</script>

<template>
  <div class="today-dashboard">
    <!-- Header Greeting & Date -->
    <section class="dashboard-greeting stagger-enter" style="--stagger: 0">
      <div class="greeting-content">
        <h1 class="greeting-title">{{ greeting }}</h1>
        <p class="greeting-date">
          <i class="pi pi-calendar" aria-hidden="true"></i>
          <span>{{ todayDateStr }}</span>
        </p>
      </div>
    </section>

    <!-- Offline Pending Queue Banner -->
    <div v-if="expensesStore.offlineQueueCount > 0" class="state-card offline-banner">
      <div class="state-row-left">
        <i class="pi pi-cloud-upload state-icon-mango" aria-hidden="true"></i>
        <div class="state-text">
          <p class="state-title-mango">มี {{ expensesStore.offlineQueueCount }} รายการรอซิงค์</p>
          <p class="state-sub">บันทึกแบบออฟไลน์ไว้แล้ว กดซิงค์เมื่อมีสัญญาณอินเทอร์เน็ต</p>
        </div>
      </div>
      <Button
        label="ซิงค์เลย"
        icon="pi pi-sync"
        size="small"
        :loading="syncingOffline"
        class="p-button-outlined"
        @click="handleSyncOffline"
      />
    </div>

    <!-- Global Network Failure -->
    <div v-if="budgetFailed && expensesFailed" class="state-card error-card">
      <div class="state-row-left">
        <i class="pi pi-wifi state-icon-coral" aria-hidden="true"></i>
        <div class="state-text">
          <p class="state-title-coral">ไม่สามารถเชื่อมต่อข้อมูลได้</p>
          <p class="state-sub">เครือข่ายขัดข้อง กรุณาตรวจสอบสัญญาณอินเทอร์เน็ตแล้วลองใหม่</p>
        </div>
      </div>
      <Button
        label="โหลดใหม่ทั้งหมด"
        icon="pi pi-refresh"
        size="small"
        class="p-button-outlined"
        @click="loadDashboardData"
      />
    </div>

    <!-- Skeleton Loading State -->
    <div
      v-if="loading && !budgetStore.summary"
      class="dashboard-grid skeleton-grid"
      aria-label="กำลังโหลดข้อมูล"
    >
      <div class="col-main">
        <div class="skeleton skeleton-budget-card"></div>
        <div class="skeleton skeleton-list-card"></div>
      </div>
      <div class="col-rail">
        <div class="skeleton skeleton-action-card"></div>
        <div class="skeleton skeleton-action-card"></div>
      </div>
    </div>

    <!-- Responsive 2-column Desktop / 1-column Mobile Grid -->
    <div v-else class="dashboard-grid">
      <!-- Primary Today Budget Card -->
      <section
        v-if="budgetFailed && !budgetStore.summary"
        class="area-budget today-budget-card localized-error-card stagger-enter"
        style="--stagger: 1"
      >
        <div class="state-row">
          <div class="state-row-left">
            <i class="pi pi-exclamation-circle state-icon-coral" aria-hidden="true"></i>
            <div class="state-text">
              <h3 class="state-title-main">ไม่สามารถโหลดข้อมูลงบประมาณได้</h3>
              <p class="state-sub">สัญญาณขัดข้อง ไม่สามารถดึงงบคงเหลือวันนี้ได้</p>
            </div>
          </div>
          <Button
            label="ลองใหม่"
            icon="pi pi-refresh"
            size="small"
            :loading="retryingBudget"
            class="p-button-outlined"
            @click="retryBudget"
          />
        </div>
      </section>

      <section
        v-else
        class="area-budget today-budget-card stagger-enter"
        :class="{ 'is-over': isOverBudget, 'is-near': isNearLimit }"
        style="--stagger: 1"
      >
        <div class="card-header-bar">
          <div class="card-label-group">
            <span class="card-label">งบประมาณวันนี้</span>
            <span class="badge" :class="statusBadgeClass">{{ statusLabel }}</span>
          </div>
          <router-link
            to="/budget"
            class="edit-budget-btn"
            :aria-label="dailyBudget > 0 ? 'แก้ไขงบรายวัน' : 'ตั้งเป้าหมายงบรายวัน'"
          >
            <span class="budget-target-pill tabular-nums">
              {{ dailyBudget > 0 ? `เป้าหมาย ${formatTHB(dailyBudget)}` : 'ตั้งเป้าหมาย' }}
            </span>
            <i class="pi pi-pencil" aria-hidden="true"></i>
          </router-link>
        </div>

        <div class="budget-figures">
          <div class="remaining-group">
            <span class="figure-label">
              {{ dailyBudget <= 0 ? 'ใช้จ่ายวันนี้' : isOverBudget ? 'เกินงบรายวัน' : 'ยอดคงเหลือวันนี้' }}
            </span>
            <div
              class="figure-amount tabular-nums"
              :class="dailyBudget > 0 && isOverBudget ? 'text-coral' : 'text-primary'"
            >
              {{ dailyBudget <= 0 ? formatTHB(animatedSpentToday) : formatTHB(animatedHeroAmount) }}
            </div>
          </div>

          <div v-if="dailyBudget > 0" class="spent-badge">
            <span class="spent-label">ใช้ไปแล้ว</span>
            <span class="spent-value tabular-nums">{{ formatTHB(animatedSpentToday) }}</span>
          </div>
        </div>

        <div class="progress-section" v-if="dailyBudget > 0">
          <div class="progress-track">
            <div
              class="progress-fill"
              :class="{ 'fill-over': isOverBudget, 'fill-near': isNearLimit, 'fill-good': !isOverBudget && !isNearLimit }"
              :style="{ transform: `translate3d(${budgetUsagePercent - 100}%, 0, 0)` }"
            ></div>
          </div>
          <div class="progress-labels tabular-nums">
            <span>0%</span>
            <span class="usage-text">ใช้ไป {{ budgetRawPercent }}%</span>
            <span>100%</span>
          </div>
        </div>

        <div
          class="feedback-banner"
          :class="{ 'feedback-over': isOverBudget, 'feedback-near': isNearLimit, 'feedback-good': !isOverBudget && !isNearLimit }"
        >
          <i
            class="feedback-icon"
            :class="isOverBudget ? 'pi pi-exclamation-circle' : (isNearLimit ? 'pi pi-clock' : 'pi pi-check-circle')"
            aria-hidden="true"
          ></i>
          <span class="feedback-text">{{ budgetFeedback }}</span>
        </div>

        <!-- Compact Wishlist Progress Strip (hairline divider, no nested card box) -->
        <router-link
          v-if="hasWishlist"
          to="/profile"
          class="wishlist-strip"
          :aria-label="`เป้าหมาย ${wishlistName}`"
        >
          <div class="wishlist-row-top">
            <span class="wishlist-title-wrap">
              <i class="pi pi-bookmark wishlist-icon" aria-hidden="true"></i>
              <span class="wishlist-name">{{ wishlistName }}</span>
            </span>
            <span class="wishlist-numbers tabular-nums">
              <template v-if="dailyBudget > 0">
                {{ formatTHB(animatedTodaySavings) }} / {{ formatTHB(wishlistPrice) }}
              </template>
              <template v-else>
                เป้าหมาย {{ formatTHB(wishlistPrice) }}
              </template>
            </span>
          </div>
          <div v-if="dailyBudget > 0" class="wishlist-track" aria-hidden="true">
            <div
              class="wishlist-fill"
              :style="{ transform: `translate3d(${wishlistPercent - 100}%, 0, 0)` }"
            ></div>
          </div>
          <div class="wishlist-meta tabular-nums">
            <span v-if="dailyBudget <= 0">ตั้งงบรายวันเพื่อคำนวณเงินออมวันนี้</span>
            <span v-else-if="todaySavings >= wishlistPrice">งบคงเหลือวันนี้เพียงพอสำหรับเป้าหมายนี้แล้ว</span>
            <span v-else-if="todaySavings > 0">
              ออมได้วันนี้ {{ wishlistPercentLabel }} ของเป้าหมาย · ขาดอีก {{ formatTHB(wishlistRemaining) }}
            </span>
            <span v-else>วันนี้ยังไม่มีงบคงเหลือสำหรับออม</span>
            <span class="wishlist-edit-hint">จัดการ</span>
          </div>
        </router-link>

        <div v-if="dailyBudget <= 0" class="setup-budget-box">
          <p class="setup-title">กำหนดงบประมาณรายวันเริ่มต้น</p>
          <div class="preset-buttons">
            <button
              type="button"
              class="preset-chip tabular-nums"
              :disabled="settingBudget"
              @click="handleQuickSetBudget(50)"
            >
              ฿50 / วัน
            </button>
            <button
              type="button"
              class="preset-chip chip-popular tabular-nums"
              :disabled="settingBudget"
              @click="handleQuickSetBudget(60)"
            >
              ฿60 (แนะนำ)
            </button>
            <button
              type="button"
              class="preset-chip tabular-nums"
              :disabled="settingBudget"
              @click="handleQuickSetBudget(80)"
            >
              ฿80 / วัน
            </button>
          </div>
        </div>
      </section>

      <!-- Right Rail: Primary & Secondary Actions -->
      <section class="area-actions main-actions-grid stagger-enter" style="--stagger: 2">
        <router-link to="/expenses/add" class="cta-primary-btn" aria-label="บันทึกมื้อกลางวันทันที">
          <div class="cta-icon-wrap">
            <i class="pi pi-plus" aria-hidden="true"></i>
          </div>
          <div class="cta-content">
            <span class="cta-title">บันทึกมื้อกลางวัน</span>
            <span class="cta-desc">บันทึกค่าอาหารและคำนวณงบคงเหลือทันที</span>
          </div>
          <i class="pi pi-chevron-right cta-arrow" aria-hidden="true"></i>
        </router-link>

        <router-link to="/what-to-eat" class="cta-roulette-btn" aria-label="สุ่มเมนูอาหารวันนี้">
          <div class="cta-roulette-badge">
            <CategoryIcon name="shuffle" :size="19" />
          </div>
          <div class="cta-content">
            <span class="cta-roulette-title">สุ่มเมนูอาหาร</span>
            <span class="cta-desc-muted">คัดเลือกเมนูจากร้านในระบบตามงบคงเหลือ</span>
          </div>
          <i class="pi pi-chevron-right cta-arrow-muted" aria-hidden="true"></i>
        </router-link>
      </section>

      <!-- Frequent Re-order Items -->
      <section v-if="quickReorderItems.length > 0" class="area-reorder quick-reorder-section stagger-enter" style="--stagger: 3">
        <div class="section-title-row">
          <h2 class="section-title-text">รายการที่สั่งประจำ</h2>
        </div>
        <TransitionGroup name="list-motion" tag="div" class="reorder-list">
          <button
            v-for="item in quickReorderItems"
            :key="item.key"
            type="button"
            class="reorder-chip-card"
            @click="quickAdd(item)"
          >
            <span
              class="category-icon-box"
              :style="{
                backgroundColor: getCategoryColor(item.category) + '14',
                color: getCategoryColor(item.category),
              }"
            >
              <CategoryIcon :name="item.category" :size="18" />
            </span>
            <div class="reorder-chip-info">
              <span class="reorder-menu-name">{{ item.menuName }}</span>
              <span class="reorder-shop-name">
                {{ item.restaurantName }}<template v-if="item.count > 1"> · {{ item.count }} ครั้ง</template>
              </span>
            </div>
            <span class="reorder-price tabular-nums">{{ formatTHB(item.price) }}</span>
          </button>
        </TransitionGroup>
      </section>

      <!-- Recent Transactions -->
      <section class="area-recent recent-expenses-section stagger-enter" style="--stagger: 3">
        <div class="section-title-row">
          <h2 class="section-title-text">รายการล่าสุด</h2>
          <router-link v-if="recentExpenses.length > 0" to="/history" class="see-all-link">
            <span>ดูทั้งหมด</span>
            <i class="pi pi-angle-right" aria-hidden="true"></i>
          </router-link>
        </div>

        <div v-if="expensesFailed && recentExpenses.length === 0" class="state-card error-card">
          <div class="state-row-left">
            <i class="pi pi-exclamation-triangle state-icon-coral" aria-hidden="true"></i>
            <div class="state-text">
              <p class="state-title-coral">ไม่สามารถโหลดรายการล่าสุดได้</p>
              <p class="state-sub">เกิดข้อผิดพลาดในการดึงข้อมูลจากเซิร์ฟเวอร์</p>
            </div>
          </div>
          <Button
            label="ลองใหม่"
            icon="pi pi-refresh"
            size="small"
            :loading="retryingExpenses"
            class="p-button-outlined"
            @click="retryExpenses"
          />
        </div>

        <div v-else-if="recentExpenses.length === 0" class="empty-expense-box">
          <div class="empty-icon-square" aria-hidden="true">
            <CategoryIcon name="utensils" :size="24" />
          </div>
          <h3 class="empty-heading">ยังไม่มีรายการบันทึกสำหรับวันนี้</h3>
          <p class="empty-sub">เริ่มต้นบันทึกรายจ่ายมื้อแรกเพื่อติดตามงบประมาณของคุณ</p>
          <router-link to="/expenses/add" class="empty-cta-btn">
            <i class="pi pi-plus" aria-hidden="true"></i>
            <span>บันทึกรายการแรก</span>
          </router-link>
        </div>

        <TransitionGroup v-else name="list-motion" tag="div" class="expenses-compact-list">
          <button
            v-for="exp in recentExpenses"
            :key="exp.id"
            type="button"
            class="compact-expense-item"
            @click="router.push(`/expenses/${exp.id}/edit`)"
          >
            <span
              class="category-icon-box"
              :style="{
                backgroundColor: getCategoryColor(exp.category) + '14',
                color: getCategoryColor(exp.category),
              }"
            >
              <CategoryIcon :name="getCategoryMeta(exp.category).key" :size="18" />
            </span>
            <div class="item-details">
              <span class="item-menu-name">{{ exp.menu?.name || 'มื้ออาหาร' }}</span>
              <div class="item-meta">
                <span class="item-restaurant">{{ exp.restaurant?.name || 'โรงอาหาร' }}</span>
                <span class="meta-dot" aria-hidden="true">·</span>
                <span class="item-date">{{ formatDateShortTH(exp.date) }}</span>
              </div>
            </div>
            <div class="item-amount-wrap">
              <span class="item-amount tabular-nums">{{ exp.amount > 0 ? '-' + formatTHB(exp.amount) : formatTHB(0) }}</span>
            </div>
          </button>
        </TransitionGroup>
      </section>

      <!-- Secondary Monthly Summary / Retry Card -->
      <section v-if="analyticsFailed" class="area-monthly state-card error-card stagger-enter" style="--stagger: 4">
        <div class="state-row-left">
          <i class="pi pi-chart-pie state-icon-coral" aria-hidden="true"></i>
          <div class="state-text">
            <p class="state-title-coral">ไม่สามารถโหลดสรุปยอดเดือนนี้ได้</p>
            <p class="state-sub">กดลองใหม่เพื่อดึงข้อมูลสถิติการใช้จ่ายล่าสุด</p>
          </div>
        </div>
        <Button
          label="ลองใหม่"
          icon="pi pi-refresh"
          size="small"
          :loading="retryingAnalytics"
          class="p-button-outlined"
          @click="retryAnalytics"
        />
      </section>

      <section v-else-if="analyticsStore.summary" class="area-monthly secondary-monthly-pill stagger-enter" style="--stagger: 4">
        <div class="pill-left">
          <div class="pill-icon-wrap" aria-hidden="true">
            <i class="pi pi-chart-pie"></i>
          </div>
          <div class="pill-text">
            <span class="pill-label">ยอดสะสมเดือนนี้</span>
            <span class="pill-value tabular-nums">{{ formatTHB(animatedSpentMonth) }}</span>
            <div class="pill-meta tabular-nums">
              <template v-if="weeklyTrendLoaded">
                <span>7 วันล่าสุด {{ formatTHB(animatedSpentWeek) }}</span>
                <span class="meta-dot" aria-hidden="true">·</span>
              </template>
              <span>ทั้งหมด {{ formatNumberTH(Math.round(animatedTotalExpenses)) }} รายการ</span>
            </div>
          </div>
        </div>
        <router-link to="/analytics" class="pill-link">
          <span>ดูสถิติ</span>
          <i class="pi pi-arrow-right" aria-hidden="true"></i>
        </router-link>
      </section>
    </div>
  </div>
</template>

<style scoped>
.today-dashboard {
  display: flex;
  flex-direction: column;
  gap: 1.25rem;
  width: 100%;
  min-width: 0;
  max-width: 1040px;
  margin: 0 auto;
}

/* Greeting */
.dashboard-greeting {
  padding: 0.25rem 0.1rem 0;
}

.greeting-title {
  font-size: 1.4rem;
  font-weight: 700;
  color: var(--text-main);
  margin: 0;
  line-height: 1.3;
  letter-spacing: 0;
}

.greeting-date {
  font-size: 0.85rem;
  color: var(--text-muted);
  margin: 0.25rem 0 0;
  display: flex;
  align-items: center;
  gap: 0.4rem;
}

/* Responsive Dashboard Grid */
.dashboard-grid {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: 1.15rem;
  min-width: 0;
}

.skeleton-grid .col-main,
.skeleton-grid .col-rail {
  display: flex;
  flex-direction: column;
  gap: 1rem;
}

@media (min-width: 860px) {
  .dashboard-grid {
    grid-template-columns: minmax(0, 1.35fr) minmax(0, 0.95fr);
    grid-template-areas:
      'budget actions'
      'recent reorder'
      'recent monthly';
    align-items: start;
    gap: 1.25rem;
  }

  .area-budget {
    grid-area: budget;
  }

  .area-actions {
    grid-area: actions;
  }

  .area-reorder {
    grid-area: reorder;
  }

  .area-recent {
    grid-area: recent;
  }

  .area-monthly {
    grid-area: monthly;
  }

  .skeleton-grid {
    grid-template-areas: none;
  }
}

/* Primary Today Budget Card */
.today-budget-card {
  background: var(--surface-card);
  border-radius: var(--border-radius-lg);
  padding: 1.35rem;
  border: 1px solid var(--surface-border);
  box-shadow: var(--shadow-sm);
  position: relative;
  transition: border-color var(--transition-base), box-shadow var(--transition-base);
}

.localized-error-card {
  border-color: rgba(200, 50, 43, 0.35);
  background: var(--warning-coral-light);
}

.today-budget-card.is-over {
  border-color: rgba(200, 50, 43, 0.3);
}

.today-budget-card.is-near {
  border-color: rgba(194, 132, 36, 0.35);
}

.card-header-bar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  flex-wrap: wrap;
  gap: 0.5rem;
  margin-bottom: 1rem;
}

.card-label-group {
  display: flex;
  align-items: center;
  gap: 0.55rem;
}

.card-label {
  font-size: 0.9rem;
  font-weight: 600;
  color: var(--text-muted);
  letter-spacing: 0;
}

.edit-budget-btn {
  display: inline-flex;
  align-items: center;
  gap: 0.35rem;
  text-decoration: none;
  color: var(--text-muted);
  font-size: 0.78rem;
  font-weight: 600;
  padding: 0.3rem 0.65rem;
  border-radius: var(--border-radius-full);
  background: var(--surface-subtle);
  border: 1px solid transparent;
  min-height: 30px;
  transition: background-color var(--transition-fast), color var(--transition-fast), border-color var(--transition-fast);
}

.edit-budget-btn:hover {
  color: var(--primary-color);
  background: var(--primary-light);
  border-color: rgba(22, 62, 50, 0.16);
}

.edit-budget-btn i {
  font-size: 0.7rem;
}

.budget-figures {
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  align-items: flex-end;
  gap: 0.75rem 1rem;
  margin-bottom: 1.15rem;
}

.remaining-group {
  display: flex;
  flex-direction: column;
}

.figure-label {
  font-size: 0.82rem;
  color: var(--text-muted);
  font-weight: 500;
}

.figure-amount {
  font-size: 2.3rem;
  font-weight: 700;
  line-height: 1.1;
  margin-top: 0.2rem;
}

.text-primary {
  color: var(--primary-color);
}

.text-coral {
  color: var(--warning-coral);
}

.spent-badge {
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  background: var(--surface-subtle);
  padding: 0.45rem 0.8rem;
  border-radius: var(--border-radius-sm);
}

.spent-label {
  font-size: 0.72rem;
  color: var(--text-muted);
}

.spent-value {
  font-size: 1.02rem;
  font-weight: 700;
  color: var(--text-main);
}

/* Progress bar */
.progress-section {
  margin-bottom: 0.95rem;
}

.progress-track {
  width: 100%;
  height: 8px;
  background-color: var(--surface-subtle);
  border-radius: var(--border-radius-full);
  overflow: hidden;
}

.progress-fill {
  width: 100%;
  height: 100%;
  border-radius: var(--border-radius-full);
  transition: transform 520ms var(--ease-out-expo), background-color 260ms ease;
  will-change: transform;
}

.fill-good {
  background-color: var(--primary-color);
}

.fill-near {
  background-color: var(--mango-accent);
}

.fill-over {
  background-color: var(--warning-coral);
}

.progress-labels {
  display: flex;
  justify-content: space-between;
  font-size: 0.72rem;
  color: var(--text-light);
  margin-top: 0.35rem;
  font-weight: 500;
}

.usage-text {
  color: var(--text-muted);
  font-weight: 600;
}

/* Feedback banner */
.feedback-banner {
  display: flex;
  align-items: center;
  gap: 0.6rem;
  padding: 0.7rem 0.85rem;
  border-radius: var(--border-radius-sm);
  font-size: 0.84rem;
  font-weight: 500;
  line-height: 1.4;
}

.feedback-good {
  background-color: var(--success-light);
  color: var(--success-color);
  border: 1px solid rgba(30, 122, 76, 0.16);
}

.feedback-near {
  background-color: var(--mango-light);
  color: var(--mango-dark);
  border: 1px solid rgba(194, 132, 36, 0.25);
}

.feedback-over {
  background-color: var(--warning-coral-light);
  color: var(--warning-coral);
  border: 1px solid rgba(200, 50, 43, 0.2);
}

.feedback-icon {
  font-size: 1rem;
  flex-shrink: 0;
}

/* Compact Wishlist Progress Strip (hairline only, zero nested card box) */
.wishlist-strip {
  display: flex;
  flex-direction: column;
  gap: 0.45rem;
  margin-top: 0.95rem;
  padding: 0.85rem 0.25rem 0.15rem;
  border-top: 1px solid var(--surface-border);
  border-radius: 0 0 var(--border-radius-sm) var(--border-radius-sm);
  text-decoration: none;
  color: inherit;
  min-width: 0;
  transition: background-color var(--transition-fast), transform var(--duration-instant) var(--ease-out-quart);
}

.wishlist-strip:hover {
  background-color: var(--surface-subtle);
}

.wishlist-strip:active {
  transform: scale(0.985);
}

.wishlist-row-top {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 0.65rem;
  min-width: 0;
}

.wishlist-title-wrap {
  display: inline-flex;
  align-items: center;
  gap: 0.4rem;
  min-width: 0;
  flex: 1;
}

.wishlist-icon {
  font-size: 0.82rem;
  color: var(--mango-dark);
  flex-shrink: 0;
}

.wishlist-name {
  font-size: 0.84rem;
  font-weight: 600;
  color: var(--text-main);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.wishlist-numbers {
  font-size: 0.78rem;
  font-weight: 600;
  color: var(--primary-color);
  flex-shrink: 0;
}

.wishlist-track {
  width: 100%;
  height: 5px;
  background-color: var(--surface-subtle);
  border-radius: var(--border-radius-full);
  overflow: hidden;
}

.wishlist-fill {
  width: 100%;
  height: 100%;
  border-radius: var(--border-radius-full);
  background-color: var(--mango-accent);
  transition: transform 520ms var(--ease-out-expo);
  will-change: transform;
}

.wishlist-meta {
  display: flex;
  justify-content: space-between;
  align-items: center;
  flex-wrap: wrap;
  gap: 0.25rem 0.65rem;
  font-size: 0.74rem;
  color: var(--text-muted);
}

.wishlist-edit-hint {
  font-weight: 600;
  color: var(--primary-color);
  flex-shrink: 0;
}

/* Setup budget box */
.setup-budget-box {
  margin-top: 1rem;
  padding-top: 0.9rem;
  border-top: 1px solid var(--surface-border);
}

.setup-title {
  font-size: 0.84rem;
  font-weight: 600;
  color: var(--text-main);
  margin: 0 0 0.55rem;
}

.preset-buttons {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
}

.preset-chip {
  flex: 1;
  background: var(--surface-subtle);
  border: 1px solid var(--surface-border);
  padding: 0.5rem;
  border-radius: var(--border-radius-sm);
  font-size: 0.82rem;
  font-weight: 600;
  color: var(--text-main);
  cursor: pointer;
  font-family: inherit;
  min-height: 44px;
  transition: background-color var(--transition-fast), border-color var(--transition-fast), color var(--transition-fast), transform var(--duration-instant) var(--ease-out-quart);
}

.preset-chip:hover {
  border-color: var(--primary-color);
  background: var(--primary-light);
  color: var(--primary-color);
}

.preset-chip:active {
  transform: scale(0.985);
}

.chip-popular {
  background: var(--primary-light);
  border-color: rgba(22, 62, 50, 0.35);
  color: var(--primary-color);
}

/* Action Cards */
.main-actions-grid {
  display: flex;
  flex-direction: column;
  gap: 0.75rem;
}

.cta-primary-btn {
  display: flex;
  align-items: center;
  gap: 0.9rem;
  background-color: var(--primary-color);
  color: #ffffff;
  padding: 1rem 1.2rem;
  border-radius: var(--border-radius);
  text-decoration: none;
  box-shadow: var(--shadow-sm);
  border: 1px solid var(--primary-color);
  transition:
    background-color var(--transition-fast),
    box-shadow var(--transition-fast),
    transform var(--duration-instant) var(--ease-out-quart);
  min-height: 68px;
}

.cta-primary-btn:hover {
  background-color: var(--primary-color-hover);
  box-shadow: var(--shadow-md);
  transform: translateY(-1px);
}

.cta-primary-btn:active {
  transform: scale(0.985);
}

.cta-icon-wrap {
  width: 40px;
  height: 40px;
  border-radius: 10px;
  background-color: rgba(255, 255, 255, 0.14);
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  font-size: 1.05rem;
}

.cta-content {
  flex: 1;
  display: flex;
  flex-direction: column;
  min-width: 0;
}

.cta-title {
  font-size: 1.02rem;
  font-weight: 700;
  letter-spacing: 0;
}

.cta-desc {
  font-size: 0.78rem;
  color: rgba(255, 255, 255, 0.8);
}

.cta-arrow {
  font-size: 0.9rem;
  opacity: 0.75;
}

.cta-roulette-btn {
  display: flex;
  align-items: center;
  gap: 0.9rem;
  background: var(--surface-card);
  border: 1px solid var(--surface-border);
  color: var(--text-main);
  padding: 0.95rem 1.2rem;
  border-radius: var(--border-radius);
  text-decoration: none;
  box-shadow: var(--shadow-sm);
  transition:
    border-color var(--transition-fast),
    background-color var(--transition-fast),
    box-shadow var(--transition-fast),
    transform var(--duration-instant) var(--ease-out-quart);
  min-height: 64px;
}

.cta-roulette-btn:hover {
  border-color: var(--surface-border-strong);
  box-shadow: var(--shadow-md);
  transform: translateY(-1px);
}

.cta-roulette-btn:active {
  transform: scale(0.985);
}

.cta-roulette-badge {
  width: 40px;
  height: 40px;
  border-radius: 10px;
  background-color: var(--mango-light);
  color: var(--mango-dark);
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

.cta-roulette-title {
  font-size: 0.98rem;
  font-weight: 700;
  color: var(--text-main);
}

.cta-desc-muted {
  font-size: 0.78rem;
  color: var(--text-muted);
}

.cta-arrow-muted {
  font-size: 0.9rem;
  color: var(--text-light);
}

/* Quick Re-Order Section */
.quick-reorder-section,
.recent-expenses-section {
  display: flex;
  flex-direction: column;
  gap: 0.65rem;
  min-width: 0;
}

.section-title-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 0 0.1rem;
}

.section-title-text {
  font-size: 0.95rem;
  font-weight: 700;
  color: var(--text-main);
  margin: 0;
  letter-spacing: 0;
}

.reorder-list {
  display: flex;
  gap: 0.6rem;
  overflow-x: auto;
  max-width: 100%;
  min-width: 0;
  padding-bottom: 0.25rem;
  -webkit-overflow-scrolling: touch;
}

@media (min-width: 860px) {
  .reorder-list {
    flex-direction: column;
    overflow-x: visible;
    padding-bottom: 0;
  }
}

.reorder-chip-card {
  display: flex;
  align-items: center;
  gap: 0.7rem;
  background: var(--surface-card);
  border: 1px solid var(--surface-border);
  border-radius: var(--border-radius);
  padding: 0.65rem 0.85rem;
  cursor: pointer;
  white-space: nowrap;
  flex-shrink: 0;
  min-height: 54px;
  font-family: inherit;
  text-align: left;
  box-shadow: var(--shadow-xs);
  transition:
    border-color var(--transition-fast),
    background-color var(--transition-fast),
    box-shadow var(--transition-fast),
    transform var(--duration-instant) var(--ease-out-quart);
}

.reorder-chip-card:hover {
  border-color: var(--primary-color);
  background: var(--primary-light);
}

.reorder-chip-card:active {
  transform: scale(0.985);
}

.category-icon-box {
  width: 38px;
  height: 38px;
  border-radius: 10px;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

.reorder-chip-info {
  display: flex;
  flex-direction: column;
  flex: 1;
  min-width: 0;
}

.reorder-menu-name {
  font-size: 0.86rem;
  font-weight: 600;
  color: var(--text-main);
  max-width: 150px;
  overflow: hidden;
  text-overflow: ellipsis;
}

.reorder-shop-name {
  font-size: 0.74rem;
  color: var(--text-muted);
  max-width: 150px;
  overflow: hidden;
  text-overflow: ellipsis;
}

@media (min-width: 860px) {
  .reorder-menu-name,
  .reorder-shop-name {
    max-width: none;
  }
}

.reorder-price {
  font-size: 0.86rem;
  font-weight: 700;
  color: var(--primary-color);
  margin-left: 0.35rem;
  flex-shrink: 0;
}

/* Recent expenses */
.see-all-link {
  font-size: 0.82rem;
  font-weight: 600;
  color: var(--primary-color);
  text-decoration: none;
  display: inline-flex;
  align-items: center;
  gap: 0.2rem;
  transition: opacity var(--transition-fast);
}

.see-all-link:hover {
  opacity: 0.78;
}

.empty-expense-box {
  background: var(--surface-card);
  border: 1px dashed var(--surface-border-strong);
  border-radius: var(--border-radius-lg);
  padding: 2.25rem 1.5rem;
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
  margin-bottom: 0.85rem;
}

.empty-heading {
  font-size: 1rem;
  font-weight: 700;
  margin: 0 0 0.3rem;
  color: var(--text-main);
}

.empty-sub {
  font-size: 0.84rem;
  color: var(--text-muted);
  margin: 0 0 1.15rem;
  max-width: 290px;
}

.empty-cta-btn {
  display: inline-flex;
  align-items: center;
  gap: 0.45rem;
  background: var(--primary-color);
  color: #ffffff;
  padding: 0.55rem 1.25rem;
  border-radius: var(--border-radius-sm);
  text-decoration: none;
  font-size: 0.86rem;
  font-weight: 600;
  min-height: 44px;
  transition: background-color var(--transition-fast), transform var(--duration-instant) var(--ease-out-quart);
}

.empty-cta-btn:hover {
  background: var(--primary-color-hover);
}

.empty-cta-btn:active {
  transform: scale(0.985);
}

.expenses-compact-list {
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
}

.compact-expense-item {
  display: flex;
  align-items: center;
  gap: 0.8rem;
  width: 100%;
  background: var(--surface-card);
  border: 1px solid var(--surface-border);
  border-radius: var(--border-radius);
  padding: 0.72rem 0.95rem;
  cursor: pointer;
  min-height: 58px;
  font-family: inherit;
  text-align: left;
  box-shadow: var(--shadow-xs);
  transition:
    background-color var(--transition-fast),
    border-color var(--transition-fast),
    transform var(--duration-instant) var(--ease-out-quart);
}

.compact-expense-item:hover {
  background: var(--surface-hover);
  border-color: var(--surface-border-strong);
}

.compact-expense-item:active {
  transform: scale(0.985);
}

.item-details {
  flex: 1;
  display: flex;
  flex-direction: column;
  min-width: 0;
}

.item-menu-name {
  font-size: 0.92rem;
  font-weight: 600;
  color: var(--text-main);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.item-meta {
  display: flex;
  align-items: center;
  gap: 0.3rem;
  font-size: 0.76rem;
  color: var(--text-muted);
  white-space: nowrap;
  overflow: hidden;
  min-width: 0;
}

.item-restaurant {
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
}

.item-date {
  flex-shrink: 0;
}

.meta-dot {
  opacity: 0.6;
  flex-shrink: 0;
}

.item-amount-wrap {
  text-align: right;
  flex-shrink: 0;
}

.item-amount {
  font-size: 0.96rem;
  font-weight: 700;
  color: var(--text-main);
}

/* Secondary monthly summary card */
.secondary-monthly-pill {
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  align-items: center;
  gap: 0.65rem;
  background: var(--surface-card);
  border: 1px solid var(--surface-border);
  border-radius: var(--border-radius);
  padding: 0.85rem 1rem;
  box-shadow: var(--shadow-xs);
  min-height: 56px;
}

.pill-left {
  display: flex;
  align-items: center;
  gap: 0.7rem;
  min-width: 0;
  flex: 1;
}

.pill-icon-wrap {
  width: 36px;
  height: 36px;
  border-radius: 9px;
  background: var(--primary-light);
  color: var(--primary-color);
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

.pill-text {
  display: flex;
  flex-direction: column;
  min-width: 0;
}

.pill-label {
  font-size: 0.74rem;
  color: var(--text-muted);
}

.pill-value {
  font-size: 1.04rem;
  font-weight: 700;
  color: var(--text-main);
  line-height: 1.25;
}

.pill-meta {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.15rem 0.35rem;
  font-size: 0.72rem;
  color: var(--text-muted);
  margin-top: 0.15rem;
}

.pill-link {
  font-size: 0.8rem;
  color: var(--primary-color);
  text-decoration: none;
  font-weight: 600;
  display: inline-flex;
  align-items: center;
  gap: 0.3rem;
  min-height: 36px;
  padding: 0 0.5rem;
  border-radius: var(--border-radius-xs);
  flex-shrink: 0;
  transition: background-color var(--transition-fast), transform var(--duration-instant) var(--ease-out-quart);
}

.pill-link:hover {
  background: var(--primary-light);
}

.pill-link:active {
  transform: scale(0.985);
}

/* Error & Offline State Cards */
.state-card {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 0.75rem;
  padding: 1rem;
  border-radius: var(--border-radius);
  background: var(--surface-card);
  border: 1px solid var(--surface-border);
}

.state-row {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 0.75rem;
  width: 100%;
}

.state-row-left {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  flex: 1;
  min-width: 200px;
}

.state-text {
  flex: 1;
}

.state-icon-coral {
  color: var(--warning-coral);
  font-size: 1.25rem;
  flex-shrink: 0;
}

.state-icon-mango {
  color: var(--mango-dark);
  font-size: 1.25rem;
  flex-shrink: 0;
}

.state-title-coral {
  margin: 0;
  font-weight: 700;
  color: var(--warning-coral);
  font-size: 0.92rem;
}

.state-title-mango {
  margin: 0;
  font-weight: 700;
  color: var(--mango-dark);
  font-size: 0.92rem;
}

.state-title-main {
  margin: 0;
  font-weight: 700;
  color: var(--text-main);
  font-size: 0.95rem;
}

.state-sub {
  margin: 0.15rem 0 0;
  font-size: 0.78rem;
  color: var(--text-muted);
}

.error-card {
  border-color: rgba(200, 50, 43, 0.3);
  background: var(--warning-coral-light);
}

.offline-banner {
  border-color: rgba(194, 132, 36, 0.35);
  background: var(--mango-light);
}

/* Skeletons */
.skeleton-budget-card {
  height: 200px;
  border-radius: var(--border-radius-lg);
}

.skeleton-action-card {
  height: 68px;
  border-radius: var(--border-radius);
}

.skeleton-list-card {
  height: 220px;
  border-radius: var(--border-radius-lg);
}

@media (hover: none), (pointer: coarse), (max-width: 767px) {
  .edit-budget-btn,
  .pill-link {
    min-height: 44px;
  }
}
</style>
