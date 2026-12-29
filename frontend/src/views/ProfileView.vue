<script setup lang="ts">
import { ref, computed, onMounted, onUnmounted } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
import { useBudgetStore } from '@/stores/budget'
import { profileApi } from '@/api/profile'
import { useFormat } from '@/composables/useFormat'
import LoadingSpinner from '@/components/common/LoadingSpinner.vue'
import InputText from 'primevue/inputtext'
import InputNumber from 'primevue/inputnumber'
import Password from 'primevue/password'
import Button from 'primevue/button'
import { useToast } from 'primevue/usetoast'

const router = useRouter()
const authStore = useAuthStore()
const budgetStore = useBudgetStore()
const { formatTHB } = useFormat()
const toast = useToast()

const loading = ref(true)
const saving = ref(false)
const loadError = ref<string | null>(null)

const username = ref('')
const email = ref('')
const dailyBudget = ref<number | null>(null)
const wishlistName = ref('')
const wishlistPrice = ref<number | null>(null)
const newPassword = ref('')
const confirmPassword = ref('')

// Telegram linking state
const telegramLinked = ref(false)
const telegramCode = ref<string | null>(null)
const telegramCodeExpiresAt = ref<string | null>(null)
const telegramLoading = ref(false)
const copiedTelegram = ref(false)
const nowMs = ref(Date.now())

let countdownTimer: ReturnType<typeof setInterval> | null = null
let copyResetTimer: ReturnType<typeof setTimeout> | null = null

const initials = computed(() => {
  const name = username.value || authStore.user?.username || 'U'
  return name.slice(0, 2).toUpperCase()
})

const telegramExpiresMs = computed(() => {
  if (!telegramCodeExpiresAt.value) return null
  const ms = new Date(telegramCodeExpiresAt.value).getTime()
  return Number.isFinite(ms) ? ms : null
})

const telegramRemainingSeconds = computed(() => {
  if (telegramExpiresMs.value === null) return 0
  return Math.max(0, Math.floor((telegramExpiresMs.value - nowMs.value) / 1000))
})

const isTelegramCodeExpired = computed(() => {
  return telegramExpiresMs.value !== null && telegramRemainingSeconds.value <= 0
})

const telegramCountdownText = computed(() => {
  const total = telegramRemainingSeconds.value
  const mins = Math.floor(total / 60)
  const secs = total % 60
  return `${String(mins).padStart(2, '0')}:${String(secs).padStart(2, '0')}`
})

const telegramExpiryBangkokText = computed(() => {
  if (telegramExpiresMs.value === null) return ''
  return new Intl.DateTimeFormat('th-TH', {
    timeZone: 'Asia/Bangkok',
    hour: '2-digit',
    minute: '2-digit',
    hour12: false,
  }).format(new Date(telegramExpiresMs.value))
})

function stopCountdown() {
  if (countdownTimer !== null) {
    clearInterval(countdownTimer)
    countdownTimer = null
  }
}

function startCountdown() {
  stopCountdown()
  nowMs.value = Date.now()
  if (telegramRemainingSeconds.value <= 0) return
  countdownTimer = setInterval(() => {
    nowMs.value = Date.now()
    if (telegramRemainingSeconds.value <= 0) {
      stopCountdown()
    }
  }, 1000)
}

function clearCopyTimer() {
  if (copyResetTimer !== null) {
    clearTimeout(copyResetTimer)
    copyResetTimer = null
  }
}

async function loadProfile() {
  loading.value = true
  loadError.value = null
  try {
    const [res, tgRes] = await Promise.all([
      profileApi.get(),
      profileApi.getTelegramStatus().catch(() => null),
    ])
    const u = res.data.data
    if (u) {
      username.value = u.username || ''
      email.value = u.email || ''
      dailyBudget.value =
        typeof u.daily_budget === 'number' && Number.isFinite(u.daily_budget)
          ? u.daily_budget
          : null
      wishlistName.value = u.wishlist_name || ''
      wishlistPrice.value =
        typeof u.wishlist_price === 'number' && Number.isFinite(u.wishlist_price)
          ? u.wishlist_price
          : null
    }
    if (tgRes?.data?.data) {
      telegramLinked.value = tgRes.data.data.linked
    }
  } catch (err: any) {
    loadError.value = err?.response?.data?.error?.message || 'ไม่สามารถโหลดข้อมูลโปรไฟล์ได้'
  } finally {
    loading.value = false
  }
}

