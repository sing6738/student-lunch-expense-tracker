<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { useRestaurantsStore } from '@/stores/restaurants'
import { useFormat } from '@/composables/useFormat'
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
const savingRestaurant = ref(false)

// Menu modal state
const showMenuDialog = ref(false)
const menuRestaurantId = ref<number | null>(null)
const editingMenu = ref<Menu | null>(null)
const menuName = ref('')
const menuPrice = ref<number>(0)
const savingMenu = ref(false)

async function loadAllMenus() {
  loadingMenus.value = true
  loadError.value = null
  try {
    const restaurants = await restaurantsStore.fetchRestaurants()
    await Promise.all(restaurants.map((r) => restaurantsStore.fetchMenus(r.id, true)))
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
  return restaurantsStore.restaurants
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
  return Object.values(restaurantsStore.menusByRestaurant).reduce(
    (sum, list) => sum + list.filter((m) => m.is_active).length,
    0
  )
})

function quickAddExpense(restaurantId: number, menu: Menu) {
  router.push({
    path: '/expenses/add',
    query: {
      restaurant_id: restaurantId,
      menu_id: menu.id,
      price: menu.price
    }
  })
}

function openAddRestaurant() {
  editingRestaurant.value = null
  restaurantName.value = ''
  showRestaurantDialog.value = true
}

function openEditRestaurant(r: Restaurant) {
  editingRestaurant.value = r
  restaurantName.value = r.name
  showRestaurantDialog.value = true
}

