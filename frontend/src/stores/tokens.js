import { defineStore } from 'pinia'
import api from '../api/client'

export const useTokenStore = defineStore('tokens', {
  state: () => ({
    tokens: [],
    isLoading: false,
    isCreating: false,
    isUpdating: false,
    error: null,
    newlyCreatedToken: null,
  }),

  actions: {
    async fetchTokens() {
      this.isLoading = true
      try {
        const res = await api.get('/tokens')
        this.tokens = res.data
      } catch (err) {
        this.error = err.response?.data?.detail || 'Failed to fetch tokens'
      } finally {
        this.isLoading = false
      }
    },

    async createToken(payload) {
      this.isCreating = true
      this.error = null
      try {
        const res = await api.post('/tokens', payload)
        this.newlyCreatedToken = res.data
        await this.fetchTokens()
        return { success: true, data: res.data }
      } catch (err) {
        const msg = err.response?.data?.detail || 'Failed to create token'
        this.error = msg
        return { success: false, error: msg }
      } finally {
        this.isCreating = false
      }
    },

    async updateToken(tokenId, patchData) {
      this.isUpdating = true
      try {
        const res = await api.patch(`/tokens/${tokenId}`, patchData)
        const idx = this.tokens.findIndex((t) => t.id === tokenId)
        if (idx !== -1) {
          this.tokens[idx] = res.data
        }
        return { success: true, data: res.data }
      } catch (err) {
        return { success: false, error: err.response?.data?.detail || 'Failed to update token' }
      } finally {
        this.isUpdating = false
      }
    },

    async revokeKey(tokenId) {
      this.isUpdating = true
      try {
        const res = await api.post(`/tokens/${tokenId}/revoke-key`)
        const idx = this.tokens.findIndex((t) => t.id === tokenId)
        if (idx !== -1) {
          this.tokens[idx] = res.data
        }
        return { success: true, data: res.data }
      } catch (err) {
        return { success: false, error: err.response?.data?.detail || 'Failed to revoke API key' }
      } finally {
        this.isUpdating = false
      }
    },

    async bulkAction(action, tokenIds) {
      try {
        const res = await api.post('/tokens/bulk', { action, token_ids: tokenIds })
        await this.fetchTokens()
        return { success: true, data: res.data }
      } catch (err) {
        return { success: false, error: err.response?.data?.detail || `Failed to perform bulk ${action}` }
      }
    },

    async fetchTokenDetail(tokenId) {
      try {
        const res = await api.get(`/tokens/${tokenId}/detail`)
        return { success: true, data: res.data }
      } catch (err) {
        return { success: false, error: err.response?.data?.detail || 'Failed to fetch token detail' }
      }
    },

    async fetchUsageDoc(tokenUuid) {
      try {
        const res = await api.get(`/tokens/public/${tokenUuid}/usage`)
        return { success: true, data: res.data }
      } catch (err) {
        return { success: false, error: err.response?.data?.detail || 'Failed to fetch token usage documentation' }
      }
    },

    async deleteToken(tokenId) {
      try {
        await api.delete(`/tokens/${tokenId}`)
        this.tokens = this.tokens.filter((t) => t.id !== tokenId)
        return { success: true }
      } catch (err) {
        return { success: false, error: err.response?.data?.detail || 'Failed to delete token' }
      }
    },

    async fetchLogs(tokenId) {
      try {
        const res = await api.get(`/tokens/${tokenId}/logs`)
        return res.data
      } catch (err) {
        console.error('Error fetching token logs:', err)
        return []
      }
    },
  },
})
