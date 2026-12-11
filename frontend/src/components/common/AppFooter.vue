<template>
  <footer class="app-footer">
    <div class="footer-content">
      <p class="footer-copy">🍱 LunchTrack • เพื่อนคู่ใจมื้อเที่ยงนักเรียน</p>
      <p class="footer-sub">&copy; 2026 Student Lunch Expense Tracker</p>
    </div>
  </footer>
</template>

<style scoped>
.app-footer {
  text-align: center;
  padding: 1.35rem 1rem;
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
  gap: 0.5rem;
}

.footer-copy {
  font-weight: 600;
  color: var(--text-main);
  margin: 0;
}

.footer-sub {
  margin: 0;
  font-size: 0.75rem;
  color: var(--text-light);
}
</style>
