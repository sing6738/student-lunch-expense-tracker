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

function getTokenExpirySeconds(token: string): number | null {
  try {
    const parts = token.split('.')
    if (parts.length !== 3) return null
    const base64 = parts[1].replace(/-/g, '+').replace(/_/g, '/')
    const payload = JSON.parse(atob(base64))
    return typeof payload.exp === 'number' ? payload.exp : null
  } catch {
    return null
  }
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
          authStore.token = nextToken
          localStorage.setItem('token', nextToken)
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
    if (activeToken && !config.url?.includes('/auth/refresh') && !config.url?.includes('/auth/login')) {
      const exp = getTokenExpirySeconds(activeToken)
      const nowSeconds = Math.floor(Date.now() / 1000)
      if (exp && exp > nowSeconds && exp - nowSeconds < REFRESH_THRESHOLD_SECONDS) {
        const refreshed = await refreshAccessToken(activeToken)
        if (refreshed) {
          activeToken = refreshed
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
    if (error.response?.status === 401) {
      const authStore = useAuthStore()
      authStore.clearAuth()
      if (router.currentRoute.value.name !== 'login') {
        router.push({ name: 'login', query: { redirect: router.currentRoute.value.fullPath } })
      }
    }
    return Promise.reject(error)
  }
)

