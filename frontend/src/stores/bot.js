import { defineStore } from 'pinia'
import api from '../api/client'

export const useBotStore = defineStore('bot', {
  state: () => ({
    settings: {
      is_enabled: false,
      bot_token: '',
      api_id: null,
      api_hash: '',
      allowed_datasets: [],
      dataset_fields: {},
      initial_user_coins: 100,
      referral_reward_coins: 10,
      default_field_cost: 5,
      dataset_field_costs: {},
      forced_join_enabled: false,
      forced_join_bot_token: '',
      forced_join_api_endpoint: 'https://api.telegram.org',
      forced_join_channels: [],
      is_running: false,
      bot_info: null,
      last_error: null,
    },
    isLoading: false,
    isSaving: false,
    isTesting: false,
    isTestingFJoin: false,
    isAddingChannel: false,
    isTestingResultBot: false,
    testResult: null,
    testFJoinResult: null,
    resultBotTestResult: null,
    error: null,

    // Bot Users state
    users: [],
    totalUsers: 0,
    isLoadingUsers: false,

    // Gift Codes state
    giftCodes: [],
    totalGiftCodes: 0,
    isLoadingGiftCodes: false,

    // Forced Join state
    forcedJoinStats: null,
    isLoadingFJoinStats: false,
    forcedJoinLogs: [],
    totalFJoinLogs: 0,
    isLoadingFJoinLogs: false,
  }),

  actions: {
    async fetchSettings() {
      this.isLoading = true
      this.error = null
      try {
        const res = await api.get('/bot/settings')
        this.settings = res.data
        return { success: true, data: res.data }
      } catch (err) {
        const msg = err.response?.data?.detail || 'Failed to load bot settings'
        this.error = msg
        return { success: false, error: msg }
      } finally {
        this.isLoading = false
      }
    },

    async updateSettings(payload) {
      this.isSaving = true
      this.error = null
      try {
        const res = await api.put('/bot/settings', payload)
        this.settings = res.data
        return { success: true, data: res.data }
      } catch (err) {
        const msg = err.response?.data?.detail || 'Failed to save bot settings'
        this.error = msg
        return { success: false, error: msg }
      } finally {
        this.isSaving = false
      }
    },

    async testConnection(credentials) {
      this.isTesting = true
      this.testResult = null
      try {
        const res = await api.post('/bot/test', credentials)
        this.testResult = res.data
        return res.data
      } catch (err) {
        const msg = err.response?.data?.detail || 'Failed to test bot connection'
        this.testResult = { success: false, error: msg }
        return this.testResult
      } finally {
        this.isTesting = false
      }
    },

    async testForcedJoinToken(credentials) {
      this.isTestingFJoin = true
      this.testFJoinResult = null
      try {
        const res = await api.post('/bot/forced-join/test', credentials)
        this.testFJoinResult = res.data
        return res.data
      } catch (err) {
        const msg = err.response?.data?.detail || 'Failed to test forced join token'
        this.testFJoinResult = { success: false, error: msg }
        return this.testFJoinResult
      } finally {
        this.isTestingFJoin = false
      }
    },

    async testResultBot(credentials) {
      this.isTestingResultBot = true
      this.resultBotTestResult = null
      try {
        const res = await api.post('/bot/result-bot/test', credentials)
        this.resultBotTestResult = res.data
        if (res.data.success && res.data.bot_info?.username) {
          this.settings.result_bot_username = res.data.bot_info.username
        }
        return res.data
      } catch (err) {
        const msg = err.response?.data?.detail || 'Failed to test result bot token'
        this.resultBotTestResult = { success: false, error: msg }
        return this.resultBotTestResult
      } finally {
        this.isTestingResultBot = false
      }
    },

    async addChannel(channelInput) {
      this.isAddingChannel = true
      try {
        const res = await api.post('/bot/channels/add', { channel: channelInput })
        if (res.data.success && res.data.channel) {
          if (!this.settings.forced_join_channels) this.settings.forced_join_channels = []
          this.settings.forced_join_channels.push(res.data.channel)
        }
        return res.data
      } catch (err) {
        return { success: false, error: err.response?.data?.detail || 'Failed to add channel' }
      } finally {
        this.isAddingChannel = false
      }
    },

    async removeChannel(chatId) {
      try {
        const res = await api.delete(`/bot/channels/${chatId}`)
        if (this.settings.forced_join_channels) {
          this.settings.forced_join_channels = this.settings.forced_join_channels.filter(
            (c) => String(c.chat_id) !== String(chatId)
          )
        }
        return { success: true }
      } catch (err) {
        return { success: false, error: err.response?.data?.detail || 'Failed to remove channel' }
      }
    },

    async restartBot() {
      try {
        const res = await api.post('/bot/restart')
        await this.fetchSettings()
        return res.data
      } catch (err) {
        return { success: false, error: err.response?.data?.detail || 'Failed to restart bot' }
      }
    },

    async restartResultBot() {
      try {
        const res = await api.post('/bot/result-bot/restart')
        return res.data
      } catch (err) {
        return { success: false, error: err.response?.data?.detail || 'Failed to restart result bot' }
      }
    },

    async fetchRuntimeStats() {
      try {
        const res = await api.get('/bot/runtime-stats')
        return { success: true, data: res.data }
      } catch (err) {
        return { success: false, error: err.response?.data?.detail || 'Failed to fetch runtime stats' }
      }
    },

    async broadcastToUsers({ message, only_active = true }) {
      try {
        const res = await api.post('/bot/broadcast', { message, only_active })
        return res.data
      } catch (err) {
        return { success: false, error: err.response?.data?.detail || 'Failed to send broadcast' }
      }
    },

    // ================= BOT USERS ACTIONS =================

    async fetchUsers({ search = '', is_banned = null, limit = 50, offset = 0 } = {}) {
      this.isLoadingUsers = true
      try {
        const params = { limit, offset }
        if (search) params.search = search
        if (is_banned !== null && is_banned !== undefined) params.is_banned = is_banned

        const res = await api.get('/bot/users', { params })
        this.users = res.data
        const total = parseInt(res.headers['x-total-count'] || '0', 10)
        this.totalUsers = isNaN(total) ? res.data.length : total
        return { success: true, data: res.data, total: this.totalUsers }
      } catch (err) {
        return { success: false, error: err.response?.data?.detail || 'Failed to fetch bot users' }
      } finally {
        this.isLoadingUsers = false
      }
    },

    async updateBotUser(userId, payload) {
      try {
        const res = await api.put(`/bot/users/${userId}`, payload)
        const idx = this.users.findIndex((u) => u.user_id === userId)
        if (idx !== -1) {
          this.users[idx] = res.data
        }
        return { success: true, data: res.data }
      } catch (err) {
        return { success: false, error: err.response?.data?.detail || 'Failed to update bot user' }
      }
    },

    async bulkBotUserAction({ user_ids, action, amount = 0 }) {
      try {
        const res = await api.post('/bot/users/bulk', { user_ids, action, amount })
        return { success: true, data: res.data }
      } catch (err) {
        return { success: false, error: err.response?.data?.detail || 'Failed to execute bulk action' }
      }
    },

    // ================= GIFT CODES ACTIONS =================

    async fetchGiftCodes({ search = '', limit = 50, offset = 0 } = {}) {
      this.isLoadingGiftCodes = true
      try {
        const params = { limit, offset }
        if (search) params.search = search

        const res = await api.get('/bot/gift-codes', { params })
        this.giftCodes = res.data
        const total = parseInt(res.headers['x-total-count'] || '0', 10)
        this.totalGiftCodes = isNaN(total) ? res.data.length : total
        return { success: true, data: res.data, total: this.totalGiftCodes }
      } catch (err) {
        return { success: false, error: err.response?.data?.detail || 'Failed to fetch gift codes' }
      } finally {
        this.isLoadingGiftCodes = false
      }
    },

    async createGiftCode(payload) {
      try {
        const res = await api.post('/bot/gift-codes', payload)
        this.giftCodes.unshift(res.data)
        this.totalGiftCodes += 1
        return { success: true, data: res.data }
      } catch (err) {
        return { success: false, error: err.response?.data?.detail || 'Failed to create gift code' }
      }
    },

    async updateGiftCode(codeId, payload) {
      try {
        const res = await api.put(`/bot/gift-codes/${codeId}`, payload)
        const idx = this.giftCodes.findIndex((c) => c.id === codeId)
        if (idx !== -1) {
          this.giftCodes[idx] = res.data
        }
        return { success: true, data: res.data }
      } catch (err) {
        return { success: false, error: err.response?.data?.detail || 'Failed to update gift code' }
      }
    },

    async deleteGiftCode(codeId) {
      try {
        await api.delete(`/bot/gift-codes/${codeId}`)
        this.giftCodes = this.giftCodes.filter((c) => c.id !== codeId)
        this.totalGiftCodes = Math.max(0, this.totalGiftCodes - 1)
        return { success: true }
      } catch (err) {
        return { success: false, error: err.response?.data?.detail || 'Failed to delete gift code' }
      }
    },

    async fetchGiftCodeRedemptions(codeId, { limit = 50, offset = 0 } = {}) {
      try {
        const res = await api.get(`/bot/gift-codes/${codeId}/redemptions`, { params: { limit, offset } })
        const total = parseInt(res.headers['x-total-count'] || '0', 10)
        return { success: true, data: res.data, total }
      } catch (err) {
        return { success: false, error: err.response?.data?.detail || 'Failed to fetch redemptions' }
      }
    },

    // ================= AUDIT / ACTIVITY LOGS =================

    async fetchUserLogs(userId, { activity_type = '', limit = 50, offset = 0 } = {}) {
      try {
        const params = { limit, offset }
        if (activity_type) params.activity_type = activity_type
        const res = await api.get(`/bot/users/${userId}/logs`, { params })
        const total = parseInt(res.headers['x-total-count'] || '0', 10)
        return { success: true, data: res.data, total }
      } catch (err) {
        return { success: false, error: err.response?.data?.detail || 'Failed to fetch user activity logs' }
      }
    },

    async fetchAllLogs({ user_id = null, activity_type = '', limit = 50, offset = 0 } = {}) {
      try {
        const params = { limit, offset }
        if (user_id) params.user_id = user_id
        if (activity_type) params.activity_type = activity_type
        const res = await api.get('/bot/logs', { params })
        const total = parseInt(res.headers['x-total-count'] || '0', 10)
        return { success: true, data: res.data, total }
      } catch (err) {
        return { success: false, error: err.response?.data?.detail || 'Failed to fetch activity logs' }
      }
    },

    // ================= FORCED JOIN STATS & LOGS =================

    async fetchForcedJoinStats() {
      this.isLoadingFJoinStats = true
      try {
        const res = await api.get('/bot/forced-join/stats')
        this.forcedJoinStats = res.data
        return { success: true, data: res.data }
      } catch (err) {
        return { success: false, error: err.response?.data?.detail || 'Failed to fetch forced join stats' }
      } finally {
        this.isLoadingFJoinStats = false
      }
    },

    async fetchForcedJoinLogs({ limit = 50, offset = 0 } = {}) {
      this.isLoadingFJoinLogs = true
      try {
        const res = await api.get('/bot/forced-join/logs', { params: { limit, offset } })
        this.forcedJoinLogs = res.data
        const total = parseInt(res.headers['x-total-count'] || '0', 10)
        this.totalFJoinLogs = isNaN(total) ? res.data.length : total
        return { success: true, data: res.data, total: this.totalFJoinLogs }
      } catch (err) {
        return { success: false, error: err.response?.data?.detail || 'Failed to fetch forced join logs' }
      } finally {
        this.isLoadingFJoinLogs = false
      }
    },
  },
})
