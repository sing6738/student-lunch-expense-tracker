<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { useRestaurantsStore } from '@/stores/restaurants'
import { useFormat } from '@/composables/useFormat'
import { useAnimatedNumber } from '@/composables/useAnimatedNumber'
import { inferCategoryFromName } from '@/utils/constants'
import type { Menu, Restaurant } from '@/types/restaurant'
import LoadingSpinner from '@/components/common/LoadingSpinner.vue'
import EmptyState from '@/components/common/EmptyState.vue'
import CategoryIcon from '@/components/common/CategoryIcon.vue'
import InputText from 'primevue/inputtext'
import InputNumber from 'primevue/inputnumber'
import Dialog from 'primevue/dialog'
import Button from 'primevue/button'
import { useToast } from 'primevue/usetoast'
import { useConfirm } from 'primevue/useconfirm'

const SYSTEM_RESTAURANT_NAMES = new Set(['สั่งของออนไลน์', 'Telegram Bot'])

const router = useRouter()
const restaurantsStore = useRestaurantsStore()
const { formatTHB } = useFormat()
const toast = useToast()
const confirm = useConfirm()

const searchQuery = ref('')
const selectedRestaurantId = ref<number | 'all'>('all')
const loadingMenus = ref(false)
const loadError = ref<string | null>(null)

// Restaurant modal state
const showRestaurantDialog = ref(false)
const editingRestaurant = ref<Restaurant | null>(null)
const restaurantName = ref('')
const restaurantError = ref('')
const restaurantShakeKey = ref(0)
const savingRestaurant = ref(false)

// Menu modal state
const showMenuDialog = ref(false)
const menuRestaurantId = ref<number | null>(null)
const editingMenu = ref<Menu | null>(null)
const menuName = ref('')
const menuPrice = ref<number | null>(null)
const menuNameError = ref('')
const menuPriceError = ref('')
const menuShakeKey = ref(0)
const savingMenu = ref(false)

const visibleRestaurants = computed(() =>
  restaurantsStore.restaurants.filter((r) => !SYSTEM_RESTAURANT_NAMES.has(r.name))
)

async function loadAllMenus() {
  loadingMenus.value = true
  loadError.value = null
  try {
    const restaurants = await restaurantsStore.fetchRestaurants()
    const userRestaurants = restaurants.filter((r) => !SYSTEM_RESTAURANT_NAMES.has(r.name))
    await Promise.all(userRestaurants.map((r) => restaurantsStore.fetchMenus(r.id, true)))
  } catch (err: any) {
    loadError.value = err?.response?.data?.error?.message || 'ไม่สามารถโหลดข้อมูลร้านอาหารและเมนูได้'
  } finally {
    loadingMenus.value = false
  }
}

onMounted(() => {
  loadAllMenus()
})

const filteredRestaurants = computed(() => {
  const q = searchQuery.value.trim().toLowerCase()
  return visibleRestaurants.value
    .filter((r) => selectedRestaurantId.value === 'all' || r.id === selectedRestaurantId.value)
    .map((r) => {
      const menus = restaurantsStore.menusByRestaurant[r.id] || []
      const matchingMenus = q
        ? menus.filter(
            (m) => m.name.toLowerCase().includes(q) || r.name.toLowerCase().includes(q)
          )
        : menus
      return {
        ...r,
        menus: matchingMenus
      }
    })
    .filter((r) => !q || r.menus.length > 0 || r.name.toLowerCase().includes(q))
})

const totalMenuCount = computed(() => {
  return visibleRestaurants.value.reduce((sum, r) => {
    const list = restaurantsStore.menusByRestaurant[r.id] || []
    return sum + list.filter((m) => m.is_active).length
  }, 0)
})

const animatedTotalMenus = useAnimatedNumber(totalMenuCount)

function quickAddExpense(restaurantId: number, menu: Menu) {
  router.push({
    path: '/expenses/add',
    query: {
      restaurant_id: restaurantId,
      menu_id: menu.id,
      price: menu.price,
      category: inferCategoryFromName(menu.name),
    }
  })
}

