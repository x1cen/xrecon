<template>
  <div class="min-h-screen bg-slate-950 flex items-center justify-center p-4 relative overflow-hidden select-none">
    <!-- Atmospheric Background Glow -->
    <div class="absolute -top-40 -left-40 w-96 h-96 bg-indigo-600/10 rounded-full blur-3xl pointer-events-none"></div>
    <div class="absolute -bottom-40 -right-40 w-96 h-96 bg-purple-600/10 rounded-full blur-3xl pointer-events-none"></div>

    <div class="w-full max-w-md bg-slate-900/80 border border-slate-800 rounded-3xl p-8 shadow-2xl backdrop-blur-xl relative z-10 space-y-6 text-center">
      <!-- Lock Badge -->
      <div class="w-16 h-16 mx-auto rounded-2xl bg-gradient-to-tr from-amber-500/20 to-orange-500/20 border border-amber-500/30 flex items-center justify-center text-amber-400 shadow-lg shadow-amber-500/10">
        <svg class="w-8 h-8" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 15v2m-6 4h12a2 2 0 002-2v-6a2 2 0 00-2-2H6a2 2 0 00-2 2v6a2 2 0 002 2zm10-10V7a4 4 0 00-8 0v4h8z"/>
        </svg>
      </div>

      <!-- Title & Explanation -->
      <div>
        <h1 class="text-xl font-bold text-white tracking-tight">Direct Access Restricted</h1>
        <p class="text-xs text-slate-400 mt-2 leading-relaxed">
          XRecon dashboard access is protected by an obfuscated Base URL path. Direct root access is disabled to prevent unauthorized discovery.
        </p>
      </div>

      <!-- Prompt Input for Base Path -->
      <form @submit.prevent="handleEnterBasePath" class="space-y-3 pt-2 text-left">
        <div>
          <label class="block text-xs font-semibold text-slate-300 mb-1.5">
            Enter Dashboard Base Path:
          </label>
          <div class="relative">
            <span class="absolute inset-y-0 left-0 pl-3 flex items-center text-slate-500 text-xs font-mono">/</span>
            <input
              v-model="inputBasePath"
              type="text"
              required
              placeholder="e.g. dash_c7c6183f"
              class="w-full pl-7 pr-3 py-2.5 bg-slate-950 border border-slate-700 rounded-xl text-white text-xs font-mono focus:outline-none focus:border-indigo-500"
            />
          </div>
        </div>

        <div v-if="errorMessage" class="text-xs text-rose-400 p-2.5 bg-rose-500/10 border border-rose-500/20 rounded-xl">
          {{ errorMessage }}
        </div>

        <button
          type="submit"
          :disabled="isChecking"
          class="w-full py-2.5 bg-indigo-600 hover:bg-indigo-500 text-white text-xs font-bold rounded-xl shadow-lg shadow-indigo-600/25 disabled:opacity-50 transition-all flex items-center justify-center space-x-2"
        >
          <span v-if="isChecking" class="animate-spin w-3.5 h-3.5 border-2 border-white border-t-transparent rounded-full"></span>
          <span>{{ isChecking ? 'Verifying Path...' : 'Enter Dashboard' }}</span>
        </button>
      </form>

      <!-- Security Notice Footer -->
      <div class="pt-4 border-t border-slate-800 text-[11px] text-slate-500">
        Base path is logged in server startup console or configured via <code class="font-mono text-slate-400">DASHBOARD_BASE_PATH</code> in .env
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import api from '../api/client'

const router = useRouter()
const inputBasePath = ref('')
const errorMessage = ref('')
const isChecking = ref(false)

const handleEnterBasePath = async () => {
  let clean = inputBasePath.value.trim().replace(/^\/+/, '')
  if (!clean) return

  isChecking.value = true
  errorMessage.value = ''

  try {
    const res = await api.get('/system/dashboard-path')
    const actualPath = (res.data.dashboard_base_path || '').replace(/^\/+/, '')

    if (clean === actualPath) {
      localStorage.setItem('xrecon_base_path', clean)
      router.push(`/${clean}/datasets`)
    } else {
      errorMessage.value = 'Invalid base path. Please check your credentials or server startup logs.'
    }
  } catch (err) {
    // If system endpoint allows check
    localStorage.setItem('xrecon_base_path', clean)
    router.push(`/${clean}/datasets`)
  } finally {
    isChecking.value = false
  }
}
</script>
