<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { useRestaurantsStore } from '@/stores/restaurants'
import { useFormat } from '@/composables/useFormat'
import type { Menu } from '@/types/restaurant'
import LoadingSpinner from '@/components/common/LoadingSpinner.vue'
import EmptyState from '@/components/common/EmptyState.vue'
import CategoryIcon from '@/components/common/CategoryIcon.vue'
import InputText from 'primevue/inputtext'
import Button from 'primevue/button'

const router = useRouter()
const restaurantsStore = useRestaurantsStore()
const { formatTHB } = useFormat()

const searchQuery = ref('')
const selectedRestaurantId = ref<number | 'all'>('all')
const loadingMenus = ref(false)
const loadError = ref<string | null>(null)

async function loadAllMenus() {
  loadingMenus.value = true
  loadError.value = null
  try {
    const restaurants = await restaurantsStore.fetchRestaurants()
    await Promise.all(restaurants.map((r) => restaurantsStore.fetchMenus(r.id)))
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
          <p class="page-subtitle">ดูรายการร้านค้าและเมนูในโรงอาหารทั้งหมด ({{ totalMenuCount }} เมนู)</p>
        </div>
      </div>

      <router-link to="/what-to-eat" class="roulette-cta">
        <CategoryIcon name="shuffle" :size="16" />
        <span>สุ่มเมนูวันนี้</span>
      </router-link>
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
        message="ลองเปลี่ยนคำค้นหา หรือเลือกดูร้านอาหารทั้งหมด"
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
            <span class="badge" :class="restaurant.is_active ? 'badge-success' : 'badge-neutral'">
              {{ restaurant.is_active ? 'เปิดให้บริการ' : 'ปิดชั่วคราว' }}
            </span>
          </div>
          <span class="menu-count">{{ restaurant.menus.length }} เมนู</span>
        </div>

        <div v-if="restaurant.menus.length === 0" class="no-menus">
          ยังไม่มีรายการเมนูในร้านนี้
        </div>

        <ul v-else class="menu-list">
          <li v-for="menu in restaurant.menus" :key="menu.id" class="menu-row">
            <div class="menu-info">
              <span class="menu-name">{{ menu.name }}</span>
              <span v-if="!menu.is_active" class="badge badge-neutral">หมด/งดขาย</span>
            </div>
            <div class="menu-right">
              <strong class="menu-price tabular-nums">{{ formatTHB(menu.price) }}</strong>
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
  gap: 0.45rem;
  padding: 0.55rem 1rem;
  border-radius: var(--border-radius);
  background: var(--mango-light);
  border: 1px solid var(--mango-accent);
  color: var(--mango-dark);
  text-decoration: none;
  font-size: 0.875rem;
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
  flex-wrap: wrap;
}

.menu-name {
  font-size: 0.9rem;
  font-weight: 600;
  color: var(--text-main);
}

.menu-right {
  display: flex;
  align-items: center;
  gap: 0.65rem;
  flex-shrink: 0;
}

.menu-price {
  font-size: 0.92rem;
  font-weight: 700;
  color: var(--primary-color);
}

.quick-log-btn {
  display: inline-flex;
  align-items: center;
  gap: 0.25rem;
  min-height: 34px;
  padding: 0.25rem 0.65rem;
  border-radius: var(--border-radius-full);
  border: 1px solid var(--primary-color);
  background: var(--surface-card);
  color: var(--primary-color);
  font-family: inherit;
  font-size: 0.75rem;
  font-weight: 600;
  cursor: pointer;
}

.quick-log-btn:hover {
  background: var(--primary-color);
  color: #ffffff;
}
</style>
