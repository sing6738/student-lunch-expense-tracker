import { formatTHB, formatNumberTH } from '@/utils/currency'
import {
  formatDateTH,
  formatDateShortTH,
  formatDateInput,
  getBangkokTodayStr,
  getBangkokYearMonth,
  getBangkokHour,
} from '@/utils/date'

export { getBangkokTodayStr, getBangkokYearMonth, getBangkokHour }

export function useFormat() {
  return {
    formatTHB,
    formatNumberTH,
    formatDateTH,
    formatDateShortTH,
    formatDateInput,
    getBangkokTodayStr,
    getBangkokYearMonth,
    getBangkokHour,
  }
}

