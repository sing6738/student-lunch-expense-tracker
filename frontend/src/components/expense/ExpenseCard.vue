<script setup lang="ts">
import { computed } from 'vue'
import { formatTHB } from '@/utils/currency'
import { formatDateShortTH } from '@/utils/date'
import { getCategoryMeta } from '@/utils/constants'
import type { Expense } from '@/types/expense'
import CategoryIcon from '@/components/common/CategoryIcon.vue'
import Button from 'primevue/button'

interface Props {
  expense: Expense
  showActions?: boolean
}

const props = withDefaults(defineProps<Props>(), {
  showActions: true,
})

const emit = defineEmits<{
  edit: [expense: Expense]
  delete: [expense: Expense]
}>()

const categoryInfo = computed(() => getCategoryMeta(props.expense.category))
const categoryColor = computed(() => categoryInfo.value.color)
const menuLabel = computed(() => props.expense.menu?.name || 'มื้ออาหาร')

function handleEdit() {
  emit('edit', props.expense)
}

function handleDelete() {
  emit('delete', props.expense)
}
</script>

<template>
  <article class="expense-card app-card">
    <div class="expense-main">
      <div
        class="expense-category"
        :style="{ backgroundColor: categoryColor + '14', color: categoryColor }"
        aria-hidden="true"
      >
        <CategoryIcon :name="categoryInfo.key" :size="19" />
      </div>

      <div class="expense-meta">
        <h3 class="expense-menu">{{ menuLabel }}</h3>
        <p class="expense-restaurant">{{ expense.restaurant?.name || 'ร้านไม่ระบุ' }}</p>
      </div>

      <div class="expense-amount-col">
        <span class="expense-amount tabular-nums">{{ formatTHB(expense.amount) }}</span>
        <span class="expense-date tabular-nums">{{ formatDateShortTH(expense.date) }}</span>
      </div>
    </div>

    <div class="expense-footer">
      <div class="expense-details">
        <span
          class="expense-cat-pill"
          :style="{ backgroundColor: categoryColor + '14', color: categoryColor }"
        >
          {{ categoryInfo?.label || expense.category }}
        </span>
        <span v-if="expense.note" class="expense-note">
          <i class="pi pi-comment" aria-hidden="true" />
          <span>{{ expense.note }}</span>
        </span>
      </div>

      <div v-if="showActions" class="expense-actions">
        <Button
          type="button"
          label="แก้ไข"
          icon="pi pi-pencil"
          size="small"
          text
          class="card-action-btn"
          :aria-label="`แก้ไข ${menuLabel}`"
          @click="handleEdit"
        />
        <Button
          type="button"
          label="ลบ"
          icon="pi pi-trash"
          size="small"
          text
          severity="danger"
          class="card-action-btn"
          :aria-label="`ลบ ${menuLabel}`"
          @click="handleDelete"
        />
      </div>
    </div>
  </article>
</template>

<style scoped>
.expense-card {
  padding: 0.95rem 1rem 0.65rem;
  border: 1px solid var(--surface-border);
  border-radius: var(--border-radius);
  background: var(--surface-card);
  box-shadow: var(--shadow-xs);
  transition:
    box-shadow var(--transition-fast),
    border-color var(--transition-fast),
    transform var(--duration-instant) var(--ease-out-quart);
}

.expense-card:hover {
  border-color: var(--surface-border-strong);
  box-shadow: var(--shadow-sm);
}

.expense-card:active {
  transform: scale(0.992);
}

.expense-main {
  display: flex;
  align-items: flex-start;
  gap: 0.8rem;
}

.expense-category {
  width: 40px;
  height: 40px;
  border-radius: 10px;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  margin-top: 0.1rem;
}

.expense-meta {
  flex: 1;
  min-width: 0;
}

.expense-menu {
  margin: 0;
  font-weight: 700;
  font-size: 0.95rem;
  line-height: 1.35;
  color: var(--text-main);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.expense-restaurant {
  margin: 0.12rem 0 0;
  font-size: 0.8rem;
  color: var(--text-muted);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.expense-amount-col {
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  gap: 0.12rem;
  flex-shrink: 0;
}

.expense-amount {
  font-weight: 700;
  font-size: 1.06rem;
  line-height: 1.25;
  color: var(--primary-color);
}

.expense-date {
  font-size: 0.74rem;
  color: var(--text-muted);
  white-space: nowrap;
}

.expense-footer {
  display: flex;
  flex-direction: column;
  gap: 0.55rem;
  margin-top: 0.75rem;
  padding-top: 0.55rem;
  border-top: 1px dashed var(--surface-border);
}

.expense-details {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.45rem 0.65rem;
  min-width: 0;
}

.expense-cat-pill {
  display: inline-flex;
  align-items: center;
  padding: 0.18rem 0.58rem;
  border-radius: var(--border-radius-full);
  font-size: 0.73rem;
  font-weight: 600;
  line-height: 1.3;
  white-space: nowrap;
}

.expense-note {
  display: inline-flex;
  align-items: center;
  gap: 0.3rem;
  font-size: 0.78rem;
  color: var(--text-muted);
  max-width: 100%;
  word-break: break-word;
}

.expense-actions {
  display: flex;
  align-items: center;
  justify-content: flex-end;
  gap: 0.25rem;
  margin: 0 -0.25rem -0.15rem;
}

.card-action-btn {
  min-height: 44px;
  min-width: 44px;
  padding-inline: 0.85rem;
  transition:
    background-color var(--transition-fast),
    color var(--transition-fast),
    transform var(--duration-instant) var(--ease-out-quart);
}

.card-action-btn:active:not(:disabled) {
  transform: scale(0.96);
}
</style>