function openAddRestaurant() {
  editingRestaurant.value = null
  restaurantName.value = ''
  restaurantError.value = ''
  showRestaurantDialog.value = true
}

function openEditRestaurant(r: Restaurant) {
  editingRestaurant.value = r
  restaurantName.value = r.name
  restaurantError.value = ''
  showRestaurantDialog.value = true
}

async function saveRestaurant() {
  if (savingRestaurant.value) return
  const name = restaurantName.value.trim()
  restaurantError.value = ''

  if (!name) {
    restaurantError.value = 'กรุณาระบุชื่อร้านอาหาร'
    restaurantShakeKey.value += 1
    toast.add({ severity: 'warn', summary: 'กรุณาระบุชื่อร้าน', life: 2500 })
    return
  }
  if (name.length > 100) {
    restaurantError.value = 'ชื่อร้านอาหารต้องไม่เกิน 100 ตัวอักษร'
    restaurantShakeKey.value += 1
    toast.add({ severity: 'warn', summary: 'ชื่อร้านยาวเกินไป', detail: 'สูงสุด 100 ตัวอักษร', life: 2500 })
    return
  }

  savingRestaurant.value = true
  try {
    if (editingRestaurant.value) {
      await restaurantsStore.updateRestaurant(editingRestaurant.value.id, name)
      toast.add({ severity: 'success', summary: 'แก้ไขชื่อร้านสำเร็จ', life: 2500 })
    } else {
      await restaurantsStore.createRestaurant(name)
      toast.add({ severity: 'success', summary: 'เพิ่มร้านอาหารสำเร็จ', life: 2500 })
    }
    showRestaurantDialog.value = false
  } catch (err: any) {
    toast.add({
      severity: 'error',
      summary: 'บันทึกไม่สำเร็จ',
      detail: err?.response?.data?.error?.message || 'เกิดข้อผิดพลาด',
      life: 3500
    })
  } finally {
    savingRestaurant.value = false
  }
}

function confirmDeleteRestaurant(r: Restaurant) {
  confirm.require({
    message: `ต้องการลบร้าน "${r.name}" และเมนูทั้งหมดในร้านนี้ใช่หรือไม่?`,
    header: 'ยืนยันการลบร้านอาหาร',
    icon: 'pi pi-exclamation-triangle',
    acceptLabel: 'ลบร้าน',
    rejectLabel: 'ยกเลิก',
    acceptClass: 'p-button-danger',
    accept: async () => {
      try {
        await restaurantsStore.deleteRestaurant(r.id)
        if (selectedRestaurantId.value === r.id) selectedRestaurantId.value = 'all'
        toast.add({ severity: 'success', summary: 'ลบร้านอาหารสำเร็จ', life: 2500 })
      } catch (err: any) {
        toast.add({
          severity: 'error',
          summary: 'ลบไม่สำเร็จ',
          detail: err?.response?.data?.error?.message || 'ร้านนี้อาจมีประวัติรายจ่ายอ้างอิงอยู่',
          life: 4000
        })
      }
    }
  })
}

function openAddMenu(restaurantId: number) {
  menuRestaurantId.value = restaurantId
  editingMenu.value = null
  menuName.value = ''
  menuPrice.value = null
  menuNameError.value = ''
  menuPriceError.value = ''
  showMenuDialog.value = true
}

function openEditMenu(restaurantId: number, menu: Menu) {
  menuRestaurantId.value = restaurantId
  editingMenu.value = menu
  menuName.value = menu.name
  menuPrice.value = menu.price
  menuNameError.value = ''
  menuPriceError.value = ''
  showMenuDialog.value = true
}

