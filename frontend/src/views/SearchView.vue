<template>
  <div class="space-y-6">
    <!-- Page Header -->
    <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
      <div>
        <h1 class="text-2xl font-bold text-white tracking-tight">Search Playground</h1>
        <p class="text-sm text-slate-400 mt-1">
          Ultra-fast search console querying ClickHouse tables on indexed columns
        </p>
      </div>

      <!-- Latency Badge if searched -->
      <div v-if="searchResponse" class="flex items-center space-x-3">
        <div class="bg-indigo-950/60 border border-indigo-500/30 px-3 py-1.5 rounded-xl flex items-center space-x-2 text-xs">
          <span class="w-2 h-2 rounded-full bg-emerald-400"></span>
          <span class="text-slate-400">Latency:</span>
          <span class="font-mono font-bold text-emerald-400">{{ searchResponse.took_ms }} ms</span>
        </div>
        <div class="bg-slate-900 border border-slate-800 px-3 py-1.5 rounded-xl text-xs text-slate-300 font-mono">
          {{ formatNumber(searchResponse.total) }} records found
        </div>
      </div>
    </div>

    <!-- Search Query Builder Card -->
    <div class="bg-slate-900/80 border border-slate-800 rounded-2xl p-5 shadow-xl space-y-4">
      <!-- Dataset Header & Notes if available -->
      <div v-if="currentDataset?.description" class="p-3 bg-slate-950/60 border border-slate-800/80 rounded-xl text-xs text-slate-300 flex items-start space-x-2">
        <svg class="w-4 h-4 text-indigo-400 shrink-0 mt-0.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z"/>
        </svg>
        <span><strong class="text-slate-400">Description:</strong> {{ currentDataset.description }}</span>
      </div>

      <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
        <!-- 1. Select Dataset -->
        <div>
          <label class="block text-xs font-semibold text-slate-300 mb-1.5">Target Dataset:</label>
          <select
            v-model="selectedDatasetId"
            @change="onDatasetChange"
            class="w-full px-3 py-2.5 bg-slate-950 border border-slate-700 rounded-xl text-white text-xs focus:border-indigo-500"
          >
            <option value="" disabled>Select a dataset</option>
            <option
              v-for="ds in readyDatasets"
              :key="ds.dataset_id"
              :value="ds.dataset_id"
            >
              {{ ds.display_name }} ({{ formatNumber(ds.total_rows) }} rows)
            </option>
          </select>
        </div>

        <!-- 2. Select Field -->
        <div>
          <label class="block text-xs font-semibold text-slate-300 mb-1.5">Search Field:</label>
          <select
            v-model="selectedField"
            :disabled="!currentDataset"
            class="w-full px-3 py-2.5 bg-slate-950 border border-slate-700 rounded-xl text-white text-xs focus:border-indigo-500 disabled:opacity-50 font-mono"
          >
            <option value="">All Indexed Fields ({{ currentDataset?.indexed_columns?.length || 0 }})</option>
            <option
              v-for="col in currentDataset?.indexed_columns || []"
              :key="col"
              :value="col"
            >
              {{ col }}
            </option>
          </select>
        </div>

        <!-- 3. Match Type -->
        <div>
          <label class="block text-xs font-semibold text-slate-300 mb-1.5">Match Type:</label>
          <select
            v-model="matchType"
            class="w-full px-3 py-2.5 bg-slate-950 border border-slate-700 rounded-xl text-white text-xs focus:border-indigo-500"
          >
            <option value="contains">Substring (Contains / ILIKE)</option>
            <option value="exact">Exact Match (= / Exact)</option>
            <option value="prefix">Prefix (Starts With)</option>
          </select>
        </div>

        <!-- 4. Page Size -->
        <div>
          <label class="block text-xs font-semibold text-slate-300 mb-1.5">Results Per Page:</label>
          <select
            v-model.number="pageSize"
            class="w-full px-3 py-2.5 bg-slate-950 border border-slate-700 rounded-xl text-white text-xs focus:border-indigo-500"
          >
            <option :value="10">10 records</option>
            <option :value="25">25 records</option>
            <option :value="50">50 records</option>
            <option :value="100">100 records</option>
          </select>
        </div>
      </div>

      <!-- Sorting Options Row -->
      <div v-if="currentDataset" class="grid grid-cols-1 sm:grid-cols-2 gap-3 pt-1">
        <div>
          <label class="block text-[11px] font-medium text-slate-400 mb-1">
            Sort By Column:
            <span v-if="currentDataset?.order_by_columns?.[0]" class="text-amber-400 font-mono text-[10px]">
              (Default: {{ currentDataset.order_by_columns[0] }})
            </span>
          </label>
          <select
            v-model="sortBy"
            class="w-full px-3 py-1.5 bg-slate-950 border border-slate-700 rounded-lg text-white text-xs font-mono focus:border-indigo-500"
          >
            <option value="">Dataset Default Order</option>
            <option
              v-for="col in availableColumns"
              :key="col"
              :value="col"
            >
              {{ col }}
            </option>
          </select>
        </div>

        <div>
          <label class="block text-[11px] font-medium text-slate-400 mb-1">Sort Direction:</label>
          <div class="flex space-x-2">
            <button
              type="button"
              @click="sortOrder = 'asc'"
              :class="[
                sortOrder === 'asc' ? 'bg-indigo-600 text-white font-bold' : 'bg-slate-950 text-slate-400 border border-slate-700',
                'flex-1 py-1.5 px-3 rounded-lg text-xs transition-colors'
              ]"
            >
              Ascending (ASC) ↑
            </button>
            <button
              type="button"
              @click="sortOrder = 'desc'"
              :class="[
                sortOrder === 'desc' ? 'bg-indigo-600 text-white font-bold' : 'bg-slate-950 text-slate-400 border border-slate-700',
                'flex-1 py-1.5 px-3 rounded-lg text-xs transition-colors'
              ]"
            >
              Descending (DESC) ↓
            </button>
          </div>
        </div>
      </div>

      <!-- Search Input & Submit Button -->
      <form @submit.prevent="executeSearch(1)" class="flex gap-2 pt-1">
        <div class="relative flex-1">
          <input
            v-model="searchQuery"
            type="text"
            required
            :placeholder="getPlaceholder()"
            class="w-full px-4 py-3 bg-slate-950 border border-slate-700 rounded-xl text-white placeholder-slate-500 focus:outline-none focus:border-indigo-500 text-sm font-mono"
          />
          <div v-if="searchQuery" @click="searchQuery = ''" class="absolute right-3 top-3.5 text-slate-500 hover:text-white cursor-pointer">
            <svg class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12"/>
            </svg>
          </div>
        </div>

        <button
          type="submit"
          :disabled="!selectedDatasetId || !searchQuery || isSearching"
          class="px-6 py-3 bg-indigo-600 hover:bg-indigo-500 text-white font-semibold text-xs rounded-xl shadow-lg shadow-indigo-600/25 disabled:opacity-50 flex items-center space-x-2 shrink-0"
        >
          <span v-if="isSearching" class="animate-spin w-4 h-4 border-2 border-white border-t-transparent rounded-full"></span>
          <span>{{ isSearching ? 'Searching...' : 'Search' }}</span>
        </button>
      </form>

      <!-- Indexed Fields Information Pill & Output Fields Count -->
      <div v-if="currentDataset" class="flex flex-wrap items-center justify-between gap-2 text-xs text-slate-400 pt-2 border-t border-slate-800/80">
        <div class="flex items-center space-x-2 min-w-0 flex-1">
          <span class="text-slate-500 shrink-0">Indexed Fields:</span>
          <div class="flex flex-wrap gap-1.5 max-h-24 overflow-y-auto pr-1">
            <span
              v-for="col in currentDataset.indexed_columns"
              :key="col"
              @click="selectedField = col"
              :class="[
                selectedField === col ? 'bg-indigo-600 text-white font-semibold' : 'bg-slate-800 text-slate-300 hover:bg-slate-700',
                'px-2 py-0.5 rounded text-[11px] font-mono cursor-pointer transition-colors truncate max-w-[160px]'
              ]"
              :title="col"
            >
              {{ col }}
            </span>
          </div>
        </div>

        <div class="flex items-center space-x-3 text-[11px]">
          <span v-if="currentDataset.display_columns?.length" class="text-purple-300">
            Output: {{ currentDataset.display_columns.length }} columns projected
          </span>
          <span v-else class="text-slate-500">
            Output: All columns
          </span>
        </div>
      </div>
    </div>

    <!-- Error Callout -->
    <div
      v-if="errorMessage"
      class="p-4 bg-rose-500/15 border border-rose-500/30 rounded-2xl text-xs text-rose-300 flex items-center space-x-2"
    >
      <svg class="w-5 h-5 text-rose-400 shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24">
        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 8v4m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z"/>
      </svg>
      <span>{{ errorMessage }}</span>
    </div>

    <!-- Results Container -->
    <div v-if="searchResponse" class="space-y-4">
      <!-- Toolbar: View Mode & Export -->
      <div class="flex items-center justify-between">
        <div class="flex items-center space-x-2">
          <button
            @click="viewMode = 'table'"
            :class="[
              viewMode === 'table' ? 'bg-indigo-600 text-white' : 'bg-slate-800 text-slate-400 hover:text-white',
              'px-3 py-1.5 rounded-lg text-xs font-medium transition-colors'
            ]"
          >
            Table View
          </button>
          <button
            @click="viewMode = 'json'"
            :class="[
              viewMode === 'json' ? 'bg-indigo-600 text-white' : 'bg-slate-800 text-slate-400 hover:text-white',
              'px-3 py-1.5 rounded-lg text-xs font-medium transition-colors'
            ]"
          >
            JSON View
          </button>
        </div>

        <button
          @click="exportJson"
          class="px-3 py-1.5 bg-slate-800 hover:bg-slate-700 text-slate-300 text-xs rounded-xl flex items-center space-x-1.5 border border-slate-700/60 transition-colors shadow-sm"
        >
          <svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-4l-4 4m0 0l-4-4m4 4V4"/>
          </svg>
          <span>Export JSON</span>
        </button>
      </div>

      <!-- Table View -->
      <div v-if="viewMode === 'table'" class="bg-slate-900/70 border border-slate-800 rounded-2xl overflow-hidden shadow-xl">
        <div v-if="searchResponse.results.length === 0" class="p-12 text-center text-slate-400 text-xs">
          No records matched your search query.
        </div>
        <div v-else class="overflow-x-auto">
          <table class="w-full text-left text-xs">
            <thead class="bg-slate-950 text-slate-400 font-semibold border-b border-slate-800">
              <tr>
                <th class="py-3 px-3 w-12 text-center text-slate-600">#</th>
                <th
                  v-for="col in searchResponse.columns"
                  :key="col"
                  class="py-3 px-3 font-mono whitespace-nowrap"
                  :class="{ 'text-indigo-400': searchResponse.indexed_columns.includes(col) }"
                >
                  {{ col }}
                  <span v-if="searchResponse.indexed_columns.includes(col)" class="text-[9px] bg-indigo-500/20 text-indigo-300 px-1 py-0.2 rounded ml-1">IDX</span>
                </th>
              </tr>
            </thead>
            <tbody class="divide-y divide-slate-800/80">
              <tr
                v-for="(row, idx) in searchResponse.results"
                :key="idx"
                class="hover:bg-slate-800/30 font-mono transition-colors"
              >
                <td class="py-2.5 px-3 text-center text-slate-600 font-mono text-[11px]">
                  {{ (searchResponse.page - 1) * searchResponse.page_size + idx + 1 }}
                </td>
                <td
                  v-for="col in searchResponse.columns"
                  :key="col"
                  @click="copyCellValue(row[col], `${idx}_${col}`)"
                  class="py-2.5 px-3 whitespace-nowrap max-w-xs truncate transition-colors duration-150 cursor-pointer select-none"
                  :class="copiedCellId === `${idx}_${col}`
                    ? 'bg-emerald-500/15 text-emerald-300'
                    : 'text-slate-300 hover:bg-indigo-600/10 hover:text-white'"
                  :title="row[col] !== null && row[col] !== undefined ? String(row[col]) : 'null'"
                >
                  <span v-if="row[col] !== null && row[col] !== undefined">{{ row[col] }}</span>
                  <span v-else class="text-slate-600 italic">null</span>
                </td>
              </tr>
            </tbody>
          </table>
        </div>

        <!-- Pagination Controls -->
        <div v-if="searchResponse.total_pages > 1" class="p-4 border-t border-slate-800 flex items-center justify-between text-xs">
          <div class="text-slate-400">
            Page <span class="text-white font-bold">{{ searchResponse.page }}</span> of <span class="text-white font-bold">{{ searchResponse.total_pages }}</span>
          </div>
          <div class="flex items-center space-x-2">
            <button
              :disabled="searchResponse.page <= 1"
              @click="executeSearch(searchResponse.page - 1)"
              class="px-3 py-1.5 bg-slate-800 hover:bg-slate-700 text-slate-300 rounded-lg disabled:opacity-30"
            >
              Previous
            </button>
            <button
              :disabled="searchResponse.page >= searchResponse.total_pages"
              @click="executeSearch(searchResponse.page + 1)"
              class="px-3 py-1.5 bg-slate-800 hover:bg-slate-700 text-slate-300 rounded-lg disabled:opacity-30"
            >
              Next
            </button>
          </div>
        </div>
      </div>

      <!-- JSON View -->
      <div v-else class="bg-slate-950 border border-slate-800 rounded-2xl p-4 font-mono text-xs text-indigo-300 overflow-x-auto max-h-[500px]">
        <pre>{{ JSON.stringify(searchResponse.results, null, 2) }}</pre>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { useDatasetStore } from '../stores/datasets'
