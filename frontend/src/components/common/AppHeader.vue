<script setup lang="ts">
import { ref, computed, watch, nextTick, onMounted, onUnmounted } from 'vue'
import { useAuthStore } from '@/stores/auth'
import { useExpensesStore } from '@/stores/expenses'
import { useRouter, useRoute } from 'vue-router'
import BrandMark from '@/components/common/BrandMark.vue'
import CategoryIcon from '@/components/common/CategoryIcon.vue'

const authStore = useAuthStore()
const expensesStore = useExpensesStore()
const router = useRouter()
const route = useRoute()

const isOnline = ref(typeof navigator !== 'undefined' ? navigator.onLine : true)
const showMoreMenu = ref(false)
const moreMenuRef = ref<HTMLElement | null>(null)
const mobileMoreBtnRef = ref<HTMLButtonElement | null>(null)
const mobileSheetRef = ref<HTMLElement | null>(null)

const FOCUSABLE_SELECTOR = [
  'a[href]',
  'button:not([disabled])',
  'input:not([disabled])',
  'select:not([disabled])',
  'textarea:not([disabled])',
  '[tabindex]:not([tabindex="-1"])',
].join(', ')

let isMobileSheetLocked = false
let previousBodyOverflow: string | null = null
let previousActiveElement: HTMLElement | null = null
let restoreFocusOnClose = true
let mobileMediaQuery: MediaQueryList | null = null

const moreRoutes = ['/budget', '/monthly-budget', '/manage-menus', '/orders', '/profile']
const isMoreRouteActive = computed(() =>
  moreRoutes.some((prefix) => route.path.startsWith(prefix))
)

function isMobileViewport(): boolean {
  if (typeof window === 'undefined' || typeof window.matchMedia !== 'function') return false
  return window.matchMedia('(max-width: 767px)').matches
}

function getFocusableElements(container: HTMLElement): HTMLElement[] {
  return Array.from(container.querySelectorAll<HTMLElement>(FOCUSABLE_SELECTOR)).filter(
    (el) => !el.hasAttribute('disabled') && el.getAttribute('aria-hidden') !== 'true'
  )
}

function closeMoreMenu(restoreFocus = true) {
  restoreFocusOnClose = restoreFocus
  showMoreMenu.value = false
}

function toggleMoreMenu() {
  if (showMoreMenu.value) {
    closeMoreMenu(true)
  } else {
    showMoreMenu.value = true
  }
}

function releaseMobileSheetLock(restoreFocus: boolean) {
  if (!isMobileSheetLocked) return
  isMobileSheetLocked = false

  if (typeof document !== 'undefined') {
    document.body.style.overflow = previousBodyOverflow ?? ''
  }
  previousBodyOverflow = null

  const targetToFocus = mobileMoreBtnRef.value ?? previousActiveElement
  previousActiveElement = null

  if (restoreFocus && targetToFocus && typeof targetToFocus.focus === 'function') {
    nextTick(() => {
      targetToFocus.focus()
    })
  }
}

function handleViewportChange() {
  if (showMoreMenu.value) {
    closeMoreMenu(false)
  }
  if (isMobileSheetLocked) {
    releaseMobileSheetLock(false)
  }
}

function updateOnlineStatus() {
  isOnline.value = navigator.onLine
}

function handleDocumentClick(event: MouseEvent) {
  if (!showMoreMenu.value) return
  const target = event.target as Node | null
  if (isMobileSheetLocked && mobileSheetRef.value && target && mobileSheetRef.value.contains(target)) {
    return
  }
  if (moreMenuRef.value && target && !moreMenuRef.value.contains(target)) {
    closeMoreMenu(true)
  }
}

function handleKeydown(event: KeyboardEvent) {
  if (!showMoreMenu.value) return

  if (event.key === 'Escape') {
    event.preventDefault()
    closeMoreMenu(true)
    return
  }

  if (event.key === 'Tab' && isMobileSheetLocked && mobileSheetRef.value) {
    const focusable = getFocusableElements(mobileSheetRef.value)
    if (focusable.length === 0) {
      event.preventDefault()
      mobileSheetRef.value.focus()
      return
    }

    const first = focusable[0]
    const last = focusable[focusable.length - 1]
    const active = document.activeElement as HTMLElement | null

    if (event.shiftKey) {
      if (!active || active === first || !mobileSheetRef.value.contains(active)) {
        event.preventDefault()
        last.focus()
      }
    } else if (!active || active === last || !mobileSheetRef.value.contains(active)) {
      event.preventDefault()
      first.focus()
    }
  }
}

