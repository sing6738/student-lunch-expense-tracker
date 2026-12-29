<script setup lang="ts">
import BrandMark from '@/components/common/BrandMark.vue'

const currentYear = new Date().getFullYear()
</script>

<template>
  <footer class="app-footer">
    <div class="footer-content">
      <div class="footer-brand">
        <BrandMark :size="15" class="footer-logo" />
        <span class="footer-title">LunchTrack</span>
        <span class="footer-sep" aria-hidden="true">|</span>
        <span class="footer-desc">ระบบบันทึกรายจ่ายและวางแผนงบอาหารกลางวัน</span>
      </div>
      <p class="footer-sub tabular-nums">&copy; {{ currentYear }} Student Lunch Expense Tracker</p>
    </div>
  </footer>
</template>

<style scoped>
.app-footer {
  padding: 1.35rem 1.25rem;
  color: var(--text-muted);
  font-size: 0.8rem;
  margin-top: auto;
  border-top: 1px solid var(--surface-border);
  background-color: transparent;
  display: none;
}

@media (min-width: 768px) {
  .app-footer {
    display: block;
  }
}

.footer-content {
  max-width: var(--container-max);
  margin: 0 auto;
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 1rem;
}

.footer-brand {
  display: flex;
  align-items: center;
  gap: 0.55rem;
}

.footer-logo {
  color: var(--primary-color);
  opacity: 0.9;
}

.footer-title {
  font-weight: 700;
  color: var(--text-main);
  letter-spacing: -0.01em;
}

.footer-sep {
  color: var(--surface-border-strong);
}

.footer-desc {
  color: var(--text-muted);
}

.footer-sub {
  margin: 0;
  font-size: 0.76rem;
  color: var(--text-light);
  letter-spacing: 0;
}
</style>
