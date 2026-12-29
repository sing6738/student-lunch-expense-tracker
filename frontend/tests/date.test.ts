import { describe, it } from 'node:test'
import assert from 'node:assert/strict'
import {
  getBangkokTodayStr,
  getBangkokYearMonth,
  getBangkokHour,
  formatDateInput,
  parseDateInput,
  formatDateTH,
  formatDateShortTH,
} from '../src/utils/date.ts'

describe('Asia/Bangkok timezone date utilities', () => {
  const afterBangkokMidnight = new Date('2026-12-28T18:30:00Z') // 2026-12-29 01:30 ICT
  const beforeBangkokMidnight = new Date('2026-12-28T16:59:00Z') // 2026-12-28 23:59 ICT

  it('returns Asia/Bangkok calendar day, year/month, and hour across UTC midnight boundaries', () => {
    assert.equal(getBangkokTodayStr(afterBangkokMidnight), '2026-12-29')
    assert.deepEqual(getBangkokYearMonth(afterBangkokMidnight), { year: 2026, month: 12 })
    assert.equal(getBangkokHour(afterBangkokMidnight), 1)

    assert.equal(getBangkokTodayStr(beforeBangkokMidnight), '2026-12-28')
    assert.deepEqual(getBangkokYearMonth(beforeBangkokMidnight), { year: 2026, month: 12 })
    assert.equal(getBangkokHour(beforeBangkokMidnight), 23)
  })

  it('keeps midnight-to-7AM Bangkok timestamps on the Bangkok date in formatDateInput', () => {
    assert.equal(formatDateInput(afterBangkokMidnight), '2026-12-29')
    assert.equal(formatDateInput('2026-12-28T18:30:00Z'), '2026-12-29')
    assert.equal(formatDateInput('2026-12-28T16:59:00Z'), '2026-12-28')
    assert.equal(formatDateInput(beforeBangkokMidnight), '2026-12-28')
    assert.equal(formatDateInput('2026-12-29'), '2026-12-29')
    assert.equal(formatDateInput('2026-02-31'), '')
    assert.equal(formatDateInput(new Date('invalid')), '')
  })

  it('never shifts plain YYYY-MM-DD strings backward when parsing or formatting in Thai', () => {
    const parsed = parseDateInput('2026-12-29')
    assert.equal(getBangkokTodayStr(parsed), '2026-12-29')
    assert.equal(formatDateInput(parsed), '2026-12-29')
    // Stored as 12:00 ICT (05:00 UTC) so formatting in Bangkok or UTC stays on Dec 29
    assert.equal(parsed.toISOString(), '2026-12-29T05:00:00.000Z')

    const longStr = formatDateTH('2026-12-29')
    const shortStr = formatDateShortTH('2026-12-29')
    assert.match(longStr, /29/)
    assert.match(longStr, /ธันวาคม/)
    assert.match(longStr, /2569/)
    assert.match(shortStr, /29/)
    assert.match(shortStr, /ธ\.ค\./)
    assert.match(shortStr, /2569/)
  })

  it('formats UTC timestamps around Bangkok midnight in Thai without backward drift', () => {
    assert.match(formatDateTH(afterBangkokMidnight), /29.*ธันวาคม.*2569/)
    assert.match(formatDateShortTH(afterBangkokMidnight), /29.*ธ\.ค\..*2569/)

    assert.match(formatDateTH(beforeBangkokMidnight), /28.*ธันวาคม.*2569/)
    assert.match(formatDateShortTH(beforeBangkokMidnight), /28.*ธ\.ค\..*2569/)
  })

  it('rejects overflowing calendar dates and invalid date strings safely', () => {
    assert.ok(Number.isNaN(parseDateInput('2026-02-31').getTime()))
    assert.equal(formatDateTH('2026-02-31'), '')
    assert.equal(formatDateShortTH('2026-02-31'), '')
    assert.equal(getBangkokTodayStr(new Date('invalid')), '')
  })
})
