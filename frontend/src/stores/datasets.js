import { defineStore } from 'pinia'
import api from '../api/client'

export const useDatasetStore = defineStore('datasets', {
  state: () => ({
    datasets: [],
    localFiles: [],
    detectedUnindexedFiles: [],
    inspectionResult: null,
    isLoading: false,
    isInspecting: false,
    isCreating: false,
    isUpdating: false,
    isReindexing: false,
    isDetectingUnindexed: false,
    error: null,
  }),

  actions: {
    async fetchDatasets() {
      this.isLoading = true
      try {
        const res = await api.get('/datasets')
        this.datasets = res.data
      } catch (err) {
        this.error = err.response?.data?.detail || 'Failed to fetch datasets'
      } finally {
        this.isLoading = false
      }
    },

    async fetchLocalFiles() {
      try {
        const res = await api.get('/system/list-local-parquets')
        this.localFiles = res.data.files || []
      } catch (err) {
        console.error('Error listing local parquets:', err)
      }
    },

    async inspectParquet(filePath) {
      this.isInspecting = true
      this.error = null
      this.inspectionResult = null
      try {
        const res = await api.post('/datasets/inspect', { file_path: filePath })
        this.inspectionResult = res.data
        return { success: true, data: res.data }
      } catch (err) {
        const msg = err.response?.data?.detail || 'Failed to inspect parquet file'
        this.error = msg
        return { success: false, error: msg }
      } finally {
        this.isInspecting = false
      }
    },

    async createDataset({
      dataset_id,
      display_name,
      description,
      file_path,
      indexed_columns,
      order_by_columns,
      order_by_direction,
      display_columns,
    }) {
      this.isCreating = true
      this.error = null
      try {
        const res = await api.post('/datasets', {
          dataset_id,
          display_name,
          description: description || null,
          file_path,
          indexed_columns,
          order_by_columns: order_by_columns || [],
          order_by_direction: order_by_direction || 'asc',
          display_columns: display_columns || [],
        })
        await this.fetchDatasets()
        return { success: true, data: res.data }
      } catch (err) {
        const msg = err.response?.data?.detail || 'Failed to create and index dataset'
        this.error = msg
        return { success: false, error: msg }
      } finally {
        this.isCreating = false
      }
    },

    async updateDataset(datasetId, data) {
      this.isUpdating = true
      this.error = null
      try {
        const res = await api.put(`/datasets/${datasetId}`, data)
        await this.fetchDatasets()
        return { success: true, data: res.data }
      } catch (err) {
        const msg = err.response?.data?.detail || 'Failed to update dataset'
        this.error = msg
        return { success: false, error: msg }
      } finally {
        this.isUpdating = false
      }
    },

    async reindexDataset(datasetId, payload = {}) {
      this.isReindexing = true
      this.error = null
      try {
        const res = await api.post(`/datasets/${datasetId}/reindex`, payload)
        await this.fetchDatasets()
        return { success: true, data: res.data }
      } catch (err) {
        const msg = err.response?.data?.detail || 'Failed to reindex dataset'
        this.error = msg
        return { success: false, error: msg }
      } finally {
        this.isReindexing = false
      }
    },

    async autoIndexAll({ skip_already_imported = true, force_reindex_existing = false } = {}) {
      try {
        const res = await api.post('/datasets/auto-index-all', {
          skip_already_imported,
          force_reindex_existing,
        })
        await this.fetchDatasets()
        return { success: true, data: res.data }
      } catch (err) {
        const msg = err.response?.data?.detail || 'Failed to auto-index datasets'
        return { success: false, error: msg }
      }
    },

    async deleteDataset(datasetId) {
      try {
        await api.delete(`/datasets/${datasetId}`)
        this.datasets = this.datasets.filter((d) => d.dataset_id !== datasetId)
        return { success: true }
      } catch (err) {
        return { success: false, error: err.response?.data?.detail || 'Failed to delete dataset' }
      }
    },

    async retryDataset(datasetId) {
      try {
        await api.post(`/datasets/${datasetId}/retry`)
        await this.fetchDatasets()
        return { success: true }
      } catch (err) {
        return { success: false, error: err.response?.data?.detail || 'Failed to retry indexing' }
      }
    },

    async fetchDetectedUnindexed() {
      this.isDetectingUnindexed = true
      try {
        const res = await api.get('/datasets/detected-unindexed')
        this.detectedUnindexedFiles = res.data.files || []
        return res.data
      } catch (err) {
        console.error('Error detecting unindexed files:', err)
        return { count: 0, files: [] }
      } finally {
        this.isDetectingUnindexed = false
      }
    },

    async quickIndexFile(filePath) {
      try {
        const res = await api.post('/datasets/quick-index-file', { file_path: filePath })
        this.detectedUnindexedFiles = this.detectedUnindexedFiles.filter((f) => f.file_path !== filePath)
        await this.fetchDatasets()
        return { success: true, data: res.data }
      } catch (err) {
        const msg = err.response?.data?.detail || 'Failed to quick-index file'
        return { success: false, error: msg }
      }
    },
  },
})