import { useToast } from '../composables/useToast'
import api from '../api/client'

const route = useRoute()
const datasetStore = useDatasetStore()
const { success } = useToast()

const selectedDatasetId = ref('')
const selectedField = ref('')
const matchType = ref('contains')
const pageSize = ref(25)
const searchQuery = ref('')
const isSearching = ref(false)
const searchResponse = ref(null)
const errorMessage = ref('')
const sortBy = ref('')
const sortOrder = ref('asc')
const viewMode = ref('table')

// Click-to-copy cell tracking
const copiedCellId = ref(null)
let copyResetTimer = null

const copyCellValue = (val, cellId) => {
  if (val === null || val === undefined) return
  const str = String(val)
  navigator.clipboard.writeText(str)

  copiedCellId.value = cellId
  if (copyResetTimer) clearTimeout(copyResetTimer)
  copyResetTimer = setTimeout(() => {
    copiedCellId.value = null
  }, 1500)

  const preview = str.length > 32 ? str.substring(0, 30) + '...' : str
  success(`Copied to clipboard: "${preview}"`)
}

const readyDatasets = computed(() => {
  return datasetStore.datasets.filter((d) => d.status === 'ready')
})

const currentDataset = computed(() => {
  return datasetStore.datasets.find((d) => d.dataset_id === selectedDatasetId.value)
})