watch(showMoreMenu, async (isOpen) => {
  if (isOpen) {
    if (!isMobileViewport()) return

    previousActiveElement =
      document.activeElement instanceof HTMLElement ? document.activeElement : null
    previousBodyOverflow = document.body.style.overflow
    document.body.style.overflow = 'hidden'
    isMobileSheetLocked = true
    restoreFocusOnClose = true

    await nextTick()
    if (!showMoreMenu.value || !isMobileSheetLocked) return

    const sheet = mobileSheetRef.value
    if (!sheet) return
    const focusable = getFocusableElements(sheet)
    if (focusable.length > 0) {
      focusable[0].focus()
    } else {
      sheet.focus()
    }
  } else {
    const shouldRestore = restoreFocusOnClose
    restoreFocusOnClose = true
    releaseMobileSheetLock(shouldRestore)
  }
})

watch(
  () => route.fullPath,
  () => {
    closeMoreMenu(false)
  }
)

onMounted(() => {
  window.addEventListener('online', updateOnlineStatus)
  window.addEventListener('offline', updateOnlineStatus)
  document.addEventListener('click', handleDocumentClick)
  document.addEventListener('keydown', handleKeydown)
  if (typeof window !== 'undefined' && typeof window.matchMedia === 'function') {
    mobileMediaQuery = window.matchMedia('(max-width: 767px)')
    mobileMediaQuery.addEventListener?.('change', handleViewportChange)
  }
  expensesStore.refreshOfflineQueueCount()
})

onUnmounted(() => {
  window.removeEventListener('online', updateOnlineStatus)
  window.removeEventListener('offline', updateOnlineStatus)
  document.removeEventListener('click', handleDocumentClick)
  document.removeEventListener('keydown', handleKeydown)
  mobileMediaQuery?.removeEventListener?.('change', handleViewportChange)
  releaseMobileSheetLock(false)
})

async function logout() {
  closeMoreMenu(false)
  await authStore.logout()
  await router.push('/login')
}

async function handleSync() {
  if (expensesStore.isSyncing) return
  try {
    await expensesStore.syncQueue()
  } catch {
    // Queue errors are retained for retry in the store
  }
}
</script>