async function handleGenerateTelegramCode() {
  if (telegramLoading.value) return
  telegramLoading.value = true
  try {
    const res = await profileApi.createTelegramCode()
    const payload = res.data.data
    if (payload) {
      telegramCode.value = payload.code
      telegramCodeExpiresAt.value = payload.expires_at
      copiedTelegram.value = false
      clearCopyTimer()
      startCountdown()
      toast.add({
        severity: 'success',
        summary: 'สร้างรหัสเชื่อม Telegram สำเร็จ',
        detail: `ส่งคำสั่ง /link ${payload.code} ในแชตส่วนตัวกับบอทภายใน 10 นาที`,
        life: 5000,
      })
    }
  } catch (err: any) {
    toast.add({
      severity: 'error',
      summary: 'ไม่สามารถสร้างรหัสได้',
      detail: err?.response?.data?.error?.message || 'เกิดข้อผิดพลาด',
      life: 3000,
    })
  } finally {
    telegramLoading.value = false
  }
}

async function copyTelegramCommand() {
  if (!telegramCode.value || isTelegramCodeExpired.value) return
  try {
    await navigator.clipboard.writeText(`/link ${telegramCode.value}`)
    copiedTelegram.value = true
    clearCopyTimer()
    copyResetTimer = setTimeout(() => {
      copiedTelegram.value = false
      copyResetTimer = null
    }, 2000)
    toast.add({ severity: 'info', summary: 'คัดลอกคำสั่งแล้ว', life: 2000 })
  } catch {
    toast.add({ severity: 'warn', summary: 'ไม่สามารถคัดลอกได้ กรุณาคัดลอกเอง', life: 2500 })
  }
}

async function handleUnlinkTelegram() {
  if (telegramLoading.value) return
  telegramLoading.value = true
  try {
    await profileApi.unlinkTelegram()
    telegramLinked.value = false
    telegramCode.value = null
    telegramCodeExpiresAt.value = null
    copiedTelegram.value = false
    stopCountdown()
    clearCopyTimer()
    toast.add({ severity: 'success', summary: 'ยกเลิกการเชื่อม Telegram แล้ว', life: 2500 })
  } catch (err: any) {
    toast.add({
      severity: 'error',
      summary: 'ยกเลิกไม่สำเร็จ',
      detail: err?.response?.data?.error?.message || 'เกิดข้อผิดพลาด',
      life: 3000,
    })
  } finally {
    telegramLoading.value = false
  }
}

