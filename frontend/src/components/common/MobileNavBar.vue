<script setup lang="ts">
import { useAuthStore } from '@/stores/auth'
import CategoryIcon from '@/components/common/CategoryIcon.vue'

const authStore = useAuthStore()
</script>

<template>
  <nav v-if="authStore.isAuthenticated" class="mobile-nav-bar" aria-label="แถบนำทางล่าง">
    <div class="mobile-nav-backdrop" aria-hidden="true"></div>
    <div class="nav-content">
      <!-- 1. วันนี้ -->
      <router-link to="/" class="nav-tab" exact-active-class="tab-active">
        <div class="tab-icon-wrap">
          <i class="pi pi-home" aria-hidden="true"></i>
        </div>
        <span class="tab-label">วันนี้</span>
      </router-link>

      <!-- 2. ประวัติ -->
      <router-link to="/history" class="nav-tab" active-class="tab-active">
        <div class="tab-icon-wrap">
          <i class="pi pi-history" aria-hidden="true"></i>
        </div>
        <span class="tab-label">ประวัติ</span>
      </router-link>

      <!-- 3. ปุ่มบันทึก (Center Action) -->
      <router-link
        to="/expenses/add"
        class="nav-fab"
        active-class="fab-active"
        aria-label="บันทึกมื้อกลางวัน"
      >
        <div class="fab-circle">
          <i class="pi pi-plus" aria-hidden="true"></i>
        </div>
        <span class="fab-label">บันทึก</span>
      </router-link>

      <!-- 4. สุ่มเมนู -->
      <router-link to="/what-to-eat" class="nav-tab" active-class="tab-active">
        <div class="tab-icon-wrap">
          <CategoryIcon name="shuffle" :size="18" />
        </div>
        <span class="tab-label">สุ่มเมนู</span>
      </router-link>

      <!-- 5. สถิติ -->
      <router-link to="/analytics" class="nav-tab" active-class="tab-active">
        <div class="tab-icon-wrap">
          <i class="pi pi-chart-bar" aria-hidden="true"></i>
        </div>
        <span class="tab-label">สถิติ</span>
      </router-link>
    </div>
  </nav>
</template>

<style scoped>
.mobile-nav-bar {
  position: fixed;
  bottom: 0;
  left: 0;
  right: 0;
  z-index: 45;
  padding-bottom: max(0.35rem, var(--safe-bottom));
}

.mobile-nav-backdrop {
  position: absolute;
  inset: 0;
  z-index: 0;
  pointer-events: none;
  background-color: rgba(255, 255, 255, 0.96);
  backdrop-filter: blur(8px);
  -webkit-backdrop-filter: blur(8px);
  border-top: 1px solid var(--surface-border);
  box-shadow: 0 -4px 16px rgba(18, 28, 24, 0.05);
  /* Own compositor layer so the blur doesn't repaint on every scroll frame */
  transform: translateZ(0);
  contain: layout paint;
}

@media (min-width: 768px) {
  .mobile-nav-bar {
    display: none;
  }
}

.nav-content {
  display: flex;
  justify-content: space-around;
  align-items: center;
  height: 58px;
  position: relative;
  z-index: 1;
  max-width: 500px;
  margin: 0 auto;
  padding: 0 0.5rem;
}

.nav-tab {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  text-decoration: none;
  color: var(--text-muted);
  flex: 1;
  height: 100%;
  min-height: 44px;
  transition: color var(--transition-fast);
  position: relative;
  border-radius: var(--border-radius-sm);
}

.tab-icon-wrap {
  display: flex;
  align-items: center;
  justify-content: center;
  width: 42px;
  height: 26px;
  border-radius: var(--border-radius-full);
  transition:
    background-color var(--transition-fast),
    transform var(--duration-base) var(--ease-spring);
}

.tab-icon-wrap i {
  font-size: 1.1rem;
}

.tab-label {
  font-size: 0.68rem;
  font-weight: 500;
  margin-top: 2px;
  line-height: 1.15;
}

.tab-active {
  color: var(--primary-color);
  font-weight: 600;
}

.tab-active .tab-icon-wrap {
  background-color: var(--primary-light);
  transform: translate3d(0, -1px, 0) scale(1.04);
}

.tab-active .tab-label {
  font-weight: 700;
}

.nav-tab:active .tab-icon-wrap {
  transform: scale(0.9);
  transition-duration: var(--duration-instant);
}

/* Center FAB */
.nav-fab {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  text-decoration: none;
  margin-top: -20px;
  flex: 1;
  position: relative;
  min-height: 44px;
}

.fab-circle {
  width: 46px;
  height: 46px;
  border-radius: 50%;
  background-color: var(--primary-color);
  color: #ffffff;
  display: flex;
  align-items: center;
  justify-content: center;
  box-shadow: 0 4px 14px rgba(22, 62, 50, 0.28), 0 1px 3px rgba(18, 28, 24, 0.12);
  border: 3px solid #ffffff;
  transition:
    transform var(--duration-base) var(--ease-spring),
    background-color var(--transition-fast),
    box-shadow var(--transition-fast);
}

.fab-circle i {
  font-size: 1.2rem;
  font-weight: 700;
}

.fab-active .fab-circle {
  background-color: var(--primary-color-hover);
  box-shadow: 0 6px 18px rgba(22, 62, 50, 0.36);
  transform: translate3d(0, -1px, 0) scale(1.05);
}

.nav-fab:active .fab-circle {
  transform: scale(0.92);
  transition-duration: 90ms;
}

.fab-label {
  font-size: 0.68rem;
  font-weight: 600;
  color: var(--primary-color);
  margin-top: 2px;
  line-height: 1.15;
}
</style>