<template>
  <header class="app-header">
    <div class="header-container">
      <router-link to="/" class="logo-link">
        <div class="logo-mark" aria-hidden="true">
          <BrandMark :size="19" />
        </div>
        <div class="logo-text">
          <span class="logo-title">LunchTrack</span>
          <span class="logo-tagline">ระบบจัดการงบอาหาร</span>
        </div>
      </router-link>

      <div class="header-right">
        <!-- Offline / Sync Status Badge -->
        <div
          v-if="!isOnline"
          class="status-badge status-badge--offline"
          title="ออฟไลน์อยู่ ข้อมูลจะบันทึกในเครื่อง"
        >
          <span class="offline-dot" aria-hidden="true"></span>
          <span>ออฟไลน์</span>
        </div>
        <button
          v-else-if="expensesStore.offlineQueueCount > 0"
          type="button"
          class="status-badge status-badge--sync"
          :disabled="expensesStore.isSyncing"
          :aria-busy="expensesStore.isSyncing"
          @click="handleSync"
          title="แตะเพื่อซิงค์ข้อมูล"
        >
          <i
            class="pi pi-sync"
            :class="{ 'pi-spin': expensesStore.isSyncing }"
            aria-hidden="true"
          ></i>
          <span>{{ expensesStore.isSyncing ? 'กำลังซิงค์...' : `รอซิงค์ (${expensesStore.offlineQueueCount})` }}</span>
        </button>

        <!-- Desktop Navigation -->
        <nav v-if="authStore.isAuthenticated" class="desktop-nav" aria-label="เมนูหลัก">
          <router-link to="/" exact-active-class="is-active" class="nav-item">
            วันนี้
          </router-link>
          <router-link to="/expenses/add" active-class="is-active" class="nav-item">
            บันทึก
          </router-link>
          <router-link to="/what-to-eat" active-class="is-active" class="nav-item">
            <CategoryIcon name="shuffle" :size="15" />
            <span>สุ่มเมนู</span>
          </router-link>
          <router-link to="/history" active-class="is-active" class="nav-item">
            ประวัติ
          </router-link>
          <router-link to="/analytics" active-class="is-active" class="nav-item">
            สถิติ
          </router-link>

          <!-- More dropdown trigger -->
          <div ref="moreMenuRef" class="more-menu-wrapper">
            <button
              type="button"
              class="more-trigger-btn"
              :class="{ 'is-active': isMoreRouteActive || showMoreMenu }"
              @click.stop="showMoreMenu = !showMoreMenu"
              :aria-expanded="showMoreMenu"
              aria-haspopup="menu"
              aria-label="เมนูเพิ่มเติม"
            >
              <span>เมนูอื่น</span>
              <i class="pi pi-angle-down" :class="{ 'rotate-180': showMoreMenu }" aria-hidden="true"></i>
            </button>

            <!-- Dropdown popover -->
            <Transition name="dropdown-pop">
              <div v-if="showMoreMenu" class="dropdown-menu" role="menu">
                <div v-if="authStore.user?.username" class="dropdown-user">
                  <i class="pi pi-user" aria-hidden="true"></i>
                  <span>{{ authStore.user.username }}</span>
                </div>
                <router-link to="/budget" active-class="is-active" class="dropdown-item" role="menuitem" @click="showMoreMenu = false">
                  <i class="pi pi-wallet" aria-hidden="true"></i>
                  <span>ตั้งงบรายวัน</span>
                </router-link>
                <router-link to="/monthly-budget" active-class="is-active" class="dropdown-item" role="menuitem" @click="showMoreMenu = false">
                  <i class="pi pi-calendar" aria-hidden="true"></i>
                  <span>งบประมาณรายเดือน</span>
                </router-link>
                <router-link to="/manage-menus" active-class="is-active" class="dropdown-item" role="menuitem" @click="showMoreMenu = false">
                  <i class="pi pi-list" aria-hidden="true"></i>
                  <span>จัดการร้านและเมนู</span>
                </router-link>
                <router-link to="/orders" active-class="is-active" class="dropdown-item" role="menuitem" @click="showMoreMenu = false">
                  <i class="pi pi-shopping-bag" aria-hidden="true"></i>
                  <span>สั่งอาหารออนไลน์</span>
                </router-link>
                <router-link to="/profile" active-class="is-active" class="dropdown-item" role="menuitem" @click="showMoreMenu = false">
                  <i class="pi pi-id-card" aria-hidden="true"></i>
                  <span>โปรไฟล์นักเรียน</span>
                </router-link>
                <div class="dropdown-divider"></div>
                <button type="button" class="dropdown-item text-danger" role="menuitem" @click="logout">
                  <i class="pi pi-sign-out" aria-hidden="true"></i>
                  <span>ออกจากระบบ</span>
                </button>
              </div>
            </Transition>
          </div>
        </nav>

        <!-- Mobile quick menu toggle -->
        <div v-if="authStore.isAuthenticated" class="mobile-more-wrapper">
          <button
            ref="mobileMoreBtnRef"
            type="button"
            class="mobile-more-btn"
            @click.stop="toggleMoreMenu"
            :aria-expanded="showMoreMenu"
            aria-haspopup="dialog"
            aria-label="เมนูทั้งหมด"
          >
            <i class="pi pi-bars" aria-hidden="true"></i>
          </button>

          <Transition name="sheet-slide">
            <div v-if="showMoreMenu" class="mobile-dropdown-sheet" @click="closeMoreMenu(true)">
              <div
                ref="mobileSheetRef"
                class="mobile-sheet-content sheet-panel"
                role="dialog"
                aria-modal="true"
                aria-label="เมนูเพิ่มเติม"
                tabindex="-1"
                @click.stop
              >
                <div class="sheet-handle" aria-hidden="true"></div>
                <div class="sheet-header">
                  <div>
                    <span class="sheet-title">เมนูเพิ่มเติม</span>
                    <p v-if="authStore.user?.username" class="sheet-user">
                      สวัสดี, {{ authStore.user.username }}
                    </p>
                  </div>
                  <button
                    type="button"
                    class="sheet-close-btn"
                    @click="closeMoreMenu(true)"
                    aria-label="ปิดเมนู"
                  >
                    <i class="pi pi-times" aria-hidden="true"></i>
                  </button>
                </div>
                <div class="sheet-links">
                  <router-link to="/budget" active-class="is-active" class="sheet-link" @click="closeMoreMenu(false)">
                    <i class="pi pi-wallet" aria-hidden="true"></i>
                    <span>ตั้งค่างบประมาณรายวัน</span>
                  </router-link>
                  <router-link to="/monthly-budget" active-class="is-active" class="sheet-link" @click="closeMoreMenu(false)">
                    <i class="pi pi-calendar" aria-hidden="true"></i>
                    <span>งบประมาณรายเดือน</span>
                  </router-link>
                  <router-link to="/manage-menus" active-class="is-active" class="sheet-link" @click="closeMoreMenu(false)">
                    <i class="pi pi-list" aria-hidden="true"></i>
                    <span>จัดการร้านและเมนูอาหาร</span>
                  </router-link>
                  <router-link to="/orders" active-class="is-active" class="sheet-link" @click="closeMoreMenu(false)">
                    <i class="pi pi-shopping-bag" aria-hidden="true"></i>
                    <span>รายการสั่งซื้อออนไลน์</span>
                  </router-link>
                  <router-link to="/profile" active-class="is-active" class="sheet-link" @click="closeMoreMenu(false)">
                    <i class="pi pi-id-card" aria-hidden="true"></i>
                    <span>โปรไฟล์และข้อมูลส่วนตัว</span>
                  </router-link>
                  <div class="sheet-divider"></div>
                  <button type="button" class="sheet-link sheet-danger" @click="logout">
                    <i class="pi pi-sign-out" aria-hidden="true"></i>
                    <span>ออกจากระบบ</span>
                  </button>
                </div>
              </div>
            </div>
          </Transition>
        </div>
      </div>
    </div>
  </header>
