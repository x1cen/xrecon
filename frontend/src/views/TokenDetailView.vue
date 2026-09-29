<template>
  <div class="h-screen w-full overflow-y-auto bg-slate-950 text-slate-100 selection:bg-indigo-600 selection:text-white">
    <!-- Atmospheric Background Glow -->
    <div class="fixed inset-0 overflow-hidden pointer-events-none">
      <div class="absolute -top-60 -right-60 w-[500px] h-[500px] bg-indigo-600/10 rounded-full blur-3xl"></div>
      <div class="absolute -bottom-60 -left-60 w-[400px] h-[400px] bg-purple-600/10 rounded-full blur-3xl"></div>
    </div>

    <!-- Navigation Header -->
    <header class="border-b border-slate-800/80 bg-slate-900/60 backdrop-blur-xl sticky top-0 z-30">
      <div class="max-w-4xl mx-auto px-4 sm:px-6 h-16 flex items-center justify-between">
        <div class="flex items-center space-x-3">
          <div class="w-9 h-9 rounded-xl bg-gradient-to-tr from-indigo-500 via-indigo-600 to-purple-600 flex items-center justify-center shadow-lg shadow-indigo-500/25 text-white font-bold font-mono text-sm shrink-0">
            XR
          </div>
          <div>
            <span class="text-sm font-bold text-white tracking-wide block">XRecon Client Portal</span>
            <span class="text-[10px] text-indigo-400 font-mono">TOKEN TELEMETRY & QUOTA</span>
          </div>
        </div>

        <div v-if="tokenUuid" class="flex items-center space-x-2.5">
          <router-link
            :to="`/token/${tokenUuid}/usage`"
            class="px-3.5 py-2 bg-gradient-to-r from-emerald-600 to-teal-600 hover:from-emerald-500 hover:to-teal-500 text-white rounded-xl text-xs font-semibold shadow-lg shadow-emerald-600/20 transition-all flex items-center space-x-1.5"
          >
            <svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 6.253v13m0-13C10.832 5.477 9.246 5 7.5 5S4.168 5.477 3 6.253v13C4.168 18.477 5.754 18 7.5 18s3.332.477 4.5 1.253m0-13C13.168 5.477 14.754 5 16.5 5c1.747 0 3.332.477 4.5 1.253v13C19.832 18.477 18.247 18 16.5 18c-1.746 0-3.332.477-4.5 1.253"/>
            </svg>
            <span>API Integration Docs</span>
          </router-link>
        </div>
      </div>
    </header>

    <div class="relative z-10 max-w-4xl mx-auto px-4 sm:px-6 py-8 space-y-6">
      <!-- Loading state -->
      <div v-if="loading" class="flex flex-col items-center justify-center py-24 space-y-4">
        <div class="w-10 h-10 border-4 border-indigo-500 border-t-transparent rounded-full animate-spin"></div>
        <p class="text-slate-400 text-sm">Loading token analytics and telemetry...</p>
      </div>

      <!-- Error state -->
      <div v-else-if="error" class="bg-rose-500/10 border border-rose-500/30 rounded-2xl p-8 text-center space-y-3">
        <div class="w-14 h-14 rounded-2xl bg-rose-500/20 text-rose-400 flex items-center justify-center mx-auto">
          <svg class="w-7 h-7" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 9v2m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z"/>
          </svg>
        </div>
        <h2 class="text-lg font-bold text-white">Token Not Found</h2>
        <p class="text-xs text-rose-300 max-w-md mx-auto">{{ error }}</p>
      </div>

      <!-- Main Data Loaded View -->
      <template v-else-if="data">
        <!-- Token Hero Card -->
        <div class="bg-gradient-to-br from-slate-900 via-slate-900/90 to-indigo-950/30 border border-slate-800 rounded-3xl p-6 sm:p-7 shadow-xl">
          <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
            <div>
              <div class="flex items-center space-x-2.5">
                <h1 class="text-xl font-bold text-white">{{ data.token.name }}</h1>
                <span
                  :class="data.token.is_active ? 'bg-emerald-500/15 text-emerald-400 border-emerald-500/30' : 'bg-rose-500/15 text-rose-400 border-rose-500/30'"
                  class="px-2.5 py-0.5 rounded-full text-xs font-semibold border"
                >
                  {{ data.token.is_active ? '● Active' : '● Inactive' }}
                </span>
                <span v-if="data.token.is_unlimited" class="bg-purple-500/15 text-purple-300 border-purple-500/30 px-2.5 py-0.5 rounded-full text-xs font-semibold border">
                  ∞ Unlimited Quota
                </span>
              </div>
              <div class="flex items-center space-x-2 mt-2 font-mono text-xs text-slate-400">
                <span class="text-slate-500">Token UUID:</span>
                <span class="text-indigo-300">{{ data.token.token_uuid }}</span>
                <button @click="copyText(data.token.token_uuid, 'Token UUID')" class="p-1 text-slate-500 hover:text-white transition-colors" title="Copy UUID">
                  <svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M8 16H6a2 2 0 01-2-2V6a2 2 0 012-2h8a2 2 0 012 2v2m-6 12h8a2 2 0 002-2v-8a2 2 0 00-2-2h-8a2 2 0 00-2 2v8a2 2 0 002 2z"/>
                  </svg>
                </button>
              </div>
            </div>

            <!-- Allowed Datasets Badge -->
            <div class="text-right text-xs">
              <span class="text-slate-500 block mb-0.5">Authorized Datasets:</span>
              <span class="font-mono text-slate-200">
                {{ data.token.allowed_datasets?.length ? data.token.allowed_datasets.join(', ') : 'All Datasets' }}
              </span>
            </div>
          </div>
        </div>

        <!-- 4 Metrics Stats Grid -->
        <div class="grid grid-cols-2 sm:grid-cols-4 gap-3.5">
          <div class="bg-slate-900/80 border border-slate-800 rounded-2xl p-4 text-center shadow-lg">
            <span class="text-[11px] text-slate-500 block mb-1">Total Lifetime Requests</span>
            <span class="text-xl font-bold font-mono text-white">{{ formatNumber(data.token.total_requests) }}</span>
          </div>

          <div class="bg-slate-900/80 border border-slate-800 rounded-2xl p-4 text-center shadow-lg">
            <span class="text-[11px] text-slate-500 block mb-1">Average Latency</span>
            <span class="text-xl font-bold font-mono text-emerald-400">{{ data.avg_latency_ms }} ms</span>
          </div>

          <div class="bg-slate-900/80 border border-slate-800 rounded-2xl p-4 text-center shadow-lg">
            <span class="text-[11px] text-slate-500 block mb-1">24h Queries Logged</span>
            <span class="text-xl font-bold font-mono text-indigo-400">{{ data.recent_searches.length }}</span>
          </div>

          <div class="bg-slate-900/80 border border-slate-800 rounded-2xl p-4 text-center shadow-lg">
            <span class="text-[11px] text-slate-500 block mb-1">HTTP 200 Success Rate</span>
            <span class="text-xl font-bold font-mono text-purple-400">{{ successRate }}%</span>
          </div>
        </div>

        <!-- 24-Hour Traffic Bar Chart -->
        <div class="bg-slate-900/80 border border-slate-800 rounded-3xl p-5 sm:p-6 shadow-xl space-y-4">
          <div class="flex items-center justify-between">
            <div>
              <h3 class="text-sm font-bold text-white">24-Hour Query Velocity</h3>
              <p class="text-[11px] text-slate-400">Search volume distribution over the past 24 hours</p>
            </div>
            <span class="text-[11px] text-slate-500 font-mono">Max: {{ maxCount }} req/hr</span>
          </div>

          <div class="bg-slate-950 p-4 rounded-2xl border border-slate-800/80">
            <div class="flex items-end space-x-1 h-24 overflow-hidden">
              <template v-for="(pt, i) in data.hourly_traffic" :key="i">
                <div class="flex-1 flex flex-col justify-end h-full group relative">
                  <div
                    :style="{ height: maxCount ? `${Math.max(4, (pt.queries / maxCount) * 80)}px` : '4px' }"
                    :class="pt.queries > 0 ? 'bg-gradient-to-t from-indigo-600 to-indigo-400 group-hover:from-indigo-500 group-hover:to-indigo-300' : 'bg-slate-800/60'"
                    class="w-full rounded-t transition-all cursor-pointer"
                  ></div>
                  <!-- Tooltip -->
                  <div class="absolute bottom-full mb-1 left-1/2 -translate-x-1/2 px-2 py-0.5 bg-slate-900 border border-slate-700 text-white text-[10px] font-mono rounded opacity-0 group-hover:opacity-100 pointer-events-none transition-opacity whitespace-nowrap z-20">
                    {{ pt.hour }}: {{ pt.queries }} queries
                  </div>
                </div>
              </template>
            </div>
            <div class="flex justify-between text-[10px] text-slate-600 font-mono mt-2 pt-1 border-t border-slate-800/60">
              <span>24h ago</span>
              <span>12h ago</span>
              <span>current hour</span>
            </div>
          </div>
        </div>

        <!-- Quota Status Cards (When not unlimited) -->
        <div v-if="!data.token.is_unlimited" class="bg-slate-900/80 border border-slate-800 rounded-3xl p-5 sm:p-6 shadow-xl space-y-4">
          <div class="flex items-center justify-between">
            <h3 class="text-sm font-bold text-white">Rate Limit Quota Status</h3>
            <span class="text-[11px] text-slate-500 font-mono">Enforced per hour / day / week</span>
          </div>

          <div class="grid grid-cols-1 sm:grid-cols-3 gap-3.5">
            <div v-for="p in ratePeriods" :key="p.key" class="bg-slate-950/80 border border-slate-800/80 rounded-2xl p-4 space-y-2">
              <div class="flex items-center justify-between text-xs">
                <span class="text-slate-400 font-semibold">{{ p.label }}</span>
                <span class="font-mono text-xs" :class="isNear(p) ? 'text-amber-400 font-bold' : 'text-slate-300'">
                  {{ data.token[p.usedKey] }} / {{ data.token[p.limitKey] || '∞' }}
                </span>
              </div>

              <div v-if="data.token[p.limitKey]" class="h-2 bg-slate-800 rounded-full overflow-hidden">
                <div
                  class="h-full rounded-full transition-all duration-300"
                  :class="barClass(data.token[p.usedKey], data.token[p.limitKey])"
                  :style="{ width: barPct(data.token[p.usedKey], data.token[p.limitKey]) }"
                ></div>
              </div>

              <div class="flex justify-between text-[10px] font-mono text-slate-500">
                <span>Used: {{ barPct(data.token[p.usedKey], data.token[p.limitKey]) }}</span>
                <span>Remaining: {{ data.token[p.remainKey] ?? (data.token[p.limitKey] - data.token[p.usedKey]) }}</span>
              </div>
            </div>
          </div>
        </div>

        <!-- Recent Search Queries (Up to 100 Logs) -->
        <div class="bg-slate-900/80 border border-slate-800 rounded-3xl overflow-hidden shadow-xl space-y-0">
          <div class="p-5 border-b border-slate-800 flex items-center justify-between">
            <div>
              <h3 class="text-sm font-bold text-white">Recent Search Activity</h3>
              <p class="text-[11px] text-slate-400">Up to last 100 queries recorded within the last 24 hours</p>
            </div>
            <span class="text-xs font-mono px-2.5 py-1 rounded-full bg-slate-950 border border-slate-800 text-slate-400">
              {{ data.recent_searches.length }} queries
            </span>
          </div>

          <div v-if="data.recent_searches.length === 0" class="p-12 text-center text-slate-500 text-xs">
            No queries logged in the last 24 hours.
          </div>

          <div v-else class="overflow-x-auto max-h-80 overflow-y-auto">
            <table class="w-full text-left text-xs">
              <thead class="bg-slate-950 text-slate-400 font-semibold sticky top-0 border-b border-slate-800">
                <tr>
                  <th class="py-2.5 px-4 whitespace-nowrap">Timestamp</th>
                  <th class="py-2.5 px-4">Query</th>
                  <th class="py-2.5 px-4">Dataset</th>
                  <th class="py-2.5 px-4">Field</th>
                  <th class="py-2.5 px-4">Match Mode</th>
                  <th class="py-2.5 px-4">Latency</th>
                  <th class="py-2.5 px-4 text-center">Status</th>
                </tr>
              </thead>
              <tbody class="divide-y divide-slate-800/60 font-mono text-[11px]">
                <tr v-for="(log, i) in data.recent_searches" :key="i" class="hover:bg-slate-800/40 transition-colors">
                  <td
                    @click="copyText(log.timestamp, 'Timestamp')"
                    class="py-2 px-4 text-slate-500 whitespace-nowrap cursor-pointer hover:text-slate-300 hover:bg-indigo-500/15 transition-colors select-none"
                    title="Click to copy timestamp"
                  >
                    {{ formatTime(log.timestamp) }}
                  </td>
                  <td
                    @click="copyText(log.query, 'Search Query')"
                    class="py-2 px-4 text-white max-w-[140px] truncate cursor-pointer hover:text-indigo-300 hover:bg-indigo-500/15 transition-colors select-none"
                    :title="`Click to copy: ${log.query}`"
                  >
                    {{ log.query }}
                  </td>
                  <td
                    @click="copyText(log.dataset_id, 'Dataset ID')"
                    class="py-2 px-4 text-indigo-300 truncate max-w-[100px] cursor-pointer hover:underline hover:bg-indigo-500/15 transition-colors select-none"
                    :title="`Click to copy: ${log.dataset_id}`"
                  >
                    {{ log.dataset_id }}
                  </td>
                  <td
                    @click="copyText(log.field, 'Field Name')"
                    class="py-2 px-4 text-slate-400 cursor-pointer hover:text-white hover:bg-indigo-500/15 transition-colors select-none"
                    title="Click to copy field"
                  >
                    {{ log.field }}
                  </td>
                  <td
                    @click="copyText(log.match_type, 'Match Mode')"
                    class="py-2 px-4 text-slate-500 cursor-pointer hover:text-slate-300 hover:bg-indigo-500/15 transition-colors select-none"
                    title="Click to copy match mode"
                  >
                    {{ log.match_type }}
                  </td>
                  <td
                    @click="copyText(parseFloat(log.latency_ms || 0).toFixed(1) + ' ms', 'Latency')"
                    class="py-2 px-4 cursor-pointer hover:bg-indigo-500/15 transition-colors select-none"
                    :class="parseFloat(log.latency_ms || 0) > 100 ? 'text-amber-400' : 'text-emerald-400'"
                    title="Click to copy latency"
                  >
                    {{ parseFloat(log.latency_ms || 0).toFixed(1) }} ms
                  </td>
                  <td
                    @click="copyText(String(log.status_code), 'Status Code')"
                    class="py-2 px-4 text-center cursor-pointer hover:bg-indigo-500/15 transition-colors select-none"
                    title="Click to copy status code"
                  >
                    <span :class="log.status_code === 200 ? 'text-emerald-400 font-bold' : 'text-rose-400 font-bold'">
                      {{ log.status_code }}
                    </span>
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
        </div>

        <!-- Footer -->
        <div class="text-center text-[11px] text-slate-600 font-mono pb-8 pt-2">
          XRecon Analytical Search Platform • Token Telemetry Feed
        </div>
      </template>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { useToast } from '../composables/useToast'
