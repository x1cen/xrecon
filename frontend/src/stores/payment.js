import { defineStore } from 'pinia'
import api from '../api/client'

export const usePaymentStore = defineStore('payment', {
  state: () => ({
    settings: {
      is_enabled: false,
      merchant_api_key: '',
      merchant_api_key_masked: '',
      sandbox: false,
      currency: 'USD',
      callback_base_url: '',
      webhook_url: '',
      return_url: '',
    },
    isLoadingSettings: false,
    isSavingSettings: false,
    isTestingKey: false,
    testResult: null,

    stats: null,
    isLoadingStats: false,

    transactions: [],
    totalTransactions: 0,
    isLoadingTransactions: false,

    packages: [],
    isLoadingPackages: false,
  }),

  actions: {
    async fetchSettings() {
      this.isLoadingSettings = true
      try {
        const res = await api.get('/payments/settings')
        this.settings = res.data
        return { success: true, data: res.data }
      } catch (err) {
        return { success: false, error: err.response?.data?.detail || 'Failed to load payment settings' }
      } finally {
        this.isLoadingSettings = false
      }
    },

    async updateSettings(payload) {
      this.isSavingSettings = true
      try {
        const res = await api.put('/payments/settings', payload)
        this.settings = res.data
        return { success: true, data: res.data }
      } catch (err) {
        return { success: false, error: err.response?.data?.detail || 'Failed to save payment settings' }
      } finally {
        this.isSavingSettings = false
      }
    },

    async testKey(merchant_api_key = '', use_stored = true) {
      this.isTestingKey = true
      this.testResult = null
      try {
        const res = await api.post('/payments/settings/test', { merchant_api_key, use_stored })
        this.testResult = res.data
        return res.data
      } catch (err) {
        const msg = err.response?.data?.detail || 'Failed to test OxaPay key'
        this.testResult = { success: false, message: msg }
        return this.testResult
      } finally {
        this.isTestingKey = false
      }
    },

    async fetchStats(days = 30) {
      this.isLoadingStats = true
      try {
        const res = await api.get('/payments/stats', { params: { days } })
        this.stats = res.data
        return { success: true, data: res.data }
      } catch (err) {
        return { success: false, error: err.response?.data?.detail || 'Failed to load payment stats' }
      } finally {
        this.isLoadingStats = false
      }
    },

    async fetchTransactions({ status = 'all', user_id = null, search = '', limit = 25, offset = 0 } = {}) {
      this.isLoadingTransactions = true
      try {
        const params = { status, limit, offset }
        if (user_id) params.user_id = user_id
        if (search) params.search = search
        const res = await api.get('/payments/transactions', { params })
        this.transactions = res.data
        const total = parseInt(res.headers['x-total-count'] || '0', 10)
        this.totalTransactions = isNaN(total) ? res.data.length : total
        return { success: true, data: res.data, total: this.totalTransactions }
      } catch (err) {
        return { success: false, error: err.response?.data?.detail || 'Failed to load transactions' }
      } finally {
        this.isLoadingTransactions = false
      }
    },

    async cancelTransaction(txId) {
      try {
        const res = await api.post(`/payments/transactions/${txId}/cancel`)
        return res.data
      } catch (err) {
        return { success: false, error: err.response?.data?.detail || 'Failed to cancel transaction' }
      }
    },

    async refreshTransaction(txId) {
      try {
        const res = await api.post(`/payments/transactions/${txId}/refresh`)
        return res.data
      } catch (err) {
        return { success: false, error: err.response?.data?.detail || 'Failed to refresh transaction' }
      }
    },

    async fetchPackages() {
      this.isLoadingPackages = true
      try {
        const res = await api.get('/payments/packages')
        this.packages = res.data
        return { success: true, data: res.data }
      } catch (err) {
        return { success: false, error: err.response?.data?.detail || 'Failed to load packages' }
      } finally {
        this.isLoadingPackages = false
      }
    },

    async createPackage(payload) {
      try {
        const res = await api.post('/payments/packages', payload)
        this.packages.push(res.data)
        return { success: true, data: res.data }
      } catch (err) {
        return { success: false, error: err.response?.data?.detail || 'Failed to create package' }
      }
    },

    async updatePackage(packageId, payload) {
      try {
        const res = await api.put(`/payments/packages/${packageId}`, payload)
        const idx = this.packages.findIndex((p) => p.id === packageId)
        if (idx !== -1) this.packages[idx] = res.data
        return { success: true, data: res.data }
      } catch (err) {
        return { success: false, error: err.response?.data?.detail || 'Failed to update package' }
      }
    },

    async deletePackage(packageId) {
      try {
        await api.delete(`/payments/packages/${packageId}`)
        this.packages = this.packages.filter((p) => p.id !== packageId)
        return { success: true }
      } catch (err) {
        return { success: false, error: err.response?.data?.detail || 'Failed to delete package' }
      }
    },
  },
})