async function handleSave() {
  if (saving.value) return

  const trimmedEmail = email.value.trim().toLowerCase()
  const trimmedWishlistName = wishlistName.value.trim()

  if (!trimmedEmail) {
    toast.add({
      severity: 'warn',
      summary: 'กรุณาระบุอีเมล',
      detail: 'กรุณากรอกอีเมลให้ถูกต้องก่อนบันทึก',
      life: 3000,
    })
    return
  }

  if (trimmedEmail.length > 120 || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(trimmedEmail)) {
    toast.add({
      severity: 'warn',
      summary: 'รูปแบบอีเมลไม่ถูกต้อง',
      detail: 'กรุณากรอกอีเมลที่ถูกต้องและไม่เกิน 120 ตัวอักษร',
      life: 3000,
    })
    return
  }

  if (dailyBudget.value !== null && dailyBudget.value < 0) {
    toast.add({
      severity: 'warn',
      summary: 'งบประมาณไม่ถูกต้อง',
      detail: 'งบประมาณรายวันต้องไม่น้อยกว่า 0 บาท',
      life: 3000,
    })
    return
  }

  if (trimmedWishlistName.length > 100) {
    toast.add({
      severity: 'warn',
      summary: 'ชื่อเป้าหมายยาวเกินไป',
      detail: 'กรุณาระบุสิ่งที่อยากได้ไม่เกิน 100 ตัวอักษร',
      life: 3000,
    })
    return
  }

  if (wishlistPrice.value !== null && wishlistPrice.value < 0) {
    toast.add({
      severity: 'warn',
      summary: 'ราคาเป้าหมายไม่ถูกต้อง',
      detail: 'ราคาเป้าหมายต้องไม่น้อยกว่า 0 บาท',
      life: 3000,
    })
    return
  }

  if (newPassword.value || confirmPassword.value) {
    if (newPassword.value.length < 6) {
      toast.add({
        severity: 'warn',
        summary: 'รหัสผ่านสั้นเกินไป',
        detail: 'รหัสผ่านใหม่ต้องมีอย่างน้อย 6 ตัวอักษร',
        life: 3000,
      })
      return
    }
    if (newPassword.value !== confirmPassword.value) {
      toast.add({
        severity: 'warn',
        summary: 'รหัสผ่านไม่ตรงกัน',
        detail: 'กรุณากรอกรหัสผ่านใหม่และยืนยันรหัสผ่านให้ตรงกัน',
        life: 3000,
      })
      return
    }
  }

  saving.value = true
  try {
    const payload: Record<string, any> = {
      email: trimmedEmail,
      daily_budget:
        dailyBudget.value !== null && Number.isFinite(dailyBudget.value)
          ? dailyBudget.value
          : null,
      wishlist_name: trimmedWishlistName,
      wishlist_price:
        wishlistPrice.value !== null && Number.isFinite(wishlistPrice.value)
          ? wishlistPrice.value
          : null,
    }
    if (newPassword.value) {
      payload.password = newPassword.value
    }

    await profileApi.update(payload)
    await authStore.fetchMe()
    await budgetStore.fetchBudgetSummary().catch(() => {})
    email.value = trimmedEmail
    wishlistName.value = trimmedWishlistName
    newPassword.value = ''
    confirmPassword.value = ''

    toast.add({
      severity: 'success',
      summary: 'บันทึกโปรไฟล์สำเร็จ',
      detail: 'อัปเดตข้อมูลส่วนตัวและงบประมาณเรียบร้อยแล้ว',
      life: 3000,
    })
  } catch (err: any) {
    toast.add({
      severity: 'error',
      summary: 'ข้อผิดพลาด',
      detail: err?.response?.data?.error?.message || 'ไม่สามารถบันทึกข้อมูลโปรไฟล์ได้',
      life: 3000,
    })
  } finally {
    saving.value = false
  }
}

async function handleLogout() {
  await authStore.logout()
  router.push('/login')
}

onMounted(() => {
  loadProfile()
})

onUnmounted(() => {
  stopCountdown()
  clearCopyTimer()
})
</script>

