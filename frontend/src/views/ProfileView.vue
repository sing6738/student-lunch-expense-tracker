<script setup lang="ts">
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from '@/stores/auth'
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
const { formatTHB } = useFormat()
const toast = useToast()

const loading = ref(true)
const saving = ref(false)
const loadError = ref<string | null>(null)

const username = ref('')
const email = ref('')
const dailyBudget = ref<number>(0)
const wishlistName = ref('')
const wishlistPrice = ref<number | null>(null)
const newPassword = ref('')
const confirmPassword = ref('')

// Telegram linking state
const telegramLinked = ref(false)
const telegramCode = ref<string | null>(null)
const telegramCodeExpiresAt = ref<string | null>(null)
const telegramLoading = ref(false)

const initials = computed(() => {
  const name = username.value || authStore.user?.username || 'U'
  return name.slice(0, 2).toUpperCase()
})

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
      dailyBudget.value = u.daily_budget || 0
      wishlistName.value = u.wishlist_name || ''
      wishlistPrice.value = u.wishlist_price ?? null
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
  telegramLoading.value = true
  try {
    const res = await profileApi.createTelegramCode()
    const payload = res.data.data
    if (payload) {
      telegramCode.value = payload.code
      telegramCodeExpiresAt.value = payload.expires_at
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
  if (!telegramCode.value) return
  try {
    await navigator.clipboard.writeText(`/link ${telegramCode.value}`)
    toast.add({ severity: 'info', summary: 'คัดลอกคำสั่งแล้ว', life: 2000 })
  } catch {
    toast.add({ severity: 'warn', summary: 'ไม่สามารถคัดลอกได้ กรุณาคัดลอกเอง', life: 2500 })
  }
}

async function handleUnlinkTelegram() {
  telegramLoading.value = true
  try {
    await profileApi.unlinkTelegram()
    telegramLinked.value = false
    telegramCode.value = null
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
  if (newPassword.value && newPassword.value !== confirmPassword.value) {
    toast.add({
      severity: 'warn',
      summary: 'รหัสผ่านไม่ตรงกัน',
      detail: 'กรุณากรอกรหัสผ่านใหม่และยืนยันรหัสผ่านให้ตรงกัน',
      life: 3000
    })
    return
  }

  saving.value = true
  try {
    const payload: Record<string, any> = {
      email: email.value,
      daily_budget: dailyBudget.value ?? 0,
      wishlist_name: wishlistName.value,
      wishlist_price: wishlistPrice.value || null
    }
    if (newPassword.value.trim()) {
      payload.password = newPassword.value
    }

    await profileApi.update(payload)
    await authStore.fetchMe()
    newPassword.value = ''
    confirmPassword.value = ''

    toast.add({
      severity: 'success',
      summary: 'บันทึกโปรไฟล์สำเร็จ',
      detail: 'อัปเดตข้อมูลส่วนตัวและเป้าหมายเรียบร้อยแล้ว',
      life: 3000
    })
  } catch (err: any) {
    toast.add({
      severity: 'error',
      summary: 'ข้อผิดพลาด',
      detail: err?.response?.data?.error?.message || 'ไม่สามารถบันทึกข้อมูลโปรไฟล์ได้',
      life: 3000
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
</script>

<template>
  <div class="profile-page">
    <div class="page-header">
      <div class="header-left">
        <div class="avatar-circle">{{ initials }}</div>
        <div>
          <h1 class="page-title">{{ username || 'โปรไฟล์ผู้ใช้' }}</h1>
          <p class="page-subtitle">จัดการข้อมูลบัญชี งบประมาณ และเป้าหมายการออม</p>
        </div>
      </div>
    </div>

    <div v-if="loadError" class="error-banner">
      <i class="pi pi-exclamation-triangle"></i>
      <span class="flex-1">{{ loadError }}</span>
      <Button label="ลองใหม่" size="small" outlined @click="loadProfile" />
    </div>

    <LoadingSpinner v-else-if="loading" label="กำลังโหลดข้อมูลโปรไฟล์..." />

    <template v-else>
      <!-- Wishlist Preview Card -->
      <div v-if="wishlistName" class="app-card app-card--tinted wishlist-card">
        <div class="wishlist-badge">
          <i class="pi pi-star-fill"></i> เป้าหมายของฉัน (Wishlist)
        </div>
        <div class="wishlist-body">
          <strong class="wishlist-title">{{ wishlistName }}</strong>
          <span v-if="wishlistPrice" class="wishlist-price tabular-nums">
            เป้าหมาย {{ formatTHB(wishlistPrice) }}
          </span>
        </div>
      </div>

      <!-- Profile Form -->
      <form class="profile-form" @submit.prevent="handleSave">
        <section class="app-card form-section">
          <h2 class="section-title">ข้อมูลทั่วไป</h2>

          <div class="form-group">
            <label class="form-label">ชื่อผู้ใช้ (Username)</label>
            <InputText :modelValue="username" disabled fluid />
          </div>

          <div class="form-group">
            <label class="form-label" for="profile-email">อีเมล</label>
            <InputText id="profile-email" v-model="email" type="email" placeholder="student@example.com" fluid />
          </div>

          <div class="form-group">
            <label class="form-label" for="profile-budget">งบประมาณรายวัน (บาท)</label>
            <InputNumber id="profile-budget" v-model="dailyBudget" :min="0" :step="10" suffix=" บาท" fluid />
          </div>
        </section>

        <section class="app-card form-section">
          <h2 class="section-title">เป้าหมายการออม (Wishlist)</h2>
          <p class="section-desc">ตั้งชื่อสิ่งที่อยากได้เพื่อเป็นแรงบันดาลใจในการประหยัดค่าอาหาร</p>

          <div class="form-row-2">
            <div class="form-group">
              <label class="form-label" for="wishlist-name">สิ่งที่อยากได้</label>
              <InputText id="wishlist-name" v-model="wishlistName" placeholder="เช่น หูฟังไร้สาย, หนังสือ" fluid />
            </div>
            <div class="form-group">
              <label class="form-label" for="wishlist-price">ราคาเป้าหมาย (บาท)</label>
              <InputNumber id="wishlist-price" v-model="wishlistPrice" :min="0" suffix=" บาท" fluid />
            </div>
          </div>
        </section>

        <section class="app-card form-section">
          <h2 class="section-title">เปลี่ยนรหัสผ่าน (ไม่บังคับ)</h2>
          <div class="form-row-2">
            <div class="form-group">
              <label class="form-label" for="new-password">รหัสผ่านใหม่</label>
              <Password
                id="new-password"
                v-model="newPassword"
                :feedback="false"
                toggleMask
                placeholder="เว้นว่างหากไม่ต้องการเปลี่ยน"
                fluid
              />
            </div>
            <div class="form-group">
              <label class="form-label" for="confirm-password">ยืนยันรหัสผ่านใหม่</label>
              <Password
                id="confirm-password"
                v-model="confirmPassword"
                :feedback="false"
                toggleMask
                placeholder="กรอกรหัสผ่านใหม่อีกครั้ง"
                fluid
              />
            </div>
          </div>
        </section>

        <section class="app-card form-section">
          <div class="tg-header">
            <div>
              <h2 class="section-title">เชื่อมต่อ Telegram Bot</h2>
              <p class="section-desc">บันทึกรายจ่ายผ่านแชตส่วนตัวได้โดยไม่ต้องส่งรหัสผ่านในแชต</p>
            </div>
            <span class="badge" :class="telegramLinked ? 'badge-success' : 'badge-neutral'">
              {{ telegramLinked ? 'เชื่อมต่อแล้ว' : 'ยังไม่เชื่อมต่อ' }}
            </span>
          </div>

          <div v-if="telegramCode" class="tg-code-box">
            <div class="tg-code-main">
              <span class="tg-code-label">ส่งคำสั่งนี้ในแชตส่วนตัวกับบอท (หมดอายุใน 10 นาที)</span>
              <code class="tg-code-value">/link {{ telegramCode }}</code>
            </div>
            <Button type="button" icon="pi pi-copy" label="คัดลอก" size="small" outlined @click="copyTelegramCommand" />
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
          <small v-if="telegramCodeExpiresAt" class="tg-expiry">
            หมดอายุ: {{ new Date(telegramCodeExpiresAt).toLocaleTimeString('th-TH', { hour: '2-digit', minute: '2-digit' }) }} น.
          </small>
        </section>

        <div class="actions-stack">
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

.header-left {
  display: flex;
  align-items: center;
  gap: 0.85rem;
}

.avatar-circle {
  width: 52px;
  height: 52px;
  border-radius: 50%;
  background: var(--primary-color);
  color: #ffffff;
  font-size: 1.15rem;
  font-weight: 800;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

.error-banner {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  padding: 1rem;
  border-radius: var(--border-radius);
  background: var(--warning-coral-light);
  border: 1px solid #fecaca;
  color: var(--warning-coral);
}

.wishlist-card {
  display: flex;
  flex-direction: column;
  gap: 0.45rem;
}

.wishlist-badge {
  display: inline-flex;
  align-items: center;
  gap: 0.35rem;
  font-size: 0.78rem;
  font-weight: 700;
  color: var(--mango-dark);
}

.wishlist-body {
  display: flex;
  justify-content: space-between;
  align-items: center;
  flex-wrap: wrap;
  gap: 0.5rem;
}

.wishlist-title {
  font-size: 1.1rem;
  color: var(--text-main);
}

.wishlist-price {
  font-size: 0.95rem;
  font-weight: 700;
  color: var(--primary-color);
}

.profile-form {
  display: flex;
  flex-direction: column;
  gap: 1rem;
}

.form-section {
  display: flex;
  flex-direction: column;
  gap: 0.85rem;
}

.section-desc {
  margin: -0.35rem 0 0;
  font-size: 0.8rem;
  color: var(--text-muted);
}

.form-row-2 {
  display: grid;
  grid-template-columns: repeat(1, minmax(0, 1fr));
  gap: 0.75rem;
}

@media (min-width: 560px) {
  .form-row-2 {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}

.actions-stack {
  display: flex;
  flex-direction: column;
  gap: 0.65rem;
}

@media (min-width: 560px) {
  .actions-stack {
    flex-direction: row;
  }
  .actions-stack > * {
    flex: 1;
  }
}

.tg-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 0.75rem;
  flex-wrap: wrap;
}

.tg-code-box {
  display: flex;
  justify-content: space-between;
  align-items: center;
  flex-wrap: wrap;
  gap: 0.75rem;
  padding: 0.85rem 1rem;
  border-radius: var(--border-radius);
  background: var(--primary-light);
  border: 1px dashed var(--primary-color);
}

.tg-code-main {
  display: flex;
  flex-direction: column;
  gap: 0.25rem;
}

.tg-code-label {
  font-size: 0.75rem;
  color: var(--text-muted);
}

.tg-code-value {
  font-size: 1.05rem;
  font-weight: 800;
  color: var(--primary-color);
  letter-spacing: 0.04em;
}

.tg-actions {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  flex-wrap: wrap;
}

.tg-expiry {
  font-size: 0.75rem;
  color: var(--text-muted);
}
</style>