</template>

<style scoped>
.app-header {
  position: sticky;
  top: 0;
  z-index: 40;
  width: 100%;
  background-color: var(--primary-color);
  color: #ffffff;
  padding: 0.55rem 1rem;
  padding-top: max(0.55rem, var(--safe-top));
  box-shadow: 0 2px 10px rgba(27, 77, 62, 0.16);
}

.header-container {
  max-width: var(--container-max);
  margin: 0 auto;
  display: flex;
  justify-content: space-between;
  align-items: center;
  min-height: 44px;
  gap: 0.75rem;
}

.logo-link {
  display: flex;
  align-items: center;
  gap: 0.6rem;
  text-decoration: none;
  color: #ffffff;
  border-radius: var(--border-radius-sm);
  padding: 0.15rem 0.25rem;
  transition: opacity var(--transition-fast);
}

.logo-link:hover {
  opacity: 0.92;
}

.logo-mark {
  width: 34px;
  height: 34px;
  border-radius: 9px;
  background: rgba(255, 255, 255, 0.12);
  border: 1px solid rgba(255, 255, 255, 0.2);
  color: #ffffff;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

.logo-text {
  display: flex;
  flex-direction: column;
}

.logo-title {
  font-family: var(--font-sans);
  font-weight: 700;
  font-size: 1.075rem;
  letter-spacing: -0.02em;
  color: #ffffff;
  line-height: 1.15;
}

.logo-tagline {
  font-size: 0.68rem;
  color: rgba(255, 255, 255, 0.76);
  font-weight: 400;
}

@media (max-width: 379px) {
  .logo-tagline {
    display: none;
  }
}

.header-right {
  display: flex;
  align-items: center;
  gap: 0.65rem;
}

.status-badge {
  display: inline-flex;
  align-items: center;
  gap: 0.35rem;
  padding: 0.25rem 0.65rem;
  border-radius: var(--border-radius-full);
  font-size: 0.75rem;
  font-weight: 600;
  font-family: inherit;
}

.status-badge--offline {
  background-color: rgba(200, 50, 43, 0.28);
  border: 1px solid rgba(254, 202, 202, 0.42);
  color: #fee2e2;
}

.offline-dot {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background-color: #f87171;
}

.status-badge--sync {
  background-color: rgba(194, 132, 36, 0.28);
  border: 1px solid rgba(254, 243, 199, 0.45);
  color: #fef3c7;
  cursor: pointer;
  transition: background-color var(--transition-fast), opacity var(--transition-fast);
}

.status-badge--sync:hover:not(:disabled) {
  background-color: rgba(194, 132, 36, 0.38);
}

.status-badge--sync:disabled {
  opacity: 0.82;
  cursor: wait;
}

.desktop-nav {
  display: none;
  align-items: center;
  gap: 0.35rem;
}

@media (min-width: 768px) {
  .desktop-nav {
    display: flex;
  }
  .mobile-more-wrapper {
    display: none;
  }
}

.nav-item {
  color: rgba(255, 255, 255, 0.84);
  text-decoration: none;
  padding: 0.45rem 0.85rem;
  border-radius: var(--border-radius-sm);
  font-size: 0.9rem;
  font-weight: 500;
  transition: background-color var(--transition-fast), color var(--transition-fast);
  display: inline-flex;
  align-items: center;
  gap: 0.35rem;
  min-height: 40px;
  white-space: nowrap;
}

.nav-item:hover {
  color: #ffffff;
  background-color: rgba(255, 255, 255, 0.12);
}

.nav-item.is-active {
  color: #ffffff;
  background-color: rgba(255, 255, 255, 0.2);
  font-weight: 600;
}

.more-menu-wrapper {
  position: relative;
}

.more-trigger-btn {
  background: transparent;
  border: 1px solid rgba(255, 255, 255, 0.24);
  color: #ffffff;
  padding: 0.45rem 0.85rem;
  border-radius: var(--border-radius-sm);
  cursor: pointer;
  display: inline-flex;
  align-items: center;
  gap: 0.4rem;
  font-size: 0.875rem;
  font-weight: 500;
  font-family: inherit;
  min-height: 40px;
  transition: background-color var(--transition-fast), border-color var(--transition-fast);
}

.more-trigger-btn:hover,
.more-trigger-btn.is-active {
  background-color: rgba(255, 255, 255, 0.16);
  border-color: rgba(255, 255, 255, 0.4);
}

.more-trigger-btn i {
  transition: transform var(--transition-fast);
}

.rotate-180 {
  transform: rotate(180deg);
}

.dropdown-menu {
  position: absolute;
  top: calc(100% + 0.5rem);
  right: 0;
  background: var(--surface-card);
  color: var(--text-main);
  border-radius: var(--border-radius);
  box-shadow: var(--shadow-lg);
  border: 1px solid var(--surface-border);
  min-width: 224px;
  padding: 0.45rem;
  display: flex;
  flex-direction: column;
  gap: 0.15rem;
  z-index: 50;
}

.dropdown-user {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  padding: 0.5rem 0.75rem;
  margin-bottom: 0.2rem;
  font-size: 0.8rem;
  font-weight: 600;
  color: var(--primary-color);
  background: var(--primary-light);
  border-radius: var(--border-radius-sm);
}

.dropdown-item {
  display: flex;
  align-items: center;
  gap: 0.65rem;
  padding: 0.6rem 0.75rem;
  color: var(--text-main);
  text-decoration: none;
  font-size: 0.875rem;
  font-weight: 500;
  border-radius: var(--border-radius-sm);
  border: none;
  background: transparent;
  width: 100%;
  text-align: left;
  cursor: pointer;
  font-family: inherit;
  min-height: 40px;
  transition: background-color var(--transition-fast), color var(--transition-fast);
}

.dropdown-item:hover,
.dropdown-item.is-active {
  background-color: var(--primary-light);
  color: var(--primary-color);
}

.dropdown-item.is-active {
  font-weight: 600;
}

.dropdown-divider {
  height: 1px;
  background-color: var(--surface-border);
  margin: 0.35rem 0;
}

.text-danger {
  color: var(--warning-coral) !important;
}

.text-danger:hover {
  background-color: var(--warning-coral-light) !important;
}

/* Mobile more sheet */
.mobile-more-btn {
  background: rgba(255, 255, 255, 0.1);
  border: 1px solid rgba(255, 255, 255, 0.16);
  color: #ffffff;
  font-size: 1.15rem;
  width: 44px;
  height: 44px;
  display: flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  border-radius: var(--border-radius-sm);
  transition: background-color var(--transition-fast), transform var(--duration-instant) var(--ease-out-quart);
}

.mobile-more-btn:active {
  background: rgba(255, 255, 255, 0.22);
  transform: scale(0.95);
}

.mobile-dropdown-sheet {
  position: fixed;
  inset: 0;
  background: rgba(15, 23, 20, 0.45);
  backdrop-filter: blur(2px);
  z-index: 100;
  display: flex;
  align-items: flex-end;
}

.mobile-sheet-content {
  background: var(--surface-card);
  width: 100%;
  border-radius: 22px 22px 0 0;
  padding: 0.75rem 1.25rem;
  padding-bottom: max(1.5rem, var(--safe-bottom));
  box-shadow: 0 -8px 30px rgba(0, 0, 0, 0.16);
}

.sheet-handle {
  width: 36px;
  height: 4px;
  border-radius: 999px;
  background: var(--surface-border-strong);
  margin: 0 auto 0.85rem;
}

.sheet-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  margin-bottom: 0.85rem;
}