<template>
  <div class="profile-page">
    <header class="profile-header stagger-enter" style="--stagger: 0">
      <div class="avatar-circle" aria-hidden="true">{{ initials }}</div>
      <div class="header-copy">
        <p class="header-eyebrow">ตั้งค่าบัญชี</p>
        <h1 class="page-title">{{ username || 'โปรไฟล์ผู้ใช้' }}</h1>
        <p class="page-subtitle">จัดการข้อมูลบัญชี งบประมาณ และเป้าหมายการออม</p>
      </div>
    </header>

    <div v-if="loadError" class="error-banner" role="alert">
      <i class="pi pi-exclamation-triangle" aria-hidden="true"></i>
      <span class="error-banner-text">{{ loadError }}</span>
      <Button label="ลองใหม่" size="small" outlined @click="loadProfile" />
    </div>

    <LoadingSpinner v-else-if="loading" label="กำลังโหลดข้อมูลโปรไฟล์..." />

    <template v-else>
      <div v-if="wishlistName.trim()" class="wishlist-strip stagger-enter" style="--stagger: 1">
        <div class="wishlist-strip-meta">
          <span class="wishlist-kicker">เป้าหมายการออม</span>
          <strong class="wishlist-title">{{ wishlistName.trim() }}</strong>
        </div>
        <span v-if="wishlistPrice !== null" class="wishlist-price tabular-nums">
          {{ formatTHB(wishlistPrice) }}
        </span>
      </div>

      <form class="app-card profile-sheet stagger-enter" style="--stagger: 2" @submit.prevent="handleSave" novalidate>
        <section class="sheet-section">
          <div class="section-heading">
            <h2 class="section-title">ข้อมูลทั่วไป</h2>
          </div>

          <div class="form-group">
            <label class="form-label" for="profile-username">ชื่อผู้ใช้</label>
            <InputText id="profile-username" :modelValue="username" disabled fluid />
          </div>

          <div class="form-row-2">
            <div class="form-group">
              <label class="form-label" for="profile-email">อีเมล</label>
              <InputText
                id="profile-email"
                v-model="email"
                type="email"
                :maxlength="120"
                autocomplete="email"
                placeholder="student@example.com"
                fluid
              />
            </div>

            <div class="form-group">
              <label class="form-label" for="profile-budget">งบประมาณรายวัน (บาท)</label>
              <InputNumber
                inputId="profile-budget"
                v-model="dailyBudget"
                :min="0"
                :step="10"
                :maxFractionDigits="2"
                suffix=" บาท"
                placeholder="ยังไม่กำหนด"
                inputClass="tabular-nums"
                fluid
              />
            </div>
          </div>
        </section>

        <section class="sheet-section">
          <div class="section-heading">
            <h2 class="section-title">เป้าหมายการออม</h2>
            <p class="section-desc">ตั้งชื่อสิ่งที่อยากได้เพื่อติดตามเป้าหมายการประหยัดค่าอาหาร</p>
          </div>

          <div class="form-row-2">
            <div class="form-group">
              <div class="label-row">
                <label class="form-label" for="wishlist-name">สิ่งที่อยากได้</label>
                <span class="char-count tabular-nums">{{ wishlistName.trim().length }}/100</span>
              </div>
              <InputText
                id="wishlist-name"
                v-model="wishlistName"
                :maxlength="100"
                placeholder="เช่น หูฟังไร้สาย, หนังสือ"
                fluid
              />
            </div>
            <div class="form-group">
              <label class="form-label" for="wishlist-price">ราคาเป้าหมาย (บาท)</label>
              <InputNumber
                inputId="wishlist-price"
                v-model="wishlistPrice"
                :min="0"
                :maxFractionDigits="2"
                suffix=" บาท"
                placeholder="ไม่ระบุ"
                inputClass="tabular-nums"
                fluid
              />
            </div>
          </div>
        </section>

        <section class="sheet-section">
          <div class="section-heading">
            <h2 class="section-title">เปลี่ยนรหัสผ่าน</h2>
            <p class="section-desc">เว้นว่างไว้หากไม่ต้องการเปลี่ยนรหัสผ่าน</p>
          </div>

          <div class="form-row-2">
            <div class="form-group">
              <label class="form-label" for="new-password">รหัสผ่านใหม่</label>
              <Password
                inputId="new-password"
                v-model="newPassword"
                :feedback="false"
                toggleMask
                autocomplete="new-password"
                placeholder="อย่างน้อย 6 ตัวอักษร"
                fluid
              />
            </div>
            <div class="form-group">
              <label class="form-label" for="confirm-password">ยืนยันรหัสผ่านใหม่</label>
              <Password
                inputId="confirm-password"
                v-model="confirmPassword"
                :feedback="false"
                toggleMask
                autocomplete="new-password"
                placeholder="กรอกรหัสผ่านใหม่อีกครั้ง"
                fluid
              />
            </div>
          </div>
        </section>

        <section class="sheet-section">
          <div class="tg-header">
            <div class="section-heading">
              <h2 class="section-title">เชื่อมต่อ Telegram Bot</h2>
              <p class="section-desc">บันทึกรายจ่ายผ่านแชตส่วนตัวด้วยรหัสครั้งเดียว โดยไม่ต้องส่งรหัสผ่าน</p>
            </div>
            <span class="badge" :class="telegramLinked ? 'badge-success' : 'badge-neutral'">
              {{ telegramLinked ? 'เชื่อมต่อแล้ว' : 'ยังไม่เชื่อมต่อ' }}
            </span>
          </div>

          <div
            v-if="telegramCode"
            class="tg-code-panel"
            :class="{ 'is-expired': isTelegramCodeExpired }"
          >
            <div class="tg-code-main">
              <span class="tg-code-label">ส่งคำสั่งนี้ในแชตส่วนตัวกับบอท</span>
              <code class="tg-code-value tabular-nums">/link {{ telegramCode }}</code>
              <div class="tg-countdown-row tabular-nums">
                <template v-if="!isTelegramCodeExpired">
                  <span class="tg-countdown-pill">เหลือเวลา {{ telegramCountdownText }}</span>
                  <span v-if="telegramExpiryBangkokText" class="tg-expiry-time">
                    หมดอายุ {{ telegramExpiryBangkokText }} น. (เวลาประเทศไทย)
                  </span>
                </template>
                <span v-else class="tg-expired-text">
                  รหัสหมดอายุแล้ว กรุณาสร้างรหัสใหม่
                </span>
              </div>
            </div>

            <button
              type="button"
              class="tg-copy-btn"
              :class="{ 'is-copied': copiedTelegram }"
              :disabled="isTelegramCodeExpired"
              @click="copyTelegramCommand"
            >
              <Transition name="copy-morph" mode="out-in">
                <span :key="copiedTelegram ? 'copied' : 'copy'" class="tg-copy-inner">
                  <i :class="copiedTelegram ? 'pi pi-check' : 'pi pi-copy'" aria-hidden="true"></i>
                  <span>{{ copiedTelegram ? 'คัดลอกแล้ว' : 'คัดลอกคำสั่ง' }}</span>
                </span>
              </Transition>
            </button>
          </div>

          <div class="tg-actions">
            <Button
              type="button"
              :label="telegramLinked ? 'สร้างรหัสเชื่อมใหม่' : 'สร้างรหัสเชื่อม Telegram'"
              icon="pi pi-send"
              size="small"
              outlined
              :loading="telegramLoading"
              @click="handleGenerateTelegramCode"
            />
            <Button
              v-if="telegramLinked"
              type="button"
              label="ยกเลิกการเชื่อมต่อ"
              icon="pi pi-times"
              size="small"
              severity="danger"
              text
              :loading="telegramLoading"
              @click="handleUnlinkTelegram"
            />
          </div>
        </section>

        <div class="sheet-actions">
          <Button type="submit" label="บันทึกข้อมูลโปรไฟล์" icon="pi pi-save" :loading="saving" />
          <Button
            type="button"
            label="ออกจากระบบ"
            icon="pi pi-sign-out"
            severity="danger"
            outlined
            @click="handleLogout"
          />
        </div>
      </form>
    </template>
  </div>
