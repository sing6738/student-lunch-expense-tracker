import { describe, it } from 'node:test'
import assert from 'node:assert/strict'
import {
  normalizeCategory,
  getCategoryMeta,
  inferCategoryFromName,
  EXPENSE_CATEGORIES,
  SYSTEM_RESTAURANT_NAMES,
  isSystemRestaurantName,
} from '../src/utils/constants.ts'

describe('category normalization and helpers', () => {
  it('maps legacy Thai categories to canonical English keys', () => {
    assert.equal(normalizeCategory('อาหาร'), 'rice')
    assert.equal(normalizeCategory('ก๋วยเตี๋ยว'), 'noodle')
    assert.equal(normalizeCategory('ของว่าง'), 'snack')
    assert.equal(normalizeCategory('เครื่องดื่ม'), 'drink')
    assert.equal(normalizeCategory('ผลไม้'), 'fruit')
    assert.equal(normalizeCategory('สั่งของออนไลน์'), 'online')
    assert.equal(normalizeCategory('อื่นๆ'), 'other')
  })

  it('preserves canonical keys and handles unknown/empty values safely', () => {
    assert.equal(normalizeCategory('rice'), 'rice')
    assert.equal(normalizeCategory('ONLINE'), 'online')
    assert.equal(normalizeCategory(''), 'other')
    assert.equal(normalizeCategory(null), 'other')
    assert.equal(normalizeCategory('unknown-category'), 'other')
  })

  it('returns consistent metadata from getCategoryMeta', () => {
    const meta = getCategoryMeta('เครื่องดื่ม')
    assert.equal(meta.key, 'drink')
    assert.equal(meta.label, 'เครื่องดื่ม')
    assert.ok(meta.color.startsWith('#'))

    const online = getCategoryMeta('สั่งของออนไลน์')
    assert.equal(online.key, 'online')
    assert.equal(online.label, 'สั่งของออนไลน์')
  })

  it('infers categories from Thai menu names', () => {
    assert.equal(inferCategoryFromName('ก๋วยเตี๋ยวเรือ'), 'noodle')
    assert.equal(inferCategoryFromName('ชาเย็น'), 'drink')
    assert.equal(inferCategoryFromName('ลูกชิ้นทอด'), 'snack')
    assert.equal(inferCategoryFromName('แตงโม'), 'fruit')
    assert.equal(inferCategoryFromName('ข้าวกะเพราหมูกรอบ'), 'rice')
  })

  it('includes online category in EXPENSE_CATEGORIES', () => {
    assert.ok(EXPENSE_CATEGORIES.some((c) => c.value === 'online'))
  })

  it('identifies reserved system restaurant names case-insensitively', () => {
    assert.deepEqual([...SYSTEM_RESTAURANT_NAMES], ['สั่งของออนไลน์', 'Telegram Bot'])
    assert.equal(isSystemRestaurantName('สั่งของออนไลน์'), true)
    assert.equal(isSystemRestaurantName('  telegram bot  '), true)
    assert.equal(isSystemRestaurantName('ข้าวราดแกง'), false)
    assert.equal(isSystemRestaurantName(null), false)
  })
})