async function saveMenu() {
  if (savingMenu.value || !menuRestaurantId.value) return
  const name = menuName.value.trim()
  const rawPrice = menuPrice.value
  const parsedPrice = rawPrice === null || rawPrice === undefined ? NaN : Number(rawPrice)

  menuNameError.value = ''
  menuPriceError.value = ''

  let hasError = false
  if (!name) {
    menuNameError.value = 'กรุณาระบุชื่อเมนูอาหาร'
    hasError = true
  } else if (name.length > 100) {
    menuNameError.value = 'ชื่อเมนูต้องไม่เกิน 100 ตัวอักษร'
    hasError = true
  }

  if (!Number.isFinite(parsedPrice) || parsedPrice <= 0) {
    menuPriceError.value = 'กรุณาระบุราคาที่มากกว่า 0 บาท'
    hasError = true
  }

  if (hasError) {
    menuShakeKey.value += 1
    toast.add({
      severity: 'warn',
      summary: 'กรุณาตรวจสอบข้อมูลเมนู',
      detail: menuNameError.value || menuPriceError.value,
      life: 3000
    })
    return
  }

  savingMenu.value = true
  try {
    if (editingMenu.value) {
      await restaurantsStore.updateMenu(menuRestaurantId.value, editingMenu.value.id, {
        name,
        price: parsedPrice,
      })
      toast.add({ severity: 'success', summary: 'แก้ไขเมนูสำเร็จ', life: 2500 })
    } else {
      await restaurantsStore.createMenu(menuRestaurantId.value, {
        name,
        price: parsedPrice,
      })
      toast.add({ severity: 'success', summary: 'เพิ่มเมนูสำเร็จ', life: 2500 })
    }
    showMenuDialog.value = false
  } catch (err: any) {
    toast.add({
      severity: 'error',
      summary: 'บันทึกไม่สำเร็จ',
      detail: err?.response?.data?.error?.message || 'เกิดข้อผิดพลาด',
      life: 3500
    })
  } finally {
    savingMenu.value = false
  }
}

function confirmDeleteMenu(restaurantId: number, menu: Menu) {
  confirm.require({
    message: `ต้องการลบเมนู "${menu.name}" (${formatTHB(menu.price)}) ใช่หรือไม่?`,
    header: 'ยืนยันการลบเมนู',
    icon: 'pi pi-exclamation-triangle',
    acceptLabel: 'ลบเมนู',
    rejectLabel: 'ยกเลิก',
    acceptClass: 'p-button-danger',
    accept: async () => {
      try {
        await restaurantsStore.deleteMenu(restaurantId, menu.id)
        toast.add({ severity: 'success', summary: 'ลบเมนูสำเร็จ', life: 2500 })
      } catch (err: any) {
        toast.add({
          severity: 'error',
          summary: 'ลบไม่สำเร็จ',
          detail: err?.response?.data?.error?.message || 'เมนูนี้อาจมีประวัติรายจ่ายอ้างอิงอยู่',
          life: 4000
        })
      }
    }
  })
}
</script>