</template>

<style scoped>
.profile-page {
  max-width: 680px;
  margin: 0 auto;
  display: flex;
  flex-direction: column;
  gap: 1.15rem;
  padding-bottom: 2rem;
}

.profile-header {
  display: flex;
  align-items: center;
  gap: 0.95rem;
  padding: 0.25rem 0;
}

.avatar-circle {
  width: 52px;
  height: 52px;
  border-radius: 50%;
  background: var(--primary-color);
  color: var(--primary-text);
  font-size: 1.05rem;
  font-weight: 700;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  letter-spacing: 0.02em;
}

.header-copy {
  min-width: 0;
}

.header-eyebrow {
  margin: 0 0 0.1rem;
  font-size: 0.78rem;
  font-weight: 600;
  color: var(--mango-dark);
  letter-spacing: 0;
}

.error-banner {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  padding: 1rem;
  border-radius: var(--border-radius);
  background: var(--warning-coral-light);
  border: 1px solid rgba(200, 50, 43, 0.22);
  color: var(--warning-coral);
}

.error-banner-text {
  flex: 1;
  font-size: 0.9rem;
}

.wishlist-strip {
  display: flex;
  justify-content: space-between;
  align-items: center;
  flex-wrap: wrap;
  gap: 0.5rem 1rem;
  padding: 0.9rem 1.15rem;
  border-radius: var(--border-radius);
  background: var(--surface-card);
  border: 1px solid var(--surface-border);
  border-left: 3px solid var(--mango-accent);
  box-shadow: var(--shadow-xs);
}

.wishlist-strip-meta {
  display: flex;
  flex-direction: column;
  gap: 0.1rem;
  min-width: 0;
}

.wishlist-kicker {
  font-size: 0.75rem;
  font-weight: 600;
  color: var(--mango-dark);
}

.wishlist-title {
  font-size: 1rem;
  color: var(--text-main);
  overflow-wrap: anywhere;
}

.wishlist-price {
  font-size: 1rem;
  font-weight: 700;
  color: var(--primary-color);
  white-space: nowrap;
}

.profile-sheet {
  padding: 0;
  border-radius: var(--border-radius-lg);
  overflow: hidden;
}

.sheet-section {
  padding: 1.25rem;
  display: flex;
  flex-direction: column;
  gap: 0.9rem;
}

.sheet-section + .sheet-section {
  border-top: 1px solid var(--surface-border);
}

@media (min-width: 640px) {
  .sheet-section {
    padding: 1.5rem 1.65rem;
  }
}

.section-heading {
  display: flex;
  flex-direction: column;
  gap: 0.2rem;
}

.section-heading .section-title {
  margin: 0;
}

