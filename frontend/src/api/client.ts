import axios from 'axios'
import { useAuthStore } from '@/stores/auth'
import router from '@/router'

export const apiClient = axios.create({
  baseURL: '/api',
  headers: {
    'Content-Type': 'application/json',
  },
})

const REFRESH_THRESHOLD_SECONDS = 6 * 60 * 60 // Refresh when < 6h remaining
let refreshPromise: Promise<string | null> | null = null
let isRedirectingToLogin = false

function decodeTokenPayload(token: string | null): Record<string, unknown> | null {
  if (!token) return null
  try {
    const parts = token.split('.')
    if (parts.length !== 3) return null
    const base64Url = parts[1].replace(/-/g, '+').replace(/_/g, '/')
    const padding = '='.repeat((4 - (base64Url.length % 4)) % 4)
    const payload = JSON.parse(atob(base64Url + padding))
    return payload && typeof payload === 'object' ? (payload as Record<string, unknown>) : null
  } catch {
    return null
  }
}

export function getTokenUserId(token: string | null): number | null {
  const payload = decodeTokenPayload(token)
  const raw = payload?.user_id
  if (typeof raw === 'number' && Number.isInteger(raw) && raw > 0) return raw
  if (typeof raw === 'string' && /^\d+$/.test(raw)) {
    const parsed = Number(raw)
    return Number.isSafeInteger(parsed) && parsed > 0 ? parsed : null
  }
  return null
}

function getTokenExpirySeconds(token: string): number | null {
  const payload = decodeTokenPayload(token)
  return typeof payload?.exp === 'number' ? payload.exp : null
}

async function refreshAccessToken(currentToken: string): Promise<string | null> {
  if (!refreshPromise) {
    refreshPromise = axios
      .post(
        '/api/auth/refresh',
        {},
        { headers: { Authorization: `Bearer ${currentToken}` } }
      )
      .then((res) => {
        const nextToken = res.data?.data?.token ?? null
        if (nextToken) {
          const authStore = useAuthStore()
          // Only persist if the session was not cleared/switched mid-refresh
          if (authStore.token === currentToken) {
            authStore.token = nextToken
            localStorage.setItem('token', nextToken)
          }
        }
        return nextToken
      })
      .catch(() => null)
      .finally(() => {
        refreshPromise = null
      })
  }
  return refreshPromise
}

// Request Interceptor
apiClient.interceptors.request.use(
  async (config) => {
    const authStore = useAuthStore()
    let activeToken = authStore.token
    if (
      activeToken &&
      !config.url?.includes('/auth/refresh') &&
      !config.url?.includes('/auth/login') &&
      !config.url?.includes('/auth/register')
    ) {
      const exp = getTokenExpirySeconds(activeToken)
      const nowSeconds = Math.floor(Date.now() / 1000)
      if (exp && exp > nowSeconds && exp - nowSeconds < REFRESH_THRESHOLD_SECONDS) {
        const refreshed = await refreshAccessToken(activeToken)
        if (refreshed && authStore.token) {
          activeToken = authStore.token
        }
      }
    }
    if (activeToken) {
      config.headers.Authorization = `Bearer ${activeToken}`
    }
    return config
  },
  (error) => Promise.reject(error)
)

// Response Interceptor
apiClient.interceptors.response.use(
  (response) => response,
  (error) => {
    const status = error.response?.status
    const requestUrl = String(error.config?.url || '')
    const isAuthEndpoint =
      requestUrl.includes('/auth/login') || requestUrl.includes('/auth/register')
    if (status === 401 && !isAuthEndpoint) {
      const authStore = useAuthStore()
      authStore.clearAuth()
      if (router.currentRoute.value.name !== 'login' && !isRedirectingToLogin) {
        isRedirectingToLogin = true
        void router
          .push({ name: 'login', query: { redirect: router.currentRoute.value.fullPath } })
          .catch(() => {})
          .finally(() => {
            isRedirectingToLogin = false
          })
      }
    }
    return Promise.reject(error)
  }
)