async function saveRestaurant() {
  const name = restaurantName.value.trim()
  if (!name) {
    toast.add({ severity: 'warn', summary: 'กรุณาระบุชื่อร้าน', life: 2500 })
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
  menuPrice.value = 0
  showMenuDialog.value = true
}

function openEditMenu(restaurantId: number, menu: Menu) {
  menuRestaurantId.value = restaurantId
  editingMenu.value = menu
  menuName.value = menu.name
  menuPrice.value = menu.price
  showMenuDialog.value = true
}

async function saveMenu() {
  if (!menuRestaurantId.value) return
  const name = menuName.value.trim()
  if (!name) {
    toast.add({ severity: 'warn', summary: 'กรุณาระบุชื่อเมนู', life: 2500 })
    return
  }
  savingMenu.value = true
  try {
    if (editingMenu.value) {
      await restaurantsStore.updateMenu(menuRestaurantId.value, editingMenu.value.id, {
        name,
        price: Number(menuPrice.value || 0),
      })
      toast.add({ severity: 'success', summary: 'แก้ไขเมนูสำเร็จ', life: 2500 })
    } else {
      await restaurantsStore.createMenu(menuRestaurantId.value, {
        name,
        price: Number(menuPrice.value || 0),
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
    <div class="page-header-row">
      <div class="header-left">
        <div class="header-icon">
          <i class="pi pi-shop"></i>
        </div>
        <div>
          <h1 class="page-title">ร้านอาหารและเมนู</h1>
          <p class="page-subtitle">จัดการร้านค้าและเมนูทั้งหมด ({{ totalMenuCount }} เมนู)</p>
        </div>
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
    <div class="app-card filter-bar">
      <div class="search-wrap">
        <i class="pi pi-search search-icon"></i>
        <InputText
          v-model="searchQuery"
          placeholder="ค้นหาชื่อเมนู หรือชื่อร้าน..."
          class="search-input"
          fluid
        />
      </div>

      <div class="restaurant-chips">
        <button
          type="button"
          class="chip-btn"
          :class="{ active: selectedRestaurantId === 'all' }"
          @click="selectedRestaurantId = 'all'"
        >
          ทุกร้าน ({{ restaurantsStore.restaurants.length }})
        </button>
        <button
          v-for="r in restaurantsStore.restaurants"
          :key="r.id"
          type="button"
          class="chip-btn"
          :class="{ active: selectedRestaurantId === r.id }"
          @click="selectedRestaurantId = r.id"
        >
          {{ r.name }}
        </button>
      </div>
    </div>

    <!-- Error State -->
    <div v-if="loadError" class="error-banner">
      <i class="pi pi-exclamation-triangle"></i>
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
    <div v-else class="restaurants-grid">
      <section
        v-for="restaurant in filteredRestaurants"
        :key="restaurant.id"
        class="app-card restaurant-card"
      >
        <div class="restaurant-header">
          <div class="r-title-wrap">
            <h2 class="r-name">{{ restaurant.name }}</h2>
            <span class="menu-count">{{ restaurant.menus.length }} เมนู</span>
          </div>
          <div class="r-actions">
            <button type="button" class="icon-btn" title="เพิ่มเมนู" @click="openAddMenu(restaurant.id)">
              <i class="pi pi-plus"></i>
            </button>
            <button type="button" class="icon-btn" title="แก้ไขชื่อร้าน" @click="openEditRestaurant(restaurant)">
              <i class="pi pi-pencil"></i>
            </button>
            <button type="button" class="icon-btn danger" title="ลบร้าน" @click="confirmDeleteRestaurant(restaurant)">
              <i class="pi pi-trash"></i>
            </button>
          </div>
        </div>

        <div v-if="restaurant.menus.length === 0" class="no-menus">
          ยังไม่มีรายการเมนูในร้านนี้
          <div class="mt-2">
            <Button label="เพิ่มเมนูแรก" icon="pi pi-plus" size="small" text @click="openAddMenu(restaurant.id)" />
          </div>
        </div>

        <ul v-else class="menu-list">
          <li v-for="menu in restaurant.menus" :key="menu.id" class="menu-row">
            <div class="menu-info">
              <span class="menu-name">{{ menu.name }}</span>
            </div>
            <div class="menu-right">
              <strong class="menu-price tabular-nums">{{ formatTHB(menu.price) }}</strong>
              <button type="button" class="icon-btn sm" title="แก้ไขเมนู" @click="openEditMenu(restaurant.id, menu)">
                <i class="pi pi-pencil"></i>
              </button>
              <button type="button" class="icon-btn sm danger" title="ลบเมนู" @click="confirmDeleteMenu(restaurant.id, menu)">
                <i class="pi pi-trash"></i>
              </button>
              <button
                type="button"
                class="quick-log-btn"
                title="บันทึกรายจ่ายเมนูนี้"
                @click="quickAddExpense(restaurant.id, menu)"
              >
                <i class="pi pi-plus"></i>
                <span>บันทึก</span>
              </button>
            </div>
          </li>
        </ul>
      </section>
    </div>

    <!-- Restaurant Dialog -->
    <Dialog
      v-model:visible="showRestaurantDialog"
      :header="editingRestaurant ? 'แก้ไขชื่อร้านอาหาร' : 'เพิ่มร้านอาหารใหม่'"
      modal
      :style="{ width: 'min(92vw, 420px)' }"
    >
      <div class="dialog-form">
        <label class="form-label" for="restaurant-name-input">ชื่อร้านอาหาร</label>
        <InputText
          id="restaurant-name-input"
          v-model="restaurantName"
          placeholder="เช่น ร้านป้าสมศรี"
          fluid
          @keyup.enter="saveRestaurant"
        />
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
          <InputText id="menu-name-input" v-model="menuName" placeholder="เช่น ข้าวกะเพราหมูกรอบ" fluid />
        </div>
        <div class="form-group">
          <label class="form-label" for="menu-price-input">ราคา (บาท)</label>
          <InputNumber id="menu-price-input" v-model="menuPrice" :min="0" :step="5" suffix=" บาท" fluid />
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
  align-items: center;
  gap: 0.75rem;
}

.header-actions {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  flex-wrap: wrap;
}

.header-icon {
  width: 44px;
  height: 44px;
  border-radius: var(--border-radius-sm);
  background: var(--mango-light);
  color: var(--mango-dark);
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 1.25rem;
  flex-shrink: 0;
}

.roulette-cta {
  display: inline-flex;
  align-items: center;
  gap: 0.4rem;
  padding: 0.45rem 0.9rem;
  border-radius: var(--border-radius);
  background: var(--mango-light);
  border: 1px solid var(--mango-accent);
  color: var(--mango-dark);
  text-decoration: none;
  font-size: 0.85rem;
  font-weight: 700;
}

.roulette-cta:hover {
  background: var(--mango-accent);
  color: #ffffff;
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
  min-height: 36px;
  padding: 0.3rem 0.8rem;
  border-radius: var(--border-radius-full);
  border: 1px solid var(--surface-border);
  background: var(--surface-ground);
  color: var(--text-main);
  font-family: inherit;
  font-size: 0.8rem;
  font-weight: 600;
  white-space: nowrap;
  cursor: pointer;
}

.chip-btn.active {
  background: var(--primary-color);
  border-color: var(--primary-color);
  color: #ffffff;
}

.error-banner {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  padding: 1rem;
  border-radius: var(--border-radius);
  background: var(--warning-coral-light);
  border: 1px solid #fecaca;
  color: var(--warning-coral);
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
  align-items: center;
  gap: 0.5rem;
  padding-bottom: 0.65rem;
  border-bottom: 1px solid var(--surface-border);
}

.r-title-wrap {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  flex-wrap: wrap;
}

.r-actions {
  display: flex;
  align-items: center;
  gap: 0.25rem;
}

.icon-btn {
  width: 30px;
  height: 30px;
  border-radius: var(--border-radius-sm);
  border: 1px solid var(--surface-border);
  background: var(--surface-card);
  color: var(--text-muted);
  display: inline-flex;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  font-size: 0.78rem;
}

.icon-btn.sm {
  width: 28px;
  height: 28px;
}

.icon-btn:hover {
  color: var(--primary-color);
  border-color: var(--primary-color);
}

.icon-btn.danger:hover {
  color: var(--warning-coral);
  border-color: var(--warning-coral);
}

.r-name {
  margin: 0;
  font-size: 1.05rem;
  font-weight: 700;
  color: var(--primary-color);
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
  justify-content: space-between;
  align-items: center;
  gap: 0.5rem;
  padding: 0.55rem 0.65rem;
  border-radius: var(--border-radius-sm);
  background: var(--surface-ground);
}

.menu-info {
  display: flex;
  align-items: center;
  gap: 0.45rem;
  min-width: 0;
}

.menu-name {
  font-size: 0.9rem;
  font-weight: 600;
  color: var(--text-main);
  overflow: hidden;
  text-overflow: ellipsis;
}

.menu-right {
  display: flex;
  align-items: center;
  gap: 0.35rem;
  flex-shrink: 0;
}

.menu-price {
  font-size: 0.9rem;
  font-weight: 700;
  color: var(--primary-color);
  margin-right: 0.15rem;
}

.quick-log-btn {
  display: inline-flex;
  align-items: center;
  gap: 0.25rem;
  min-height: 30px;
  padding: 0.2rem 0.55rem;
  border-radius: var(--border-radius-full);
  border: 1px solid var(--primary-color);
  background: var(--surface-card);
  color: var(--primary-color);
  font-family: inherit;
  font-size: 0.72rem;
  font-weight: 600;
  cursor: pointer;
}

.quick-log-btn:hover {
  background: var(--primary-color);
  color: #ffffff;
}

.dialog-form {
  display: flex;
  flex-direction: column;
  gap: 0.85rem;
  padding-top: 0.25rem;
}
</style>
