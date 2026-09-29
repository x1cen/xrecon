<template>
  <header class="h-16 border-b border-slate-800/90 bg-slate-900/70 backdrop-blur-xl px-4 sm:px-6 flex items-center justify-between shrink-0 z-30 select-none">
    <div class="flex items-center space-x-3 sm:space-x-4">
      <!-- Mobile Sidebar Drawer Hamburger -->
      <button
        @click="sidebarStore.toggleMobile()"
        class="md:hidden p-2 text-slate-400 hover:text-white hover:bg-slate-800 rounded-xl transition-colors"
        title="Toggle Menu"
      >
        <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 6h16M4 12h16M4 18h16"/>
        </svg>
      </button>

      <!-- Database Status Indicators -->
      <div class="flex items-center space-x-2 text-xs">
        <div class="flex items-center space-x-3 bg-slate-950/80 border border-slate-800/80 px-3 py-1.5 rounded-full shadow-inner">
          <div class="flex items-center space-x-1.5" title="PostgreSQL System State">
            <span
              class="w-2 h-2 rounded-full"
              :class="systemInfo.postgres_connected ? 'bg-emerald-400 shadow-sm shadow-emerald-400/80' : 'bg-rose-500'"
            ></span>
            <span class="text-slate-300 font-mono text-[11px]">PostgreSQL</span>
          </div>
          <span class="text-slate-700">|</span>
          <div class="flex items-center space-x-1.5" title="ClickHouse Analytical Engine">
            <span
              class="w-2 h-2 rounded-full"
              :class="systemInfo.clickhouse_connected ? 'bg-emerald-400 shadow-sm shadow-emerald-400/80' : 'bg-amber-500'"
            ></span>
            <span class="text-slate-300 font-mono text-[11px]">ClickHouse</span>
          </div>
          <span class="text-slate-700">|</span>
          <div class="flex items-center space-x-1.5" title="Redis Cache & Rate Limiter">
            <span
              class="w-2 h-2 rounded-full"
              :class="systemInfo.redis_connected ? 'bg-emerald-400 shadow-sm shadow-emerald-400/80' : 'bg-slate-500'"
            ></span>
            <span class="text-slate-300 font-mono text-[11px]">Redis</span>
          </div>
        </div>
      </div>
    </div>

    <!-- Right Header Controls -->
    <div class="flex items-center space-x-3 sm:space-x-4">
      <!-- Dynamic Base Path Badge with Copy -->
      <div
        v-if="effectiveBasePath"
        @click="copyBasePath"
        class="hidden sm:flex items-center space-x-1.5 text-xs text-slate-400 bg-slate-950/80 border border-indigo-500/25 hover:border-indigo-500/50 px-2.5 py-1.5 rounded-xl font-mono cursor-pointer transition-colors group"
        title="Click to copy full Dashboard Base Path"
      >
        <svg class="w-3.5 h-3.5 text-indigo-400 shrink-0" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 15v2m-6 4h12a2 2 0 002-2v-6a2 2 0 00-2-2H6a2 2 0 00-2 2v6a2 2 0 002 2zm10-10V7a4 4 0 00-8 0v4h8z"/></svg>
        <span class="text-slate-500 text-[11px]">Path:</span>
        <span class="text-indigo-300 font-semibold">/{{ effectiveBasePath }}</span>
        <svg class="w-3.5 h-3.5 text-slate-500 group-hover:text-indigo-400 transition-colors ml-1" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M8 16H6a2 2 0 01-2-2V6a2 2 0 012-2h8a2 2 0 012 2v2m-6 12h8a2 2 0 002-2v-8a2 2 0 00-2-2h-8a2 2 0 00-2 2v8a2 2 0 002 2z"/>
        </svg>
      </div>

      <!-- User Profile & Sign Out -->
      <div class="flex items-center space-x-2.5 pl-2 border-l border-slate-800">
        <div class="flex items-center space-x-2">
          <div class="w-8 h-8 rounded-xl bg-gradient-to-tr from-indigo-600 to-purple-600 flex items-center justify-center text-white text-xs font-bold shadow-md shadow-indigo-600/30">
            {{ (authStore.user?.username || 'A')[0].toUpperCase() }}
          </div>
          <div class="hidden lg:block text-left">
            <div class="text-xs font-semibold text-white leading-tight">{{ authStore.user?.username || 'Admin' }}</div>
            <div class="text-[10px] text-slate-500">Administrator</div>
          </div>
        </div>

        <button
          @click="handleLogout"
          title="Sign out"
          class="p-2 text-slate-400 hover:text-rose-400 hover:bg-rose-500/10 rounded-xl transition-colors"
        >
          <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M17 16l4-4m0 0l-4-4m4 4H7m6 4v1a3 3 0 01-3 3H6a3 3 0 01-3-3V7a3 3 0 013-3h4a3 3 0 013 3v1"/>
          </svg>
        </button>
      </div>
    </div>
  </header>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { useAuthStore } from '../stores/auth'
import { useSidebarStore } from '../stores/sidebar'
import { useToast } from '../composables/useToast'
import api from '../api/client'

const router = useRouter()
const route = useRoute()
const authStore = useAuthStore()
const sidebarStore = useSidebarStore()
const { success } = useToast()

const systemInfo = ref({
  postgres_connected: true,
  clickhouse_connected: false,
  redis_connected: false,
  dashboard_base_path: '',
})

const effectiveBasePath = computed(() => {
  return (
    route.params.basePath ||
    localStorage.getItem('xrecon_base_path') ||
    systemInfo.value.dashboard_base_path?.replace(/^\/+/, '') ||
    ''
  )
})

onMounted(async () => {
  try {
    const res = await api.get('/system/info')
    systemInfo.value = res.data
    if (res.data.dashboard_base_path) {
      const clean = res.data.dashboard_base_path.replace(/^\/+/, '')
      localStorage.setItem('xrecon_base_path', clean)
    }
  } catch (e) {
    console.error('Error loading system info in navbar:', e)
  }
})

const copyBasePath = () => {
  if (!effectiveBasePath.value) return
  navigator.clipboard.writeText(`/${effectiveBasePath.value}`)
  success(`Dashboard Base Path "/${effectiveBasePath.value}" copied!`)
}

const handleLogout = () => {
  const basePath = effectiveBasePath.value || 'dash'
  authStore.logout()
  router.push(`/${basePath}/login`)
}
</script>
