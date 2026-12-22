<script setup lang="ts">
import ExpenseCard from './ExpenseCard.vue'
import EmptyState from '@/components/common/EmptyState.vue'
import LoadingSpinner from '@/components/common/LoadingSpinner.vue'
import type { Expense } from '@/types/expense'

interface Props {
  expenses: Expense[]
  loading?: boolean
  emptyTitle?: string
  emptyMessage?: string
  emptyActionLabel?: string
  onEdit?: (expense: Expense) => void
  onDelete?: (expense: Expense) => void
  showActions?: boolean
}

withDefaults(defineProps<Props>(), {
  loading: false,
  emptyTitle: 'ยังไม่มีรายจ่าย',
  emptyMessage: 'เริ่มบันทึกรายจ่ายมื้อเที่ยงวันนี้ได้เลย',
  emptyActionLabel: 'เพิ่มรายจ่ายแรก',
  showActions: true,
})

const emit = defineEmits<{
  'add-new': []
  edit: [expense: Expense]
  delete: [expense: Expense]
}>()
</script>

<template>
  <div class="expense-list">
    <LoadingSpinner v-if="loading" :size="36" label="กำลังโหลดรายการ..." />

    <div v-else-if="expenses.length === 0" class="empty-container app-card">
      <EmptyState
        icon="pi pi-receipt"
        :title="emptyTitle"
        :message="emptyMessage"
        :action-label="emptyActionLabel"
        action-icon="pi pi-plus"
        :on-action="() => emit('add-new')"
      />
    </div>

    <TransitionGroup v-else name="list-motion" tag="div" class="expense-cards">
      <ExpenseCard
        v-for="expense in expenses"
        :key="expense.id"
        :expense="expense"
        :show-actions="showActions"
        :on-edit="onEdit"
        :on-delete="onDelete"
        @edit="emit('edit', $event)"
        @delete="emit('delete', $event)"
      />
    </TransitionGroup>
  </div>
</template>

<style scoped>
.expense-list {
  width: 100%;
}

.expense-cards {
  display: flex;
  flex-direction: column;
  gap: 0.75rem;
}

.empty-container {
  padding: 1rem;
}
</style>
