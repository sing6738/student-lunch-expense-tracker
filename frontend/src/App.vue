<script setup lang="ts">
import { RouterView } from 'vue-router'
import Toast from 'primevue/toast'
import ConfirmDialog from 'primevue/confirmdialog'
import AppHeader from '@/components/common/AppHeader.vue'
import AppFooter from '@/components/common/AppFooter.vue'
import MobileNavBar from '@/components/common/MobileNavBar.vue'
import { useOffline, getOfflineQueueCount } from '@/composables/useOffline'
import { useAuthStore } from '@/stores/auth'
import { useExpensesStore } from '@/stores/expenses'

const authStore = useAuthStore()
const expensesStore = useExpensesStore()

useOffline(async () => {
  if (!authStore.isAuthenticated) {
    return { synced: 0, remaining: await getOfflineQueueCount() }
  }
  return expensesStore.syncQueue()
})
</script>

<template>
  <div class="app-container">
    <AppHeader />

    <main class="main-content">
      <RouterView v-slot="{ Component }">
        <Transition name="page-transition" mode="out-in">
          <component :is="Component" />
        </Transition>
      </RouterView>
    </main>

    <AppFooter />
    <MobileNavBar />

    <!-- Global UI Components -->
    <Toast position="top-center" />
    <ConfirmDialog />
  </div>
</template>

<style scoped>
.app-container {
  display: flex;
  flex-direction: column;
  min-height: 100vh;
  min-height: 100dvh;
  width: 100%;
  overflow-x: clip;
  position: relative;
  background-color: var(--surface-ground);
}

.main-content {
  flex: 1;
  padding: 1rem 0.875rem;
  max-width: var(--container-max);
  margin: 0 auto;
  width: 100%;
  min-width: 0;
  /* Ensure padding on mobile so content isn't covered by bottom nav */
  padding-bottom: calc(var(--mobile-nav-height) + var(--safe-bottom) + 1.5rem);
}

@media (min-width: 768px) {
  .main-content {
    padding: 1.75rem 1.25rem 2.5rem;
  }
}
</style>