import api from '../api/client'

const route = useRoute()
const { success } = useToast()

const loading = ref(true)
const error = ref(null)
const data = ref(null)

const tokenUuid = computed(() => route.params.token_uuid)

onMounted(async () => {
  try {
    const res = await api.get(`/tokens/public/${tokenUuid.value}/detail`)
    data.value = res.data
  } catch (err) {
    error.value = err.response?.data?.detail || 'Failed to load token telemetry'
  } finally {
    loading.value = false
  }
})

const maxCount = computed(() => {
  if (!data.value?.hourly_traffic) return 1
  return Math.max(1, ...data.value.hourly_traffic.map((p) => p.queries))
})

const successRate = computed(() => {
  if (!data.value?.status_distribution) return 100
  const dist = data.value.status_distribution
  const ok = dist['200'] || 0
  const total = Object.values(dist).reduce((a, v) => a + v, 0)
  if (!total) return 100
  return Math.round((ok / total) * 100)
})

const ratePeriods = [
  { key: 'hourly', label: 'Hourly Quota', usedKey: 'current_hourly_usage', limitKey: 'rate_limit_hourly', remainKey: 'remaining_hourly' },
  { key: 'daily', label: 'Daily Quota', usedKey: 'current_daily_usage', limitKey: 'rate_limit_daily', remainKey: 'remaining_daily' },
  { key: 'weekly', label: 'Weekly Quota', usedKey: 'current_weekly_usage', limitKey: 'rate_limit_weekly', remainKey: 'remaining_weekly' },
]

const isNear = (p) => {
  const used = data.value?.token?.[p.usedKey] || 0
  const limit = data.value?.token?.[p.limitKey] || 0
  return limit > 0 && (used / limit) >= 0.7
}

const barPct = (used, limit) => {
  if (!limit) return '0%'
  return `${Math.min(100, Math.round((used / limit) * 100))}%`
}

const barClass = (used, limit) => {
  if (!limit) return 'bg-slate-600'
  const pct = (used / limit) * 100
  if (pct >= 90) return 'bg-rose-500'
  if (pct >= 70) return 'bg-amber-500'
  return 'bg-indigo-500'
}

const copyText = (text, label = 'Text') => {
  if (!text) return
  navigator.clipboard.writeText(text)
  success(`${label} copied to clipboard!`)
}

const formatNumber = (n) => {
  if (!n) return '0'
  return Number(n).toLocaleString('en-US')
}

const formatTime = (ts) => {
  if (!ts) return ''
  try {
    return new Date(ts).toLocaleTimeString('en-US', { hour: '2-digit', minute: '2-digit', second: '2-digit', hour12: false })
  } catch {
    return ts
  }
}
</script>
