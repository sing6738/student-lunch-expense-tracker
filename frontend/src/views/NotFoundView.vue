<script setup lang="ts">
import { useRouter } from 'vue-router'
import Button from 'primevue/button'

const router = useRouter()
</script>

<template>
  <div class="not-found-page">
    <div class="not-found-card app-card stagger-enter">
      <div class="not-found-badge" aria-hidden="true">
        <i class="pi pi-compass"></i>
      </div>
      <span class="badge badge-neutral">404 Not Found</span>
      <h1 class="not-found-title">ไม่พบหน้าที่คุณต้องการ</h1>
      <p class="not-found-desc">
        หน้านี้อาจถูกย้าย ลบออก หรือลิงก์ไม่ถูกต้อง กรุณากลับไปยังหน้าหลักเพื่อใช้งานต่อ
      </p>
      <div class="not-found-actions">
        <Button
          label="กลับหน้าหลัก"
          icon="pi pi-home"
          @click="router.push('/')"
        />
        <Button
          label="ดูประวัติรายจ่าย"
          icon="pi pi-history"
          class="p-button-outlined"
          @click="router.push('/history')"
        />
      </div>
    </div>
  </div>
</template>

<style scoped>
.not-found-page {
  min-height: calc(100dvh - 180px);
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 1.5rem 0.5rem;
}

.not-found-card {
  width: 100%;
  max-width: 440px;
  text-align: center;
  padding: 2.5rem 1.5rem;
  border-radius: var(--border-radius-lg);
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 0.75rem;
}

.not-found-badge {
  width: 64px;
  height: 64px;
  border-radius: 16px;
  background: var(--primary-light);
  color: var(--primary-color);
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 1.85rem;
  margin-bottom: 0.25rem;
}

.not-found-title {
  font-size: 1.4rem;
  font-weight: 700;
  color: var(--text-main);
  margin: 0.25rem 0 0;
}

.not-found-desc {
  font-size: 0.9rem;
  color: var(--text-muted);
  margin: 0;
  max-width: 320px;
  line-height: 1.55;
}

.not-found-actions {
  display: flex;
  flex-wrap: wrap;
  justify-content: center;
  gap: 0.75rem;
  margin-top: 0.75rem;
  width: 100%;
}
</style>
