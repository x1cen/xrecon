<template>
  <div class="space-y-6">
    <!-- Page Header -->
    <div>
      <h1 class="text-2xl font-bold text-white tracking-tight">System Status &amp; API Documentation</h1>
      <p class="text-sm text-slate-400 mt-1">
        Monitor service health, security configurations, and integration guides
      </p>
    </div>

    <!-- Health Overview Cards (live) -->
    <div class="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
      <div class="bg-slate-900/70 border border-slate-800 p-5 rounded-2xl flex items-center space-x-4">
        <div
          class="p-3 rounded-xl shrink-0"
          :class="healthLoading ? 'bg-slate-500/10 text-slate-400' : systemInfo?.postgres_connected ? 'bg-emerald-500/10 text-emerald-400' : 'bg-rose-500/10 text-rose-400'"
        >
          <svg class="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M5 13l4 4L19 7"/>
          </svg>
        </div>
        <div class="min-w-0">
          <span class="text-xs text-slate-500 block truncate">Primary Database</span>
          <span class="text-base font-bold text-white block">PostgreSQL</span>
          <span class="block text-[11px] font-mono mt-0.5" :class="statusClass(systemInfo?.postgres_connected)">
            {{ healthLoading ? 'Checking…' : (systemInfo?.postgres_connected ? 'Connected' : 'Disconnected') }}
          </span>
        </div>
      </div>

      <div class="bg-slate-900/70 border border-slate-800 p-5 rounded-2xl flex items-center space-x-4">
        <div
          class="p-3 rounded-xl shrink-0"
          :class="healthLoading ? 'bg-slate-500/10 text-slate-400' : systemInfo?.clickhouse_connected ? 'bg-indigo-500/10 text-indigo-400' : 'bg-rose-500/10 text-rose-400'"
        >
          <svg class="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M13 10V3L4 14h7v7l9-11h-7z"/>
          </svg>
        </div>
        <div class="min-w-0">
          <span class="text-xs text-slate-500 block truncate">Search Database</span>
          <span class="text-base font-bold text-white block">ClickHouse</span>
          <span class="block text-[11px] font-mono mt-0.5" :class="statusClass(systemInfo?.clickhouse_connected)">
            {{ healthLoading ? 'Checking…' : (systemInfo?.clickhouse_connected ? 'MergeTree Engine' : 'Disconnected') }}
          </span>
        </div>
      </div>

      <div class="bg-slate-900/70 border border-slate-800 p-5 rounded-2xl flex items-center space-x-4">
        <div
          class="p-3 rounded-xl shrink-0"
          :class="healthLoading ? 'bg-slate-500/10 text-slate-400' : systemInfo?.redis_connected ? 'bg-rose-500/10 text-rose-400' : 'bg-amber-500/10 text-amber-400'"
        >
          <svg class="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M19 11H5m14 0a2 2 0 012 2v6a2 2 0 01-2 2H5a2 2 0 01-2-2v-6a2 2 0 012-2m14 0V9a2 2 0 00-2-2M5 11V9a2 2 0 012-2m0 0V5a2 2 0 012-2h6a2 2 0 012 2v2M7 7h10"/>
          </svg>
        </div>
        <div class="min-w-0">
          <span class="text-xs text-slate-500 block truncate">In-Memory Cache</span>
          <span class="text-base font-bold text-white block">Redis Cache</span>
          <span class="block text-[11px] font-mono mt-0.5" :class="statusClass(systemInfo?.redis_connected)">
            {{ healthLoading ? 'Checking…' : (systemInfo?.redis_connected ? 'Active (Pooled)' : 'Fallback Mode') }}
          </span>
        </div>
      </div>

      <div class="bg-slate-900/70 border border-slate-800 p-5 rounded-2xl flex items-center space-x-4">
        <div class="p-3 bg-purple-500/10 text-purple-400 rounded-xl shrink-0">
          <svg class="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 15v2m-6 4h12a2 2 0 002-2v-6a2 2 0 00-2-2H6a2 2 0 00-2 2v6a2 2 0 002 2zm10-10V7a4 4 0 00-8 0v4h8z"/>
          </svg>
        </div>
        <div class="min-w-0">
          <span class="text-xs text-slate-500 block truncate">Base URL Path</span>
          <span class="text-sm font-bold font-mono text-purple-400 truncate block">{{ systemInfo?.dashboard_base_path || '/dash' }}</span>
          <span class="block text-[11px] text-slate-400 mt-0.5">Secure Entry</span>
        </div>
      </div>
    </div>

    <!-- Admin Audit Log -->
    <div class="bg-slate-900/80 border border-slate-800 rounded-2xl shadow-xl overflow-hidden">
      <div class="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-3 border-b border-slate-800 p-5 pb-4">
        <div>
          <h3 class="text-base font-bold text-white flex items-center gap-2">
            <svg class="w-5 h-5 text-amber-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z"/>
            </svg>
            Admin Audit Log
          </h3>
          <p class="text-xs text-slate-400 mt-0.5">
            Every privileged dashboard action — logins, bot settings changes, token lifecycle, dataset mutations
          </p>
        </div>
        <div class="flex items-center gap-2 w-full sm:w-auto">
          <input
            type="text"
            v-model="auditSearch"
            @keydown.enter="loadAuditLogs(0)"
            placeholder="Filter by username…"
            class="flex-1 sm:w-48 bg-slate-950 border border-slate-800 rounded-xl px-3 py-1.5 text-xs text-white placeholder-slate-500 focus:outline-none focus:border-indigo-500"
          />
          <button
            @click="loadAuditLogs(0)"
            class="p-2 text-slate-400 hover:text-white bg-slate-950 border border-slate-800 rounded-xl hover:bg-slate-800 transition-colors disabled:opacity-50"
            title="Refresh Audit Log"
            aria-label="Refresh Audit Log"
          >
            <svg :class="{ 'animate-spin': auditLoading }" class="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" />
            </svg>
          </button>
        </div>
      </div>

      <div class="overflow-x-auto">
        <table class="w-full text-left text-xs">
          <thead class="bg-slate-950/70 border-b border-slate-800 text-slate-400 uppercase text-[10px] tracking-wider">
            <tr>
              <th class="py-2.5 px-4 font-semibold">Time</th>
              <th class="py-2.5 px-4 font-semibold">User</th>
              <th class="py-2.5 px-4 font-semibold">Action</th>
              <th class="py-2.5 px-4 font-semibold">Target</th>
              <th class="py-2.5 px-4 font-semibold">Detail</th>
              <th class="py-2.5 px-4 font-semibold">IP</th>
            </tr>
          </thead>
          <tbody class="divide-y divide-slate-800/60">
            <tr v-for="log in auditLogs" :key="log.id" class="hover:bg-slate-800/30 transition-colors">
              <td class="py-2.5 px-4 text-[11px] text-slate-400 whitespace-nowrap">{{ formatDateTime(log.created_at) }}</td>
              <td class="py-2.5 px-4">
                <span class="font-semibold text-white">{{ log.username || '—' }}</span>
              </td>
              <td class="py-2.5 px-4">
                <span
                  class="px-2 py-0.5 rounded-md text-[10px] font-bold font-mono"
                  :class="actionClass(log.action)"
                >
                  {{ log.action }}
                </span>
              </td>
              <td class="py-2.5 px-4 font-mono text-slate-300 max-w-[180px] truncate" :title="`${log.target_type || ''}:${log.target_id || ''}`">
                <template v-if="log.target_type">{{ log.target_type }}:{{ log.target_id }}</template>
                <span v-else class="text-slate-600">—</span>
              </td>
              <td class="py-2.5 px-4 text-slate-400 max-w-xs truncate font-mono text-[11px]" :title="JSON.stringify(log.detail)">
                {{ Object.keys(log.detail || {}).length ? JSON.stringify(log.detail) : '—' }}
              </td>
              <td class="py-2.5 px-4 font-mono text-[11px] text-slate-500">{{ log.ip_address || '—' }}</td>
            </tr>
            <tr v-if="!auditLoading && auditLogs.length === 0">
              <td colspan="6" class="py-8 text-center text-slate-500">
                No audit entries yet.
              </td>
            </tr>
            <tr v-if="auditLoading && auditLogs.length === 0">
              <td colspan="6" class="py-8 text-center text-slate-500">
                Loading audit log…
              </td>
            </tr>
          </tbody>
        </table>
      </div>

      <!-- Audit Pagination -->
      <div
        v-if="auditTotal > auditLimit"
        class="bg-slate-950/60 border-t border-slate-800 p-3 px-4 flex items-center justify-between text-xs text-slate-400"
      >
        <div>
          Showing <span class="font-semibold text-white">{{ auditOffset + 1 }}</span> to
          <span class="font-semibold text-white">{{ Math.min(auditOffset + auditLimit, auditTotal) }}</span>
          of <span class="font-semibold text-white">{{ auditTotal }}</span> entries
        </div>
        <div class="flex items-center gap-2">
          <button
            @click="loadAuditLogs(auditOffset - auditLimit)"
            :disabled="auditOffset === 0 || auditLoading"
            class="px-3 py-1.5 rounded-lg bg-slate-900 border border-slate-800 text-slate-300 hover:text-white hover:bg-slate-800 transition-colors disabled:opacity-40"
          >
            Previous
          </button>
          <button
            @click="loadAuditLogs(auditOffset + auditLimit)"
            :disabled="auditOffset + auditLimit >= auditTotal || auditLoading"
            class="px-3 py-1.5 rounded-lg bg-slate-900 border border-slate-800 text-slate-300 hover:text-white hover:bg-slate-800 transition-colors disabled:opacity-40"
          >
            Next
          </button>
        </div>
      </div>
    </div>

    <!-- API Documentation & cURL Guide -->
    <div class="bg-slate-900/80 border border-slate-800 rounded-2xl p-6 shadow-xl space-y-4">
      <div class="flex items-center justify-between border-b border-slate-800 pb-3">
        <h3 class="text-base font-bold text-white">Search API Integration Guide</h3>
        <a
          href="/api/v1/docs"
          target="_blank"
          rel="noopener noreferrer"
          class="text-xs text-indigo-400 hover:text-indigo-300 flex items-center space-x-1"
        >
          <span>Open Swagger Docs</span>
          <svg class="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M10 6H6a2 2 0 00-2 2v10a2 2 0 002 2h10a2 2 0 002-2v-4M14 4h6m0 0v6m0-6L10 14"/>
          </svg>
        </a>
      </div>

      <div class="space-y-3 text-xs text-slate-300 leading-relaxed">
        <p>
          All search requests include the dedicated token identifier (<code class="font-mono text-indigo-300">token_uuid</code>) in the URL path:
        </p>

        <div class="bg-slate-950 p-3.5 rounded-xl border border-slate-800 font-mono text-[11px] space-y-2 overflow-x-auto">
          <div class="text-slate-500"># 1. Search with GET (Query Parameters):</div>
          <div class="text-emerald-400">
            GET /api/v1/{token_uuid}/search?dataset_id=bank_mellat&amp;q=09121234567&amp;field=phone_number&amp;match_type=contains&amp;page=1&amp;page_size=25
          </div>
          <div class="text-slate-500">Headers:</div>
          <div class="text-indigo-300">X-API-Key: xrk_your_secret_api_key</div>
        </div>

        <div class="bg-slate-950 p-3.5 rounded-xl border border-slate-800 font-mono text-[11px] space-y-2">
          <div class="text-slate-500"># 2. Search with POST (JSON Body):</div>
          <div class="text-emerald-400">POST /api/v1/{token_uuid}/search</div>
          <div class="text-slate-400">
            {<br/>
            &nbsp;&nbsp;"dataset_id": "bank_mellat",<br/>
            &nbsp;&nbsp;"query": "09121234567",<br/>
            &nbsp;&nbsp;"field": "phone_number",<br/>
            &nbsp;&nbsp;"match_type": "contains",<br/>
            &nbsp;&nbsp;"page": 1,<br/>
            &nbsp;&nbsp;"page_size": 25<br/>
            }
          </div>
        </div>

        <div class="p-3 bg-amber-500/10 border border-amber-500/20 rounded-xl text-amber-300 text-xs">
          ⏱️ <strong>Rate Limiting Responses:</strong>
          Response headers include <code class="font-mono">X-RateLimit-Limit-Hour</code> and <code class="font-mono">X-RateLimit-Remaining-Hour</code>. If quotas are exceeded, the API returns standard <code class="font-mono">429 Too Many Requests</code> with retry information.
        </div>
      </div>
    </div>

    <!-- Local Parquets Directory Explorer -->
    <div class="bg-slate-900/80 border border-slate-800 rounded-2xl p-6 shadow-xl space-y-4">
      <div class="flex items-center justify-between border-b border-slate-800 pb-3">
        <div class="min-w-0">
          <h3 class="text-base font-bold text-white">Local Parquet Files Directory</h3>
          <p class="text-xs text-slate-400 font-mono mt-0.5 truncate">{{ systemInfo?.parquets_dir }}</p>
        </div>
        <button
          @click="loadLocalFiles"
          class="text-xs text-indigo-400 hover:text-indigo-300 whitespace-nowrap"
        >
          Refresh Directory
        </button>
      </div>

      <div v-if="filesLoading" class="py-8 text-center text-xs text-slate-500">
        Scanning directory…
      </div>

      <div v-else-if="localFiles.length === 0" class="py-8 text-center text-xs text-slate-500">
        No parquet files found in the configured directory.
      </div>

      <div v-else class="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 gap-3">
        <div
          v-for="file in localFiles"
          :key="file.path"
          class="p-3.5 bg-slate-950 border border-slate-800/80 rounded-xl flex items-start justify-between group hover:border-indigo-500/50 transition-colors"
        >
          <div class="min-w-0">
            <span class="font-mono text-xs text-white flex items-center space-x-1.5 truncate mb-1" :title="file.filename">
              <svg class="w-3.5 h-3.5 shrink-0 text-slate-400" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"/></svg>
              <span class="truncate">{{ file.filename }}</span>
            </span>
            <span class="text-[11px] text-slate-500 font-mono">{{ file.size_formatted }}</span>
          </div>
          <router-link
            :to="`/${activeBasePath}/datasets`"
            class="text-[11px] text-indigo-400 hover:underline shrink-0"
          >
            Index
          </router-link>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import api from '../api/client'

