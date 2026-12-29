<script setup lang="ts">
import { ref, computed } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { useAuthStore } from '../stores/auth'
import BrandMark from '@/components/common/BrandMark.vue'
import InputText from 'primevue/inputtext'
import Password from 'primevue/password'
import Button from 'primevue/button'
import Message from 'primevue/message'

const router = useRouter()
const route = useRoute()
const authStore = useAuthStore()

const username = ref('')
const password = ref('')
const loading = ref(false)
const error = ref('')
const errorShakeKey = ref(0)

const justRegistered = computed(() => route.query.registered === 'true')

const getSafeRedirect = (raw: unknown): string => {
  return typeof raw === 'string' &&
    raw.startsWith('/') &&
    !raw.startsWith('//') &&
    !raw.startsWith('/\\')
    ? raw
    : '/'
}

const triggerError = (message: string) => {
  error.value = message
  errorShakeKey.value += 1
}

const handleLogin = async () => {
  if (loading.value) return

  const trimmedUsername = username.value.trim()
  if (!trimmedUsername || !password.value) {
    triggerError('กรุณากรอกชื่อผู้ใช้และรหัสผ่านให้ครบถ้วน')
    return
  }

  loading.value = true
  error.value = ''

  try {
    const success = await authStore.login(trimmedUsername, password.value)
    if (success) {
      await router.push(getSafeRedirect(route.query.redirect))
    } else {
      triggerError(authStore.error || 'ชื่อผู้ใช้หรือรหัสผ่านไม่ถูกต้อง')
    }
  } catch (e: any) {
    triggerError(e?.message || 'เกิดข้อผิดพลาดในการเชื่อมต่อ')
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <div class="auth-page">
    <div class="auth-card app-card stagger-enter">
      <div class="auth-header stagger-enter" style="--stagger: 0">
        <div class="auth-logo" aria-hidden="true">
          <BrandMark :size="24" />
        </div>
        <p class="auth-eyebrow">บัญชีผู้ใช้งาน</p>
        <h1 class="auth-title">เข้าสู่ระบบ</h1>
        <p class="auth-subtitle">จัดการรายจ่ายและงบประมาณอาหารรายวันของคุณ</p>
      </div>

      <Message
        v-if="justRegistered && !error"
        severity="success"
        :closable="false"
        class="auth-message stagger-enter"
        style="--stagger: 1"
      >
        สมัครสมาชิกสำเร็จแล้ว กรุณาเข้าสู่ระบบ
      </Message>

      <div
        v-if="error"
        :key="errorShakeKey"
        class="auth-message shake-error"
        role="alert"
      >
        <Message severity="error" :closable="false">
          {{ error }}
        </Message>
      </div>

      <form @submit.prevent="handleLogin" class="auth-form" novalidate>
        <div class="form-group stagger-enter" style="--stagger: 1">
          <label for="username" class="form-label">ชื่อผู้ใช้</label>
          <InputText
            id="username"
            v-model="username"
            :maxlength="80"
            autocomplete="username"
            placeholder="กรอกชื่อผู้ใช้ของคุณ"
            class="auth-input"
          />
        </div>

        <div class="form-group stagger-enter" style="--stagger: 2">
          <label for="password" class="form-label">รหัสผ่าน</label>
          <Password
            inputId="password"
            v-model="password"
            :feedback="false"
            toggleMask
            autocomplete="current-password"
            placeholder="กรอกรหัสผ่าน"
            class="auth-password"
            inputClass="auth-password-input"
          />
        </div>

        <div class="auth-submit-wrap stagger-enter" style="--stagger: 3">
          <Button
            type="submit"
            label="เข้าสู่ระบบ"
            icon="pi pi-sign-in"
            :loading="loading"
            class="auth-submit-btn"
          />
        </div>
      </form>

      <div class="auth-footer stagger-enter" style="--stagger: 4">
        <span>ยังไม่มีบัญชี?</span>
        <router-link to="/register" class="auth-link">สมัครสมาชิก</router-link>
      </div>
    </div>
  </div>
</template>

<style scoped>
.auth-page {
  min-height: calc(100dvh - 140px);
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 1.5rem 0.5rem;
}

.auth-card {
  width: 100%;
  max-width: 420px;
  padding: 2rem 1.5rem;
  border-radius: var(--border-radius-lg);
  border-top: 3px solid var(--primary-color);
  box-shadow: var(--shadow-md);
}

@media (min-width: 640px) {
  .auth-card {
    padding: 2.35rem 2.15rem;
  }
}

.auth-header {
  text-align: center;
  margin-bottom: 1.5rem;
}

.auth-logo {
  width: 48px;
  height: 48px;
  margin: 0 auto 0.9rem;
  border-radius: var(--border-radius);
  background: var(--primary-color);
  color: var(--primary-text);
  display: flex;
  align-items: center;
  justify-content: center;
}

.auth-eyebrow {
  margin: 0 0 0.25rem;
  font-size: 0.78rem;
  font-weight: 600;
  color: var(--mango-dark);
  letter-spacing: 0;
}

.auth-title {
  font-size: 1.5rem;
  font-weight: 700;
  color: var(--text-main);
  margin: 0;
}

.auth-subtitle {
  font-size: 0.875rem;
  color: var(--text-muted);
  margin: 0.35rem 0 0;
  line-height: 1.5;
}

.auth-message {
  margin-bottom: 1rem;
}

.auth-form {
  display: flex;
  flex-direction: column;
  gap: 1rem;
}

.auth-input,
.auth-password {
  width: 100%;
}

.auth-password :deep(.p-inputtext),
:deep(.auth-password-input) {
  width: 100%;
}

.auth-submit-wrap {
  margin-top: 0.35rem;
}

.auth-submit-btn {
  width: 100%;
  min-height: 46px;
  font-size: 0.975rem;
}

.auth-footer {
  margin-top: 1.5rem;
  padding-top: 1.1rem;
  border-top: 1px solid var(--surface-border);
  text-align: center;
  font-size: 0.875rem;
  color: var(--text-muted);
  display: flex;
  justify-content: center;
  align-items: center;
  gap: 0.4rem;
}

.auth-link {
  color: var(--primary-color);
  font-weight: 600;
  text-decoration: none;
  padding: 0.15rem 0.25rem;
  border-radius: var(--border-radius-xs);
  transition: color var(--transition-fast), background-color var(--transition-fast);
}

.auth-link:hover {
  color: var(--primary-color-hover);
  background: var(--primary-light);
}
</style>
