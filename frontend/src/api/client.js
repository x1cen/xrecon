import axios from 'axios'

const api = axios.create({
  baseURL: '/api/v1',
  headers: {
    'Content-Type': 'application/json',
  },
})

// Request interceptor to attach JWT token
api.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem('xrecon_token')
    if (token) {
      config.headers.Authorization = `Bearer ${token}`
    }
    return config
  },
  (error) => Promise.reject(error)
)

// Response interceptor to catch 401 or PASSWORD_CHANGE_REQUIRED
api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response) {
      if (error.response.status === 401) {
        // Clear ALL auth state (stale must_change_pw flag included — the
        // auth store's logout removes all three keys).
        localStorage.removeItem('xrecon_token')
        localStorage.removeItem('xrecon_user')
        localStorage.removeItem('xrecon_must_change_pw')
        // Public pages (token detail/usage) must not bounce to /login.
        const publicPrefixes = ['/token/', '/access-restricted']
        const isPublic = window.location.pathname.split('/').some((seg, i, arr) =>
          i < arr.length - 1 && publicPrefixes.some((p) => ('/' + arr.slice(i).join('/')).startsWith(p))
        ) || window.location.pathname.includes('/token/')
        const basePath = localStorage.getItem('xrecon_base_path') || 'dash_xrecon'
        if (!isPublic && !window.location.pathname.includes('/login')) {
          window.location.href = `/${basePath}/login`
        }
      }
    }
    return Promise.reject(error)
  }
)

export default api