const route = useRoute()
const activeBasePath = computed(() => {
  return route.params.basePath || localStorage.getItem('xrecon_base_path') || 'dash'
})

const systemInfo = ref(null)
const healthLoading = ref(true)
const localFiles = ref([])
const filesLoading = ref(true)

// Admin audit log state
const auditLogs = ref([])
const auditTotal = ref(0)
const auditOffset = ref(0)
const auditLimit = ref(25)
const auditSearch = ref('')
const auditLoading = ref(false)

const statusClass = (ok) =>
  ok === undefined || ok === null
    ? 'text-slate-400'
    : ok
      ? 'text-emerald-400'
      : 'text-rose-400'

const formatDateTime = (iso) => {
  if (!iso) return '—'
  try {
    return new Date(iso).toLocaleString([], {
      year: 'numeric', month: '2-digit', day: '2-digit',
      hour: '2-digit', minute: '2-digit', second: '2-digit',
    })
  } catch {
    return iso
  }
}

const actionClass = (action) => {
  if (!action) return 'bg-slate-800 text-slate-300'
  if (action.startsWith('auth.')) return 'bg-indigo-500/10 border border-indigo-500/20 text-indigo-400'
  if (action.includes('delete') || action.includes('revoke')) return 'bg-rose-500/10 border border-rose-500/20 text-rose-400'
  if (action.startsWith('bot.')) return 'bg-cyan-500/10 border border-cyan-500/20 text-cyan-400'
  if (action.startsWith('token.')) return 'bg-amber-500/10 border border-amber-500/20 text-amber-400'
  if (action.startsWith('dataset.')) return 'bg-emerald-500/10 border border-emerald-500/20 text-emerald-400'
  return 'bg-slate-800 text-slate-300'
}

const loadAuditLogs = async (offset = 0) => {
  auditLoading.value = true
  try {
    const params = { limit: auditLimit.value, offset: Math.max(0, offset) }
    if (auditSearch.value.trim()) params.username = auditSearch.value.trim()
    const res = await api.get('/system/admin-logs', { params })
    auditLogs.value = res.data || []
    auditTotal.value = parseInt(res.headers['x-total-count'] || '0', 10) || auditLogs.value.length
    auditOffset.value = Math.max(0, offset)
  } catch (e) {
    // Non-superusers get 403 — hide gracefully
    auditLogs.value = []
    auditTotal.value = 0
  } finally {
    auditLoading.value = false
  }
}

onMounted(async () => {
  try {
    const res = await api.get('/system/info')
    systemInfo.value = res.data
  } catch (e) {
    console.error(e)
  } finally {
    healthLoading.value = false
  }
  await loadLocalFiles()
  await loadAuditLogs(0)
})

const loadLocalFiles = async () => {
  filesLoading.value = true
  try {
    const res = await api.get('/system/list-local-parquets')
    localFiles.value = res.data.files || []
  } catch (e) {
    console.error(e)
    localFiles.value = []
  } finally {
    filesLoading.value = false
  }
}
</script>