.sheet-title {
  font-weight: 700;
  font-size: 1.05rem;
  color: var(--primary-color);
  display: block;
}

.sheet-user {
  font-size: 0.8rem;
  color: var(--text-muted);
  margin: 0.15rem 0 0;
}

.sheet-close-btn {
  background: var(--surface-subtle);
  border: none;
  border-radius: 50%;
  width: 44px;
  height: 44px;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 0.9rem;
  color: var(--text-muted);
  transition: background-color var(--transition-fast), transform var(--duration-instant) var(--ease-out-quart);
}

.sheet-close-btn:active {
  background: var(--surface-hover);
  transform: scale(0.94);
}

.sheet-links {
  display: flex;
  flex-direction: column;
  gap: 0.25rem;
}

.sheet-link {
  display: flex;
  align-items: center;
  gap: 0.8rem;
  padding: 0.75rem 0.85rem;
  border-radius: var(--border-radius-sm);
  color: var(--text-main);
  text-decoration: none;
  font-size: 0.95rem;
  font-weight: 500;
  background: transparent;
  border: none;
  width: 100%;
  min-height: 46px;
  font-family: inherit;
  cursor: pointer;
  transition: background-color var(--transition-fast);
}

.sheet-link:hover,
.sheet-link:active,
.sheet-link.is-active {
  background: var(--primary-light);
  color: var(--primary-color);
}

.sheet-link.is-active {
  font-weight: 600;
}

.sheet-link i {
  font-size: 1.1rem;
  color: var(--primary-color);
}

.sheet-divider {
  height: 1px;
  background: var(--surface-border);
  margin: 0.45rem 0;
}

.sheet-danger {
  color: var(--warning-coral);
}

.sheet-danger i {
  color: var(--warning-coral);
}

.sheet-danger:hover,
.sheet-danger:active {
  background: var(--warning-coral-light);
  color: var(--warning-coral);
}

/* Transitions */
.dropdown-pop-enter-active {
  transition: opacity 180ms var(--ease-out-quart), transform 200ms var(--ease-out-expo);
}

.dropdown-pop-leave-active {
  transition: opacity 130ms var(--ease-in-out), transform 130ms var(--ease-in-out);
}

.dropdown-pop-enter-from,
.dropdown-pop-leave-to {
  opacity: 0;
  transform: translate3d(0, -6px, 0) scale(0.97);
}
</style>
