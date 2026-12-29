<script setup lang="ts">
import { useRouter } from 'vue-router'
import Button from 'primevue/button'

const router = useRouter()
</script>

<template>
  <div class="not-found-page">
    <div class="not-found-card app-card stagger-enter">
      <p class="not-found-code tabular-nums stagger-enter" style="--stagger: 0" aria-hidden="true">404</p>
      <div class="not-found-rule stagger-enter" style="--stagger: 1" aria-hidden="true"></div>
      <h1 class="not-found-title stagger-enter" style="--stagger: 1">ไม่พบหน้าที่คุณต้องการ</h1>
      <p class="not-found-desc stagger-enter" style="--stagger: 2">
        หน้านี้อาจถูกย้าย ลบออก หรือลิงก์ไม่ถูกต้อง กรุณากลับไปยังหน้าหลักหรือประวัติรายจ่ายเพื่อใช้งานต่อ
      </p>
      <div class="not-found-actions stagger-enter" style="--stagger: 3">
        <Button
          label="กลับหน้าหลัก"
          icon="pi pi-home"
          class="not-found-btn"
          @click="router.push('/')"
        />
        <Button
          label="ดูประวัติรายจ่าย"
          icon="pi pi-history"
          outlined
          class="not-found-btn"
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
  padding: 2.5rem 1.75rem;
  border-radius: var(--border-radius-lg);
  border-top: 3px solid var(--primary-color);
  box-shadow: var(--shadow-md);
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 0.75rem;
}

.not-found-code {
  margin: 0;
  font-size: 3.5rem;
  font-weight: 800;
  line-height: 1;
  color: var(--primary-color);
  letter-spacing: -0.04em;
}

.not-found-rule {
  width: 40px;
  height: 2px;
  border-radius: var(--border-radius-full);
  background: var(--mango-accent);
  margin: 0.15rem 0;
}

.not-found-title {
  font-size: 1.35rem;
  font-weight: 700;
  color: var(--text-main);
  margin: 0.25rem 0 0;
}

.not-found-desc {
  font-size: 0.9rem;
  color: var(--text-muted);
  margin: 0;
  max-width: 320px;
  line-height: 1.6;
}

.not-found-actions {
  display: flex;
  flex-direction: column;
  gap: 0.65rem;
  margin-top: 0.9rem;
  width: 100%;
}

@media (min-width: 440px) {
  .not-found-actions {
    flex-direction: row;
    justify-content: center;
  }
}

.not-found-btn {
  min-height: 44px;
}
</style>
