<script setup lang="ts">
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from '../stores/auth'
import BrandMark from '@/components/common/BrandMark.vue'
import InputText from 'primevue/inputtext'
import Password from 'primevue/password'
import Button from 'primevue/button'
import Message from 'primevue/message'

const router = useRouter()
const authStore = useAuthStore()

const username = ref('')
const email = ref('')
const password = ref('')
const confirmPassword = ref('')
const loading = ref(false)
const error = ref('')

const handleRegister = async () => {
  if (!username.value.trim() || !email.value.trim() || !password.value) {
    error.value = 'กรุณากรอกข้อมูลให้ครบถ้วน'
    return
  }

  if (username.value.trim().length < 3) {
    error.value = 'ชื่อผู้ใช้ต้องมีอย่างน้อย 3 ตัวอักษร'
    return
  }

  if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email.value.trim())) {
    error.value = 'รูปแบบอีเมลไม่ถูกต้อง'
    return
  }

  if (password.value.length < 6) {
    error.value = 'รหัสผ่านต้องมีอย่างน้อย 6 ตัวอักษร'
    return
  }

  if (password.value !== confirmPassword.value) {
    error.value = 'รหัสผ่านและยืนยันรหัสผ่านไม่ตรงกัน'
    return
  }

  loading.value = true
  error.value = ''

  try {
    const success = await authStore.register({
      username: username.value.trim(),
      email: email.value.trim(),
      password: password.value
    })

    if (success) {
      router.push({ name: 'login', query: { registered: 'true' } })
    } else {
      error.value = authStore.error || 'สมัครสมาชิกไม่สำเร็จ'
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
        <h1 class="auth-title">สมัครสมาชิก</h1>
        <p class="auth-subtitle">สร้างบัญชีเพื่อเริ่มต้นวางแผนและบันทึกค่าอาหารรายวัน</p>
      </div>

      <Message v-if="error" severity="error" :closable="false" class="auth-message">
        {{ error }}
      </Message>

      <form @submit.prevent="handleRegister" class="auth-form">
        <div class="form-group">
          <label for="username" class="form-label">ชื่อผู้ใช้</label>
          <InputText
            id="username"
            v-model="username"
            autocomplete="username"
            placeholder="อย่างน้อย 3 ตัวอักษร"
            class="auth-input"
          />
        </div>

        <div class="form-group">
          <label for="email" class="form-label">อีเมล</label>
          <InputText
            id="email"
            type="email"
            v-model="email"
            autocomplete="email"
            placeholder="student@example.com"
            class="auth-input"
          />
        </div>

        <div class="form-group">
          <label for="password" class="form-label">รหัสผ่าน</label>
          <Password
            id="password"
            v-model="password"
            toggleMask
            autocomplete="new-password"
            placeholder="อย่างน้อย 6 ตัวอักษร"
            promptLabel="ตั้งรหัสผ่าน"
            weakLabel="คาดเดาง่าย"
            mediumLabel="ปานกลาง"
            strongLabel="ปลอดภัยดี"
            class="auth-password"
            inputClass="auth-password-input"
          />
        </div>

        <div class="form-group">
          <label for="confirmPassword" class="form-label">ยืนยันรหัสผ่าน</label>
          <Password
            id="confirmPassword"
            v-model="confirmPassword"
            :feedback="false"
            toggleMask
            autocomplete="new-password"
            placeholder="กรอกรหัสผ่านอีกครั้ง"
            class="auth-password"
            inputClass="auth-password-input"
          />
        </div>

        <Button
          type="submit"
          label="สมัครสมาชิก"
          icon="pi pi-user-plus"
          :loading="loading"
          class="auth-submit-btn"
        />
      </form>

      <div class="auth-footer">
        <span>มีบัญชีอยู่แล้ว?</span>
        <router-link to="/login" class="auth-link">เข้าสู่ระบบ</router-link>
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
  max-width: 440px;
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
