import type { ExpenseCategory } from '@/types/expense'

export const EXPENSE_CATEGORIES = [
  { value: 'rice', label: 'ข้าว/อาหารจานเดียว', icon: 'pi-box' },
  { value: 'noodle', label: 'ก๋วยเตี๋ยว/เส้น', icon: 'pi-list' },
  { value: 'snack', label: 'ของว่าง/ขนม', icon: 'pi-star' },
  { value: 'drink', label: 'เครื่องดื่ม', icon: 'pi-inbox' },
  { value: 'fruit', label: 'ผลไม้', icon: 'pi-apple' },
  { value: 'other', label: 'อื่นๆ', icon: 'pi-tag' },
]

export const CATEGORY_COLORS: Record<string, string> = {
  rice: '#163E32',
  noodle: '#B45309',
  snack: '#9A5B25',
  drink: '#1D6FA5',
  fruit: '#2E7D4F',
  other: '#52605B',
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