<template>
  <div class="manage-menus-page">
    <div class="page-header-row stagger-enter" style="--stagger: 0">
      <div class="header-left">
        <p class="editorial-eyebrow">คลังเมนูโรงอาหาร</p>
        <h1 class="page-title">ร้านอาหารและเมนู</h1>
        <p class="page-subtitle">
          จัดการร้านค้าและเมนูทั้งหมด <span class="tabular-nums">{{ animatedTotalMenus }}</span> เมนู
        </p>
      </div>

      <div class="header-actions">
        <Button
          type="button"
          label="เพิ่มร้านค้า"
          icon="pi pi-plus"
          size="small"
          @click="openAddRestaurant"
        />
        <router-link to="/what-to-eat" class="roulette-cta">
          <CategoryIcon name="shuffle" :size="16" />
          <span>สุ่มเมนู</span>
        </router-link>
      </div>
    </div>

    <!-- Search & Restaurant Filter -->
    <div class="app-card filter-bar stagger-enter" style="--stagger: 1">
      <div class="search-wrap">
        <i class="pi pi-search search-icon" aria-hidden="true"></i>
        <InputText
          v-model="searchQuery"
          placeholder="ค้นหาชื่อเมนู หรือชื่อร้าน..."
          aria-label="ค้นหาชื่อเมนูหรือชื่อร้าน"
          class="search-input"
          fluid
        />
      </div>

      <div class="restaurant-chips" role="group" aria-label="กรองตามร้านอาหาร">
        <button
          type="button"
          class="chip-btn"
          :class="{ active: selectedRestaurantId === 'all' }"
          :aria-pressed="selectedRestaurantId === 'all'"
          @click="selectedRestaurantId = 'all'"
        >
          ทุกร้าน ({{ visibleRestaurants.length }})
        </button>
        <button
          v-for="r in visibleRestaurants"
          :key="r.id"
          type="button"
          class="chip-btn"
          :class="{ active: selectedRestaurantId === r.id }"
          :aria-pressed="selectedRestaurantId === r.id"
          @click="selectedRestaurantId = r.id"
        >
          {{ r.name }}
        </button>
      </div>
    </div>

    <!-- Error State -->
    <div v-if="loadError" class="error-banner" role="alert">
      <i class="pi pi-exclamation-triangle" aria-hidden="true"></i>
      <span class="flex-1">{{ loadError }}</span>
      <Button label="ลองใหม่" size="small" outlined @click="loadAllMenus" />
    </div>

    <!-- Loading State -->
    <LoadingSpinner v-else-if="loadingMenus" label="กำลังโหลดรายชื่อร้านและเมนู..." />

    <!-- Empty State -->
    <div v-else-if="filteredRestaurants.length === 0" class="app-card">
      <EmptyState
        icon="pi pi-shop"
        title="ไม่พบร้านอาหารหรือเมนูที่ค้นหา"
        message="ลองเปลี่ยนคำค้นหา หรือเพิ่มร้านอาหารใหม่"
        actionLabel="ล้างการค้นหา"
        actionIcon="pi pi-refresh"
        :onAction="() => { searchQuery = ''; selectedRestaurantId = 'all' }"
      />
    </div>

    <!-- Restaurants & Menus Grid -->
    <TransitionGroup
      v-else
      name="list-motion"
      tag="div"
      class="restaurants-grid stagger-enter"
      style="--stagger: 2"
    >
      <section
        v-for="restaurant in filteredRestaurants"
        :key="restaurant.id"
        class="app-card restaurant-card"
      >
        <div class="restaurant-header">
          <div class="r-title-wrap">
            <h2 class="r-name">{{ restaurant.name }}</h2>
            <span class="menu-count tabular-nums">{{ restaurant.menus.length }} เมนู</span>
          </div>
          <div class="r-actions">
            <button
              type="button"
              class="icon-btn"
              title="เพิ่มเมนู"
              :aria-label="`เพิ่มเมนูในร้าน ${restaurant.name}`"
              @click="openAddMenu(restaurant.id)"
            >
              <i class="pi pi-plus" aria-hidden="true"></i>
            </button>
            <button
              type="button"
              class="icon-btn"
              title="แก้ไขชื่อร้าน"
              :aria-label="`แก้ไขชื่อร้าน ${restaurant.name}`"
              @click="openEditRestaurant(restaurant)"
            >
              <i class="pi pi-pencil" aria-hidden="true"></i>
            </button>
            <button
              type="button"
              class="icon-btn danger"
              title="ลบร้าน"
              :aria-label="`ลบร้าน ${restaurant.name}`"
              @click="confirmDeleteRestaurant(restaurant)"
            >
              <i class="pi pi-trash" aria-hidden="true"></i>
            </button>
          </div>
        </div>

        <div v-if="restaurant.menus.length === 0" class="no-menus">
          ยังไม่มีรายการเมนูในร้านนี้
          <div class="mt-2">
            <Button label="เพิ่มเมนูแรก" icon="pi pi-plus" size="small" text @click="openAddMenu(restaurant.id)" />
          </div>
        </div>

        <TransitionGroup v-else name="list-motion" tag="ul" class="menu-list">
          <li v-for="menu in restaurant.menus" :key="menu.id" class="menu-row">
            <div class="menu-info">
              <span class="menu-name">{{ menu.name }}</span>
              <strong class="menu-price tabular-nums">{{ formatTHB(menu.price) }}</strong>
            </div>
            <div class="menu-actions">
              <button
                type="button"
                class="icon-btn sm"
                title="แก้ไขเมนู"
                :aria-label="`แก้ไขเมนู ${menu.name}`"
                @click="openEditMenu(restaurant.id, menu)"
              >
                <i class="pi pi-pencil" aria-hidden="true"></i>
              </button>
              <button
                type="button"
                class="icon-btn sm danger"
                title="ลบเมนู"
                :aria-label="`ลบเมนู ${menu.name}`"
                @click="confirmDeleteMenu(restaurant.id, menu)"
              >
                <i class="pi pi-trash" aria-hidden="true"></i>
              </button>
              <button
                type="button"
                class="quick-log-btn"
                title="บันทึกรายจ่ายเมนูนี้"
                :aria-label="`บันทึกรายจ่ายเมนู ${menu.name}`"
                @click="quickAddExpense(restaurant.id, menu)"
              >
                <i class="pi pi-plus" aria-hidden="true"></i>
                <span>บันทึก</span>
              </button>
            </div>
          </li>
        </TransitionGroup>
      </section>
    </TransitionGroup>

    <!-- Restaurant Dialog -->
    <Dialog
      v-model:visible="showRestaurantDialog"
      :header="editingRestaurant ? 'แก้ไขชื่อร้านอาหาร' : 'เพิ่มร้านอาหารใหม่'"
      modal
      :style="{ width: 'min(92vw, 420px)' }"
    >
      <div class="dialog-form">
        <div class="form-group">
          <label class="form-label" for="restaurant-name-input">ชื่อร้านอาหาร</label>
          <InputText
            id="restaurant-name-input"
            v-model="restaurantName"
            maxlength="100"
            placeholder="เช่น ร้านป้าสมศรี"
            :invalid="Boolean(restaurantError)"
            fluid
            @input="restaurantError = ''"
            @keyup.enter="saveRestaurant"
          />
          <small
            v-if="restaurantError"
            :key="restaurantShakeKey"
            class="form-error shake-error"
            role="alert"
          >
            {{ restaurantError }}
          </small>
        </div>
      </div>
      <template #footer>
        <Button label="ยกเลิก" text severity="secondary" @click="showRestaurantDialog = false" />
        <Button label="บันทึก" icon="pi pi-check" :loading="savingRestaurant" @click="saveRestaurant" />
      </template>
    </Dialog>

    <!-- Menu Dialog -->
    <Dialog
      v-model:visible="showMenuDialog"
      :header="editingMenu ? 'แก้ไขเมนูอาหาร' : 'เพิ่มเมนูใหม่'"
      modal
      :style="{ width: 'min(92vw, 420px)' }"
    >
      <div class="dialog-form">
        <div class="form-group">
          <label class="form-label" for="menu-name-input">ชื่อเมนู</label>
          <InputText
            id="menu-name-input"
            v-model="menuName"
            maxlength="100"
            placeholder="เช่น ข้าวกะเพราหมูกรอบ"
            :invalid="Boolean(menuNameError)"
            fluid
            @input="menuNameError = ''"
            @keyup.enter="saveMenu"
          />
          <small
            v-if="menuNameError"
            :key="`name-${menuShakeKey}`"
            class="form-error shake-error"
            role="alert"
          >
            {{ menuNameError }}
          </small>
        </div>
        <div class="form-group">
          <label class="form-label" for="menu-price-input">ราคา (บาท)</label>
          <InputNumber
            v-model="menuPrice"
            inputId="menu-price-input"
            :min="1"
            :step="5"
            :maxFractionDigits="2"
            suffix=" บาท"
            placeholder="เช่น 50"
            :invalid="Boolean(menuPriceError)"
            fluid
            @update:modelValue="menuPriceError = ''"
          />
          <small
            v-if="menuPriceError"
            :key="`price-${menuShakeKey}`"
            class="form-error shake-error"
            role="alert"
          >
            {{ menuPriceError }}
          </small>
        </div>
      </div>
      <template #footer>
        <Button label="ยกเลิก" text severity="secondary" @click="showMenuDialog = false" />
        <Button label="บันทึก" icon="pi pi-check" :loading="savingMenu" @click="saveMenu" />
      </template>
    </Dialog>
  </div>
