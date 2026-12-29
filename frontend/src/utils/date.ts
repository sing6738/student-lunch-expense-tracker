// date.ts
const BANGKOK_TZ = 'Asia/Bangkok'
const PLAIN_YMD_RE = /^(\d{4})-(\d{2})-(\d{2})$/

const bangkokYmdFormatter = new Intl.DateTimeFormat('en-CA', {
  timeZone: BANGKOK_TZ,
  year: 'numeric',
  month: '2-digit',
  day: '2-digit',
})

const bangkokHourFormatter = new Intl.DateTimeFormat('en-GB', {
  timeZone: BANGKOK_TZ,
  hour: '2-digit',
  hourCycle: 'h23',
})

const thaiLongDateFormatter = new Intl.DateTimeFormat('th-TH-u-ca-buddhist', {
  timeZone: BANGKOK_TZ,
  year: 'numeric',
  month: 'long',
  day: 'numeric',
})

const thaiShortDateFormatter = new Intl.DateTimeFormat('th-TH-u-ca-buddhist', {
  timeZone: BANGKOK_TZ,
  year: 'numeric',
  month: 'short',
  day: 'numeric',
})

function getPart(parts: Intl.DateTimeFormatPart[], type: Intl.DateTimeFormatPartTypes): string {
  return parts.find((p) => p.type === type)?.value ?? ''
}

function parsePlainYmdAsBangkokNoon(value: string): Date | null {
  const match = PLAIN_YMD_RE.exec(value)
  if (!match) return null
  const year = Number(match[1])
  const month = Number(match[2])
  const day = Number(match[3])
  // Construct 12:00 Asia/Bangkok (05:00 UTC) so formatting in Bangkok never shifts days
  const d = new Date(Date.UTC(year, month - 1, day, 5, 0, 0))
  if (
    d.getUTCFullYear() !== year ||
    d.getUTCMonth() !== month - 1 ||
    d.getUTCDate() !== day
  ) {
    return new Date(NaN)
  }
  return d
}

function toValidDate(date: Date | string): Date | null {
  const d = date instanceof Date ? date : parseDateInput(date)
  return isNaN(d.getTime()) ? null : d
}

export function getBangkokTodayStr(now: Date = new Date()): string {
  if (isNaN(now.getTime())) return ''
  const parts = bangkokYmdFormatter.formatToParts(now)
  const y = getPart(parts, 'year')
  const m = getPart(parts, 'month')
  const d = getPart(parts, 'day')
  return y && m && d ? `${y}-${m}-${d}` : bangkokYmdFormatter.format(now)
}

export function getBangkokYearMonth(now: Date = new Date()): { year: number; month: number } {
  const parts = bangkokYmdFormatter.formatToParts(now)
  return {
    year: Number(getPart(parts, 'year')),
    month: Number(getPart(parts, 'month')),
  }
}

export function getBangkokHour(now: Date = new Date()): number {
  const hour = Number(getPart(bangkokHourFormatter.formatToParts(now), 'hour'))
  return hour === 24 ? 0 : hour
}

export function formatDateTH(date: Date | string): string {
  const d = toValidDate(date)
  if (!d) return ''
  return thaiLongDateFormatter.format(d)
}

export function formatDateShortTH(date: Date | string): string {
  const d = toValidDate(date)
  if (!d) return ''
  return thaiShortDateFormatter.format(d)
}

export function formatDateInput(date: Date | string): string {
  if (typeof date === 'string') {
    const trimmed = date.trim()
    const plain = parsePlainYmdAsBangkokNoon(trimmed)
    if (plain) {
      return isNaN(plain.getTime()) ? '' : trimmed
    }
    const parsed = new Date(trimmed)
    return isNaN(parsed.getTime()) ? '' : getBangkokTodayStr(parsed)
  }
  if (isNaN(date.getTime())) return ''
  return getBangkokTodayStr(date)
}

export function parseDateInput(dateString: string): Date {
  const plain = parsePlainYmdAsBangkokNoon(dateString)
  if (plain) return plain
  return new Date(dateString)
}

