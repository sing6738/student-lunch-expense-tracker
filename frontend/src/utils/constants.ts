import type { ExpenseCategory } from '@/types/expense'

export const EXPENSE_CATEGORIES = [
  { value: 'rice', label: 'ข้าว/อาหารจานเดียว', icon: 'pi-box' },
  { value: 'noodle', label: 'ก๋วยเตี๋ยว/เส้น', icon: 'pi-list' },
  { value: 'snack', label: 'ของว่าง/ขนม', icon: 'pi-star' },
  { value: 'drink', label: 'เครื่องดื่ม', icon: 'pi-inbox' },
  { value: 'fruit', label: 'ผลไม้', icon: 'pi-apple' },
  { value: 'online', label: 'สั่งของออนไลน์', icon: 'pi-shopping-bag' },
  { value: 'other', label: 'อื่นๆ', icon: 'pi-tag' },
]

export const CATEGORY_COLORS: Record<string, string> = {
  rice: '#163E32',
  noodle: '#B45309',
  snack: '#9A5B25',
  drink: '#1D6FA5',
  fruit: '#2E7D4F',
  online: '#8C5B10',
  other: '#52605B',
}

const LEGACY_CATEGORY_MAP: Record<string, ExpenseCategory> = {
  rice: 'rice',
  noodle: 'noodle',
  snack: 'snack',
  drink: 'drink',
  fruit: 'fruit',
  online: 'online',
  other: 'other',
  'อาหาร': 'rice',
  'ข้าว': 'rice',
  'ข้าว/อาหารจานเดียว': 'rice',
  'ก๋วยเตี๋ยว': 'noodle',
  'ก๋วยเตี๋ยว/เส้น': 'noodle',
  'ของว่าง': 'snack',
  'ของว่าง/ขนม': 'snack',
  'ขนม': 'snack',
  'ของทอด': 'snack',
  'เครื่องดื่ม': 'drink',
  'ผลไม้': 'fruit',
  'สั่งของออนไลน์': 'online',
  'ออนไลน์': 'online',
  'อื่นๆ': 'other',
}

export function normalizeCategory(value?: string | null): ExpenseCategory {
  if (!value) return 'other'
  const cleaned = value.trim().toLowerCase()
  return LEGACY_CATEGORY_MAP[cleaned] || 'other'
}

export function getCategoryMeta(value?: string | null) {
  const key = normalizeCategory(value)
  const meta = EXPENSE_CATEGORIES.find((c) => c.value === key) || EXPENSE_CATEGORIES[EXPENSE_CATEGORIES.length - 1]
  return {
    ...meta,
    key,
    color: CATEGORY_COLORS[key] || CATEGORY_COLORS.other,
  }
}

export function inferCategoryFromName(name: string): ExpenseCategory {
  const n = (name || '').toLowerCase()
  if (
    n.includes('ก๋วยเตี๋ยว') ||
    n.includes('บะหมี่') ||
    n.includes('เส้น') ||
    n.includes('ราดหน้า') ||
    n.includes('ผัดซีอิ๊ว')
  ) {
    return 'noodle'
  }
  if (
    n.includes('น้ำ') ||
    n.includes('ชา') ||
    n.includes('กาแฟ') ||
    n.includes('นม') ||
    n.includes('โอวันติน') ||
    n.includes('โกโก้')
  ) {
    return 'drink'
  }
  if (n.includes('ผลไม้') || n.includes('แตงโม') || n.includes('มะม่วง')) {
    return 'fruit'
  }
  if (
    n.includes('ขนม') ||
    n.includes('ทอด') ||
    n.includes('ลูกชิ้น') ||
    n.includes('ไส้กรอก') ||
    n.includes('ปัง') ||
    n.includes('เฟรนช์ฟรายส์')
  ) {
    return 'snack'
  }
  return 'rice'
}

export const ORDER_STATUSES = [
  { value: 'ordered', label: 'สั่งแล้ว', color: 'warn' },
  { value: 'shipping', label: 'กำลังส่ง', color: 'info' },
  { value: 'delivered', label: 'ส่งถึงแล้ว', color: 'success' },
  { value: 'cancelled', label: 'ยกเลิก', color: 'danger' },
]

export const SYSTEM_RESTAURANT_NAMES = ['สั่งของออนไลน์', 'Telegram Bot'] as const

const SYSTEM_RESTAURANT_NAMES_LOWER = new Set(
  SYSTEM_RESTAURANT_NAMES.map((name) => name.toLowerCase())
)

export function isSystemRestaurantName(name?: string | null): boolean {
  return SYSTEM_RESTAURANT_NAMES_LOWER.has((name ?? '').trim().toLowerCase())
}