</template>

<style scoped>
.manage-menus-page {
  max-width: 960px;
  margin: 0 auto;
  display: flex;
  flex-direction: column;
  gap: 1.15rem;
  padding-bottom: 2rem;
}

.page-header-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  flex-wrap: wrap;
  gap: 0.75rem;
}

.header-left {
  display: flex;
  flex-direction: column;
  gap: 0.1rem;
}

.header-actions {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  flex-wrap: wrap;
}

.roulette-cta {
  display: inline-flex;
  align-items: center;
  gap: 0.4rem;
  min-height: 44px;
  padding: 0.45rem 0.95rem;
  border-radius: var(--border-radius-sm);
  background: var(--mango-light);
  border: 1px solid rgba(194, 132, 36, 0.5);
  color: var(--mango-dark);
  text-decoration: none;
  font-size: 0.85rem;
  font-weight: 700;
  transition:
    background-color var(--transition-fast),
    border-color var(--transition-fast),
    color var(--transition-fast),
    transform var(--duration-instant) var(--ease-out-quart);
}

.roulette-cta:hover {
  background: var(--mango-accent);
  border-color: var(--mango-accent);
  color: #ffffff;
}

.roulette-cta:active {
  transform: scale(0.98);
}

.filter-bar {
  display: flex;
  flex-direction: column;
  gap: 0.85rem;
}