const availableColumns = computed(() => {
  return currentDataset.value?.schema_info?.map((c) => c.name) || []
})

onMounted(async () => {
  await datasetStore.fetchDatasets()
  if (route.query.dataset_id) {
    selectedDatasetId.value = route.query.dataset_id
  } else if (readyDatasets.value.length > 0) {
    selectedDatasetId.value = readyDatasets.value[0].dataset_id
  }
  if (currentDataset.value) {
    sortBy.value = currentDataset.value.order_by_columns?.[0] || ''
    sortOrder.value = currentDataset.value.order_by_direction || 'asc'
  }
})

const onDatasetChange = () => {
  selectedField.value = ''
  searchResponse.value = null
  if (currentDataset.value) {
    sortBy.value = currentDataset.value.order_by_columns?.[0] || ''
    sortOrder.value = currentDataset.value.order_by_direction || 'asc'
  } else {
    sortBy.value = ''
    sortOrder.value = 'asc'
  }
}

const getPlaceholder = () => {
  if (selectedField.value) {
    return `Search by ${selectedField.value}...`
  }
  return 'Search by keywords, ID, phone number, card...'
}

const executeSearch = async (page = 1) => {
  if (!selectedDatasetId.value || !searchQuery.value) return

  isSearching.value = true
  errorMessage.value = ''
  try {
    const payload = {
      dataset_id: selectedDatasetId.value,
      query: searchQuery.value,
      field: selectedField.value || null,
      match_type: matchType.value,
      page: page,
      page_size: pageSize.value,
    }
    if (sortBy.value) {
      payload.sort_by = sortBy.value
      payload.sort_order = sortOrder.value
    }
    const res = await api.post('/dashboard/search', payload)
    searchResponse.value = res.data
  } catch (err) {
    errorMessage.value = err.response?.data?.detail || 'Failed to execute search'
  } finally {
    isSearching.value = false
  }
}

const exportJson = () => {
  if (!searchResponse.value?.results) return
  const dataStr = 'data:text/json;charset=utf-8,' + encodeURIComponent(JSON.stringify(searchResponse.value.results, null, 2))
  const dlAnchor = document.createElement('a')
  dlAnchor.setAttribute('href', dataStr)
  dlAnchor.setAttribute('download', `${selectedDatasetId.value}_search_results.json`)
  dlAnchor.click()
}

const formatNumber = (num) => {
  if (!num) return '0'
  return Number(num).toLocaleString('en-US')
}
</script>
