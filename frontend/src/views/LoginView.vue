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

const justRegistered = computed(() => route.query.registered === 'true')

const handleLogin = async () => {
  if (!username.value.trim() || !password.value) {
    error.value = 'กรุณากรอกชื่อผู้ใช้และรหัสผ่านให้ครบถ้วน'
    return
  }

  loading.value = true
  error.value = ''

  try {
    const success = await authStore.login(username.value.trim(), password.value)
    if (success) {
      const redirect = (route.query.redirect as string) || '/'
      router.push(redirect)
    } else {
      error.value = authStore.error || 'ชื่อผู้ใช้หรือรหัสผ่านไม่ถูกต้อง'
    }
  } catch (e: any) {
    error.value = e.message || 'เกิดข้อผิดพลาดในการเชื่อมต่อ'
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <div class="auth-page">
    <div class="auth-card app-card stagger-enter">
      <div class="auth-header">
        <div class="auth-logo" aria-hidden="true">
          <BrandMark :size="26" />
        </div>
        <h1 class="auth-title">เข้าสู่ระบบ</h1>
        <p class="auth-subtitle">เข้าสู่ระบบเพื่อจัดการรายจ่ายและงบประมาณอาหาร</p>
      </div>

      <Message v-if="justRegistered && !error" severity="success" :closable="false" class="auth-message">
        สมัครสมาชิกสำเร็จแล้ว กรุณาเข้าสู่ระบบ
      </Message>

      <Message v-if="error" severity="error" :closable="false" class="auth-message">
        {{ error }}
      </Message>

      <form @submit.prevent="handleLogin" class="auth-form">
        <div class="form-group">
          <label for="username" class="form-label">ชื่อผู้ใช้</label>
          <InputText
            id="username"
            v-model="username"
            autocomplete="username"
            placeholder="กรอกชื่อผู้ใช้ของคุณ"
            class="auth-input"
          />
        </div>

        <div class="form-group">
          <label for="password" class="form-label">รหัสผ่าน</label>
          <Password
            id="password"
            v-model="password"
            :feedback="false"
            toggleMask
            autocomplete="current-password"
            placeholder="กรอกรหัสผ่าน"
            class="auth-password"
            inputClass="auth-password-input"
          />
        </div>

        <Button
          type="submit"
          label="เข้าสู่ระบบ"
          icon="pi pi-sign-in"
          :loading="loading"
          class="auth-submit-btn"
        />
      </form>

      <div class="auth-footer">
        <span>ยังไม่มีบัญชีใช่ไหม?</span>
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
  box-shadow: var(--shadow-md);
}

@media (min-width: 640px) {
  .auth-card {
    padding: 2.25rem 2rem;
  }
}

.auth-header {
  text-align: center;
  margin-bottom: 1.5rem;
}

.auth-logo {
  width: 56px;
  height: 56px;
  margin: 0 auto 0.85rem;
  border-radius: 14px;
  background: var(--primary-color);
  color: #ffffff;
  display: flex;
  align-items: center;
  justify-content: center;
  box-shadow: var(--shadow-sm);
}

.auth-title {
  font-size: 1.5rem;
  font-weight: 700;
  color: var(--primary-color);
  margin: 0;
}

.auth-subtitle {
  font-size: 0.875rem;
  color: var(--text-muted);
  margin: 0.35rem 0 0;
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

.auth-submit-btn {
  width: 100%;
  margin-top: 0.35rem;
  min-height: 46px;
  font-size: 1rem;
}

.auth-footer {
  margin-top: 1.5rem;
  padding-top: 1.15rem;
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
  font-weight: 700;
  text-decoration: none;
}

.auth-link:hover {
  text-decoration: underline;
}
</style>