.search-wrap {
  position: relative;
  display: flex;
  align-items: center;
}

.search-icon {
  position: absolute;
  left: 0.85rem;
  color: var(--text-light);
  z-index: 1;
}

.search-input {
  padding-left: 2.35rem !important;
}

.restaurant-chips {
  display: flex;
  gap: 0.45rem;
  overflow-x: auto;
  padding-bottom: 0.2rem;
}

.chip-btn {
  min-height: 40px;
  padding: 0.35rem 0.85rem;
  border-radius: var(--border-radius-full);
  border: 1px solid var(--surface-border);
  background: var(--surface-ground);
  color: var(--text-main);
  font-family: inherit;
  font-size: 0.8rem;
  font-weight: 600;
  white-space: nowrap;
  cursor: pointer;
  transition:
    background-color var(--transition-fast),
    border-color var(--transition-fast),
    color var(--transition-fast),
    transform var(--duration-instant) var(--ease-out-quart);
}

.chip-btn:hover {
  background: var(--primary-light);
  border-color: var(--primary-color);
  color: var(--primary-color);
}

.chip-btn:active {
  transform: scale(0.97);
}

.chip-btn.active {
  background: var(--primary-color);
  border-color: var(--primary-color);
  color: #ffffff;
}

.error-banner {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.75rem;
  padding: 1rem;
  border-radius: var(--border-radius);
  background: var(--warning-coral-light);
  border: 1px solid rgba(200, 50, 43, 0.25);
  color: var(--warning-coral);
}

.flex-1 {
  flex: 1;
  min-width: 180px;
}

.restaurants-grid {
  display: grid;
  grid-template-columns: repeat(1, minmax(0, 1fr));
  gap: 1rem;
}

@media (min-width: 768px) {
  .restaurants-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}

