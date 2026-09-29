import { defineStore } from 'pinia'
import api from '../api/client'

export const useAuthStore = defineStore('auth', {
  state: () => ({
    user: JSON.parse(localStorage.getItem('xrecon_user') || 'null'),
    token: localStorage.getItem('xrecon_token') || null,
    mustChangePassword: JSON.parse(localStorage.getItem('xrecon_must_change_pw') || 'false'),
    isLoading: false,
    error: null,
  }),

  getters: {
    isAuthenticated: (state) => !!state.token,
  },

  actions: {
    async login(username, password) {
      this.isLoading = true
      this.error = null
      try {
        const response = await api.post('/auth/login', { username, password })
        const { access_token, must_change_password, user } = response.data

        this.token = access_token
        this.user = user
        this.mustChangePassword = !!must_change_password

        localStorage.setItem('xrecon_token', access_token)
        localStorage.setItem('xrecon_user', JSON.stringify(user))
        localStorage.setItem('xrecon_must_change_pw', JSON.stringify(this.mustChangePassword))

        return { success: true, mustChangePassword: this.mustChangePassword }
      } catch (err) {
        this.error = err.response?.data?.detail || 'Invalid username or password'
        return { success: false, error: this.error }
      } finally {
        this.isLoading = false
      }
    },

    async changePassword(currentPassword, newPassword, confirmPassword) {
      this.isLoading = true
      this.error = null
      try {
        const response = await api.post('/auth/change-password', {
          current_password: currentPassword,
          new_password: newPassword,
          confirm_password: confirmPassword,
        })
        const { access_token, must_change_password, user } = response.data

        this.token = access_token
        this.user = user
        this.mustChangePassword = false

        localStorage.setItem('xrecon_token', access_token)
        localStorage.setItem('xrecon_user', JSON.stringify(user))
        localStorage.setItem('xrecon_must_change_pw', 'false')

        return { success: true }
      } catch (err) {
        this.error = err.response?.data?.detail || 'Failed to change password'
        return { success: false, error: this.error }
      } finally {
        this.isLoading = false
      }
    },

    logout() {
      this.token = null
      this.user = null
      this.mustChangePassword = false
      localStorage.removeItem('xrecon_token')
      localStorage.removeItem('xrecon_user')
      localStorage.removeItem('xrecon_must_change_pw')
    },

    async fetchMe() {
      if (!this.token) return
      try {
        const res = await api.get('/auth/me')
        this.user = res.data
        this.mustChangePassword = !!res.data.must_change_password
        localStorage.setItem('xrecon_user', JSON.stringify(res.data))
        localStorage.setItem('xrecon_must_change_pw', JSON.stringify(this.mustChangePassword))
      } catch (e) {
        if (e.response?.status === 401) {
          this.logout()
        }
      }
    },
  },
})
