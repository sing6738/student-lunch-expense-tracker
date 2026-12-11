<script setup lang="ts">
import { computed } from 'vue'
import { formatTHB } from '@/utils/currency'
import { formatDateShortTH } from '@/utils/date'
import { EXPENSE_CATEGORIES, CATEGORY_COLORS } from '@/utils/constants'
import type { Expense } from '@/types/expense'
import Button from 'primevue/button'

interface Props {
  expense: Expense
  onEdit?: (expense: Expense) => void
  onDelete?: (expense: Expense) => void
  showActions?: boolean
}

const props = withDefaults(defineProps<Props>(), {
  showActions: true,
})

const emit = defineEmits<{
  edit: [expense: Expense]
  delete: [expense: Expense]
}>()

const categoryInfo = computed(() =>
  EXPENSE_CATEGORIES.find(c => c.value === props.expense.category)
)

const categoryColor = computed(() =>
  categoryInfo.value ? CATEGORY_COLORS[props.expense.category] : '#64748B'
)

function getCategoryEmoji(cat?: string): string {
  switch (cat) {
    case 'rice': return '🍚'
    case 'noodle': return '🍜'
    case 'snack': return '🥪'
    case 'drink': return '🧋'
    case 'fruit': return '🍉'
    default: return '🍴'
  }
}

function handleEdit() {
  if (props.onEdit) props.onEdit(props.expense)
  emit('edit', props.expense)
}

function handleDelete() {
  if (props.onDelete) props.onDelete(props.expense)
  emit('delete', props.expense)
}
</script>

<template>
  <article class="expense-card app-card app-card--interactive">
    <div class="expense-header">
      <div
        class="expense-category"
        :style="{ backgroundColor: categoryColor + '1A', borderColor: categoryColor + '66' }"
        aria-hidden="true"
      >
        <span class="category-emoji">{{ getCategoryEmoji(expense.category) }}</span>
      </div>

      <div class="expense-meta">
        <div class="expense-title-row">
          <span class="expense-menu">{{ expense.menu?.name || 'มื้ออาหาร' }}</span>
        </div>
        <span class="expense-restaurant">{{ expense.restaurant?.name || 'ร้านไม่ระบุ' }}</span>
      </div>

      <div class="expense-amount tabular-nums">
        {{ formatTHB(expense.amount) }}
      </div>
    </div>

    <div class="expense-details">
      <span class="badge badge-neutral">
        <i class="pi pi-tag" aria-hidden="true" />
        {{ categoryInfo?.label || expense.category }}
      </span>
      <span class="expense-date">
        <i class="pi pi-calendar" aria-hidden="true" />
        <span>{{ formatDateShortTH(expense.date) }}</span>
      </span>
      <span v-if="expense.note" class="expense-note">
        <i class="pi pi-comment" aria-hidden="true" />
        <span>{{ expense.note }}</span>
      </span>
    </div>

    <div v-if="showActions" class="expense-actions">
      <Button
        label="แก้ไข"
        icon="pi pi-pencil"
        size="small"
        text
        @click="handleEdit"
      />
      <Button
        label="ลบ"
        icon="pi pi-trash"
        size="small"
        text
        severity="danger"
        @click="handleDelete"
      />
    </div>
  </article>
</template>

<style scoped>
.expense-card {
  padding: 1rem 1.1rem;
}

.expense-header {
  display: flex;
  align-items: center;
  gap: 0.85rem;
  margin-bottom: 0.75rem;
}

.expense-category {
  width: 44px;
  height: 44px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  border: 1.5px solid;
  flex-shrink: 0;
}

.category-emoji {
  font-size: 1.25rem;
  line-height: 1;
}

.expense-meta {
  flex: 1;
  min-width: 0;
}

.expense-menu {
  display: block;
  font-weight: 700;
  font-size: 0.98rem;
  color: var(--text-main);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.expense-restaurant {
  display: block;
  font-size: 0.82rem;
  color: var(--text-muted);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.expense-amount {
  font-weight: 700;
  font-size: 1.125rem;
  color: var(--primary-color);
  flex-shrink: 0;
}

.expense-details {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.5rem 0.85rem;
  font-size: 0.82rem;
  color: var(--text-muted);
}

.expense-date,
.expense-note {
  display: inline-flex;
  align-items: center;
  gap: 0.35rem;
}

.expense-note {
  max-width: 100%;
  word-break: break-word;
}

.expense-actions {
  display: flex;
  justify-content: flex-end;
  gap: 0.35rem;
  margin-top: 0.85rem;
  padding-top: 0.75rem;
  border-top: 1px solid var(--surface-border);
}
</style>