.restaurant-card {
  display: flex;
  flex-direction: column;
  gap: 0.85rem;
}

.restaurant-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 0.5rem;
  padding-bottom: 0.65rem;
  border-bottom: 1px solid var(--surface-border);
}

.r-title-wrap {
  display: flex;
  align-items: baseline;
  gap: 0.5rem;
  flex-wrap: wrap;
  min-width: 0;
  padding-top: 0.55rem;
}

.r-actions {
  display: flex;
  align-items: center;
  gap: 0.25rem;
  flex-shrink: 0;
}

.icon-btn {
  min-width: 44px;
  min-height: 44px;
  width: 44px;
  height: 44px;
  border-radius: var(--border-radius-sm);
  border: 1px solid var(--surface-border);
  background: var(--surface-card);
  color: var(--text-muted);
  display: inline-flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  font-size: 0.88rem;
  flex-shrink: 0;
  transition:
    background-color var(--transition-fast),
    border-color var(--transition-fast),
    color var(--transition-fast),
    transform var(--duration-instant) var(--ease-out-quart);
}

.icon-btn:hover {
  background: var(--primary-light);
  color: var(--primary-color);
  border-color: var(--primary-color);
}

.icon-btn:active {
  transform: scale(0.95);
}

.icon-btn.danger:hover {
  background: var(--warning-coral-light);
  color: var(--warning-coral);
  border-color: var(--warning-coral);
}

.r-name {
  margin: 0;
  font-size: 1.05rem;
  font-weight: 700;
  color: var(--primary-color);
  overflow-wrap: anywhere;
}

.menu-count {
  font-size: 0.78rem;
  color: var(--text-muted);
  white-space: nowrap;
}

.no-menus {
  padding: 1.25rem;
  text-align: center;
  color: var(--text-muted);
  font-size: 0.85rem;
}

.mt-2 {
  margin-top: 0.5rem;
}

.menu-list {
  list-style: none;
  margin: 0;
  padding: 0;
  display: flex;
  flex-direction: column;
  gap: 0.5rem;
}

.menu-row {
  display: flex;
  flex-direction: column;
  gap: 0.45rem;
  padding: 0.65rem 0.75rem;
  border-radius: var(--border-radius-sm);
  border: 1px solid var(--surface-border);
  background: var(--surface-ground);
}

@media (min-width: 560px) {
  .menu-row {
    flex-direction: row;
    justify-content: space-between;
    align-items: center;
    gap: 0.65rem;
  }
}

.menu-info {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 0.6rem;
  min-width: 0;
  flex: 1;
}

.menu-name {
  font-size: 0.92rem;
  font-weight: 600;
  color: var(--text-main);
  overflow-wrap: anywhere;
}

.menu-actions {
  display: flex;
  align-items: center;
  justify-content: flex-end;
  gap: 0.35rem;
  flex-shrink: 0;
}

.menu-price {
  font-size: 0.92rem;
  font-weight: 700;
  color: var(--primary-color);
  white-space: nowrap;
  flex-shrink: 0;
}

.quick-log-btn {
  display: inline-flex;
  align-items: center;
  gap: 0.3rem;
  min-height: 44px;
  padding: 0.35rem 0.8rem;
  border-radius: var(--border-radius-sm);
  border: 1px solid var(--primary-color);
  background: var(--surface-card);
  color: var(--primary-color);
  font-family: inherit;
  font-size: 0.8rem;
  font-weight: 600;
  cursor: pointer;
  white-space: nowrap;
  transition:
    background-color var(--transition-fast),
    color var(--transition-fast),
    transform var(--duration-instant) var(--ease-out-quart);
}

.quick-log-btn:hover {
  background: var(--primary-color);
  color: #ffffff;
}

.quick-log-btn:active {
  transform: scale(0.97);
}

.dialog-form {
  display: flex;
  flex-direction: column;
  gap: 0.9rem;
  padding-top: 0.25rem;
}
</style>
