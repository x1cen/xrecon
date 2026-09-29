<template>
  <div class="min-h-screen bg-slate-950 flex flex-col justify-center items-center px-4 relative overflow-hidden">
    <!-- Background subtle ambient glow -->
    <div class="absolute -top-40 -right-40 w-96 h-96 bg-indigo-600/15 rounded-full blur-3xl pointer-events-none"></div>
    <div class="absolute -bottom-40 -left-40 w-96 h-96 bg-purple-600/15 rounded-full blur-3xl pointer-events-none"></div>

    <div class="max-w-md w-full relative z-10">
      <!-- Logo and Heading -->
      <div class="text-center mb-8">
        <div class="inline-flex w-14 h-14 rounded-2xl bg-gradient-to-tr from-indigo-500 via-indigo-600 to-purple-600 items-center justify-center shadow-xl shadow-indigo-500/25 mb-4 font-mono font-bold text-2xl text-white">
          XR
        </div>
        <h1 class="text-2xl font-extrabold text-white tracking-tight">XRecon Search Platform</h1>
        <p class="text-sm text-slate-400 mt-2">
          High-performance local Parquet Indexing & ClickHouse Search Engine
        </p>
      </div>

      <!-- Login Card -->
      <div class="bg-slate-900/80 border border-slate-800 rounded-2xl p-6 sm:p-8 backdrop-blur-xl shadow-2xl">
        <div
          v-if="errorMessage"
          class="mb-5 p-3.5 bg-rose-500/15 border border-rose-500/30 rounded-xl text-xs text-rose-300 flex items-center space-x-2"
        >
          <svg class="w-4 h-4 shrink-0 text-rose-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 8v4m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z"/>
          </svg>
          <span>{{ errorMessage }}</span>
        </div>

        <form @submit.prevent="handleLogin" class="space-y-4">
          <div>
            <label class="block text-xs font-semibold text-slate-300 mb-1.5">Username</label>
            <input
              v-model="username"
              type="text"
              required
              placeholder="admin"
              class="w-full px-3.5 py-2.5 bg-slate-950 border border-slate-700/80 rounded-xl text-white placeholder-slate-500 focus:outline-none focus:border-indigo-500 text-sm font-mono transition-colors"
            />
          </div>

          <div>
            <label class="block text-xs font-semibold text-slate-300 mb-1.5">Password</label>
            <input
              v-model="password"
              type="password"
              required
              placeholder="••••••••"
              class="w-full px-3.5 py-2.5 bg-slate-950 border border-slate-700/80 rounded-xl text-white placeholder-slate-500 focus:outline-none focus:border-indigo-500 text-sm transition-colors"
            />
          </div>

          <div class="p-3 bg-indigo-500/10 border border-indigo-500/20 rounded-xl text-[11px] text-indigo-300 leading-relaxed">
            Initial credentials are set in <code class="font-mono bg-indigo-950/60 px-1 py-0.5 rounded text-indigo-200">.env</code>. You will be prompted to change your password immediately after first sign-in.
          </div>

          <button
            type="submit"
            :disabled="isLoading"
            class="w-full mt-2 py-3 px-4 bg-indigo-600 hover:bg-indigo-500 text-white font-medium rounded-xl text-sm transition-all duration-200 shadow-lg shadow-indigo-600/25 disabled:opacity-50 flex items-center justify-center space-x-2"
          >
            <svg
              v-if="isLoading"
              class="animate-spin w-4 h-4 text-white"
              fill="none"
              viewBox="0 0 24 24"
            >
              <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"></circle>
              <path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8v8H4z"></path>
            </svg>
            <span>{{ isLoading ? 'Signing in...' : 'Sign In to Dashboard' }}</span>
          </button>
        </form>
      </div>

      <!-- Footer Info -->
      <div class="text-center mt-6 text-xs text-slate-500 font-mono">
        PostgreSQL (State) • ClickHouse (High-Speed Search)
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from '../stores/auth'

const router = useRouter()
const authStore = useAuthStore()

const username = ref('')
const password = ref('')
const errorMessage = ref('')
const isLoading = ref(false)

const handleLogin = async () => {
  errorMessage.value = ''
  isLoading.value = true
  const res = await authStore.login(username.value, password.value)
  isLoading.value = false

  if (res.success) {
    const basePath = router.currentRoute.value.params.basePath || localStorage.getItem('xrecon_base_path') || 'dash'
    router.push(`/${basePath}/datasets`)
  } else {
    errorMessage.value = res.error
  }
}
</script>