.section-desc {
  margin: 0;
  font-size: 0.8125rem;
  color: var(--text-muted);
  line-height: 1.45;
}

.label-row {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  gap: 0.5rem;
}

.char-count {
  font-size: 0.75rem;
  color: var(--text-light);
}

.form-row-2 {
  display: grid;
  grid-template-columns: repeat(1, minmax(0, 1fr));
  gap: 0.85rem;
}

@media (min-width: 560px) {
  .form-row-2 {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}

.tg-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 0.75rem;
  flex-wrap: wrap;
}

.tg-code-panel {
  display: flex;
  justify-content: space-between;
  align-items: center;
  flex-wrap: wrap;
  gap: 0.9rem 1rem;
  padding: 0.95rem 1.05rem;
  border-radius: var(--border-radius);
  background: var(--primary-light);
  border: 1px solid rgba(22, 62, 50, 0.2);
  transition: background-color var(--transition-fast), border-color var(--transition-fast);
}

.tg-code-panel.is-expired {
  background: var(--surface-subtle);
  border-color: var(--surface-border-strong);
}

.tg-code-main {
  display: flex;
  flex-direction: column;
  gap: 0.28rem;
  min-width: 0;
}

.tg-code-label {
  font-size: 0.78rem;
  color: var(--text-muted);
}

.tg-code-value {
  font-family: var(--font-mono);
  font-size: 1.15rem;
  font-weight: 700;
  color: var(--primary-color);
  letter-spacing: 0.04em;
  transition: opacity var(--transition-fast), color var(--transition-fast);
}

.tg-code-panel.is-expired .tg-code-value {
  color: var(--text-light);
  text-decoration: line-through;
  opacity: 0.75;
}

.tg-countdown-row {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 0.4rem 0.65rem;
  margin-top: 0.1rem;
}

.tg-countdown-pill {
  font-size: 0.78rem;
  font-weight: 600;
  color: var(--primary-color);
  background: rgba(255, 255, 255, 0.8);
  border: 1px solid rgba(22, 62, 50, 0.16);
  border-radius: var(--border-radius-full);
  padding: 0.12rem 0.55rem;
}

.tg-expiry-time {
  font-size: 0.76rem;
  color: var(--text-muted);
}

.tg-expired-text {
  font-size: 0.78rem;
  font-weight: 600;
  color: var(--warning-coral);
}

.tg-copy-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-height: 44px;
  min-width: 132px;
  padding: 0 0.95rem;
  border-radius: var(--border-radius-sm);
  border: 1px solid var(--primary-color);
  background: var(--surface-card);
  color: var(--primary-color);
  font-family: var(--font-sans);
  font-size: 0.875rem;
  font-weight: 600;
  cursor: pointer;
  transition:
    background-color var(--transition-fast),
    border-color var(--transition-fast),
    color var(--transition-fast),
    transform var(--duration-instant) var(--ease-out-quart);
}

.tg-copy-btn:hover:not(:disabled) {
  background: var(--primary-color);
  color: var(--primary-text);
}

.tg-copy-btn:active:not(:disabled) {
  transform: scale(0.97);
}

.tg-copy-btn.is-copied {
  background: var(--success-color);
  border-color: var(--success-color);
  color: #ffffff;
}

.tg-copy-btn:disabled {
  opacity: 0.5;
  cursor: not-allowed;
  border-color: var(--surface-border-strong);
  color: var(--text-light);
}

.tg-copy-inner {
  display: inline-flex;
  align-items: center;
  gap: 0.4rem;
  white-space: nowrap;
}

.copy-morph-enter-active,
.copy-morph-leave-active {
  transition: opacity 120ms var(--ease-out-quart), transform 140ms var(--ease-out-expo);
}

.copy-morph-enter-from {
  opacity: 0;
  transform: translateY(4px);
}

.copy-morph-leave-to {
  opacity: 0;
  transform: translateY(-4px);
}

.tg-actions {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  flex-wrap: wrap;
}

.sheet-actions {
  display: flex;
  flex-direction: column;
  gap: 0.65rem;
  padding: 1.15rem 1.25rem;
  background: var(--surface-ground);
  border-top: 1px solid var(--surface-border);
}

@media (min-width: 560px) {
  .sheet-actions {
    flex-direction: row;
    padding: 1.15rem 1.65rem;
  }
  .sheet-actions > * {
    flex: 1;
  }
}
</style>
